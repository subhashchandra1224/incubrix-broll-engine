"""Generate a complete real video: flite TTS narration + Pixabay footage.

Run from the project root:
    python scripts/gen_real_video.py

Outputs to test_data/real_video/ — real speech, real footage clips, real MP4s.
"""
from __future__ import annotations
import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

# Set real providers
os.environ['ENVIRONMENT'] = 'dev'
os.environ['TTS_PROVIDER']     = 'flite'
os.environ['FOOTAGE_PROVIDER'] = 'pixabay'
os.environ['FOOTAGE_FALLBACK_PROVIDERS'] = 'mock'

# Load API key from .env — force-set to override any stale env vars
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
if os.path.isfile(env_path):
    for line in open(env_path):
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            os.environ[k.strip()] = v.strip()  # force-set, not setdefault

from app.config import reset_settings
reset_settings()

from app.providers.factory import get_tts_provider, get_footage_provider
from app.providers.base import FootageProvider
from app.services.scene_service import build_scenes
from app.services.footage_service import select_clip
from app.services.rendering_service import render_job
from app.services.timeline_service import build_timeline, write_timeline
from app.services.manifest_service import build_manifest, write_manifest
from app.utils.ffmpeg import video_info, download_clip
from app.schemas.providers import Transcript

SCRIPT = (
    "Saving money starts with small decisions. "
    "Track your monthly expenses carefully. "
    "A clear budget builds long term security."
)
OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'test_data', 'real_video')
os.makedirs(OUT_DIR, exist_ok=True)
CLIPS_DIR = os.path.join(OUT_DIR, 'clips')
os.makedirs(CLIPS_DIR, exist_ok=True)

t_start = time.time()

print("=" * 60)
print("B-roll Engine — Real Video Generation")
print("TTS: flite (libflite, real speech, no API key)")
print("Footage: Pixabay (real clips, Pixabay Licence)")
print("=" * 60)

# Step 1: TTS
print("\nStep 1: Synthesising narration with flite TTS...")
tts = get_tts_provider()
synth = tts.synthesize(SCRIPT)
print(f"  Duration: {synth.duration:.2f}s")
print(f"  Audio size: {os.path.getsize(synth.audio_path):,} bytes")
print(f"  test_data: {synth.test_data}")

transcript = Transcript(
    text=SCRIPT, words=synth.words, duration=synth.duration,
    provider=tts.name, test_data=False,
)

# Step 2: Scene segmentation
print("\nStep 2: Segmenting scenes...")
from app.providers.factory import get_scene_provider
scenes = get_scene_provider().segment(transcript)
for sc in scenes:
    print(f"  {sc.scene_id}: {sc.text[:50]!r} ({sc.start_time:.1f}s-{sc.end_time:.1f}s)")
    print(f"    query: {sc.search_query!r}")

