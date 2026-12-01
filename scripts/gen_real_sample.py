"""Generate a real sample render using flite TTS (real speech) + mock footage.

Run from the project root:
    python scripts/gen_real_sample.py

Produces test_data/real_sample/ with real narration audio and FFprobe-verified MP4s.
"""
from __future__ import annotations
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

os.environ['ENVIRONMENT'] = 'dev'
os.environ['TTS_PROVIDER'] = 'flite'
os.environ['FOOTAGE_PROVIDER'] = 'mock'

from app.config import reset_settings
reset_settings()

from app.providers.factory import get_tts_provider
from app.services.scene_service import build_scenes
from app.services.footage_service import select_clip
from app.services.rendering_service import render_job
from app.services.timeline_service import build_timeline, write_timeline
from app.services.manifest_service import build_manifest, write_manifest
from app.utils.ffmpeg import video_info
import time

SCRIPT = (
    "Saving money starts with small decisions. "
    "Track your monthly expenses carefully. "
    "A clear budget builds long term security."
)
OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'test_data', 'real_sample')
os.makedirs(OUT_DIR, exist_ok=True)

print("Step 1: Synthesising narration with flite TTS (real speech)...")
tts = get_tts_provider()
result = tts.synthesize(SCRIPT)
print(f"  Duration: {result.duration:.2f}s | Audio: {result.audio_path} ({os.path.getsize(result.audio_path)} bytes)")
print(f"  test_data={result.test_data}")

from app.schemas.providers import Transcript
transcript = Transcript(
    text=SCRIPT, words=result.words, duration=result.duration,
    provider=tts.name, test_data=False,
)

print("Step 2: Segmenting into scenes...")
from app.providers.factory import get_scene_provider
scenes = get_scene_provider().segment(transcript)
print(f"  {len(scenes)} scenes")

print("Step 3: Selecting mock footage...")
plan = []
used_ids: set = set()
for sc in scenes:
    sel = select_clip(sc, used_ids, avoid=[])
    used_ids.add(f"{sel.clip.provider}:{sel.clip.asset_id}")
    plan.append({
        "scene_id": sc.scene_id, "text": sc.text,
        "start_time": sc.start_time, "end_time": sc.end_time,
        "duration": round(sc.end_time - sc.start_time, 3),
        "visual_description": sc.visual_description,
        "search_query": sc.search_query,
        "clip": sel.clip.model_dump(mode="json"),
        "relevance_score": round(sel.relevance_score, 4),
        "selection_reason": sel.selection_reason,
        "warnings": list(sc.warnings),
    })

print("Step 4: Generating fixture video clips for mock footage...")
from app.utils.fixtures import generate_fixtures
fix_dir = os.path.join(OUT_DIR, 'fixtures')
durations = [round(p['end_time'] - p['start_time'], 3) for p in plan]
fixtures = generate_fixtures(fix_dir, scene_durations=durations)
for i, entry in enumerate(plan):
    if i < len(fixtures.scenes):
        entry['clip']['video_path'] = fixtures.scenes[i].video_path

print("Step 5: Rendering videos with real narration audio...")
t0 = time.time()
render_result = render_job(
    scene_plan=plan,
    narration_path=result.audio_path,
    total_duration=result.duration,
    aspect_ratios=["16:9", "9:16", "1:1"],
    out_dir=OUT_DIR,
    burn_in_captions=False,
    write_srt_file=True,
    test_data=False,  # REAL narration
)
elapsed = round(time.time() - t0, 1)

print(f"\n=== Results (rendered in {elapsed}s) ===")
all_pass = True
for out in render_result['outputs']:
    info = video_info(out['path'])
    v, a = info['video'], info['audio']
    errors = out.get('validation_errors', [])
    status = 'PASS' if not errors else 'FAIL'
    if errors: all_pass = False
    print(f"  {status} [{out['ratio']}] {os.path.basename(out['path'])}: "
          f"{v['width']}x{v['height']} fps={v['fps']} dur={round(info['duration'],2)}s "
          f"codec={v['codec']} audio={a['codec'] if a else 'none'}")

print(f"  SRT: {render_result.get('srt_path')}")
print(f"\nAll outputs valid: {all_pass}")
print(f"test_data=False on all outputs (real flite narration)")
print(f"\nReal sample saved to: {OUT_DIR}")