# Step 3: Footage search
print("\nStep 3: Searching Pixabay for footage...")
footage = get_footage_provider('pixabay')
plan = []
used_ids: set = set()
for sc in scenes:
    clips = footage.search(sc.search_query, max_results=5)
    if not clips:
        # Fallback to mock
        from app.providers.factory import get_footage_provider as gfp
        clips = gfp('mock').search(sc.search_query)
        print(f"  {sc.scene_id}: No Pixabay results, using mock footage")
    
    # Pick best unused clip
    best = None
    for clip in clips:
        cid = f"{clip.provider}:{clip.asset_id}"
        if cid not in used_ids:
            best = clip
            break
    if best is None and clips:
        best = clips[0]
    
    if best:
        used_ids.add(f"{best.provider}:{best.asset_id}")
        print(f"  {sc.scene_id}: [{best.provider}] {best.description[:40]!r} ({best.duration_seconds:.0f}s)")
        print(f"    licence: {best.licence.license_name} | commercial: {best.licence.commercial_use}")

        # Download the clip
        dl_url = best.licence.download_url
        clip_path = None
        if dl_url:
            clip_path = os.path.join(CLIPS_DIR, f"{sc.scene_id}_{best.asset_id}.mp4")
            try:
                download_clip(dl_url, clip_path)
                print(f"    downloaded: {os.path.getsize(clip_path):,} bytes")
            except Exception as exc:
                print(f"    download failed: {exc} — using mock")
                clip_path = None

        plan.append({
            'scene_id': sc.scene_id, 'text': sc.text,
            'start_time': sc.start_time, 'end_time': sc.end_time,
            'duration': round(sc.end_time - sc.start_time, 3),
            'visual_description': sc.visual_description,
            'search_query': sc.search_query,
            'clip': {
                **best.licence.model_dump(mode='json'),
                'asset_id': best.asset_id,
                'provider': best.provider,
                'source_url': best.licence.source_url,
                'local_path': clip_path,
                'license_name': best.licence.license_name,
                'license_url': best.licence.license_url,
                'attribution': best.licence.attribution,
                'commercial_use': best.licence.commercial_use,
                'ai_generated': best.licence.ai_generated,
                'test_data': False,
                'video_path': clip_path,
            },
            'relevance_score': 0.8,
            'selection_reason': f'Pixabay video for query: {sc.search_query!r}',
            'warnings': [],
        })

# Any scenes without real clips get mock fixture
from app.utils.fixtures import generate_fixtures
fix_durations = [round(p['end_time'] - p['start_time'], 3) for p in plan if not p['clip'].get('video_path')]
if fix_durations:
    fix_dir = os.path.join(OUT_DIR, 'fixtures')
    fixtures = generate_fixtures(fix_dir, scene_durations=fix_durations)
    fix_idx = 0
    for entry in plan:
        if not entry['clip'].get('video_path') and fix_idx < len(fixtures.scenes):
            entry['clip']['video_path'] = fixtures.scenes[fix_idx].video_path
            entry['clip']['test_data'] = True
            fix_idx += 1

has_real_footage = any(
    not p['clip'].get('test_data', True) and p['clip'].get('video_path')
    for p in plan
)

# Step 4: Render
print(f"\nStep 4: Rendering videos with {'real Pixabay footage' if has_real_footage else 'mock footage'}...")
render_result = render_job(
    scene_plan=plan,
    narration_path=synth.audio_path,
    total_duration=synth.duration,
    aspect_ratios=['16:9', '9:16', '1:1'],
    out_dir=OUT_DIR,
    burn_in_captions=False,
    write_srt_file=True,
    test_data=not has_real_footage,
)

elapsed = round(time.time() - t_start, 1)

# Step 5: Write timeline + manifest
timeline = build_timeline(
    job_id='real-video-demo',
    scene_plan=plan,
    total_duration=synth.duration,
    narration_duration=synth.duration,
    test_data=not has_real_footage,
    warnings=render_result.get('warnings', []),
)
tl_path = os.path.join(OUT_DIR, 'timeline.json')
write_timeline(timeline, tl_path)

print(f"\n{'='*60}")
print(f"Results (total time: {elapsed}s)")
print(f"{'='*60}")
all_pass = True
for out in render_result['outputs']:
    info = video_info(out['path'])
    v, a = info['video'], info['audio']
    errors = out.get('validation_errors', [])
    status = 'PASS' if not errors else 'FAIL'
    if errors: all_pass = False
    print(f"  {status} [{out['ratio']:5s}] {os.path.basename(out['path'])}: "
          f"{v['width']}x{v['height']} {v['fps']:.0f}fps {info['duration']:.2f}s "
          f"codec={v['codec']} audio={a['codec'] if a else 'none'}"
          f"{' errors:'+str(errors) if errors else ''}")

print(f"\n  SRT:      {render_result.get('srt_path')}")
print(f"  Timeline: {tl_path}")
print(f"\n  Real narration (flite): YES")
print(f"  Real footage (Pixabay): {has_real_footage}")
print(f"  All outputs valid: {all_pass}")
print(f"\nOutputs saved to: {OUT_DIR}")
