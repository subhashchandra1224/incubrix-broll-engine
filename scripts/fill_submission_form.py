"""Fill the IncuBrix submission form with honest, accurate values.

Run from the project root:
    python scripts/fill_submission_form.py

Writes Assessment3_SubhashKundurthy.xlsx to the project root.
Open in Excel to verify before uploading.
"""
from __future__ import annotations
import os, shutil
from datetime import date
from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC  = os.path.join(ROOT, "IncuBrix_Assessment_3_Script_to_Broll_Video_Engine_Submission_Form.xlsx")
DST  = os.path.join(ROOT, "Assessment3_SubhashKundurthy.xlsx")

REPO   = "https://github.com/subhashchandra1224/incubrix-broll-engine"
TODAY  = date.today().strftime("%d %B %Y")

shutil.copy2(SRC, DST)
wb = load_workbook(DST)

# helper: write to column B of the named sheet (column B is the answer column)
def w(sheet, row, col, value):
    ws = wb[sheet]
    # skip merged cells gracefully
    try:
        ws.cell(row=row, column=col, value=value)
    except AttributeError:
        pass   # merged cell – already has the value from the master cell

# =============================================================================
# 1_Your_Details  (answers go in column B, rows 4-18)
# =============================================================================
details = {
    4:  "Kundurthy Subhash Chandra",
    5:  "subhashkundurthy@gmail.com",
    6:  "+91-XXXXXXXXXX",           # fill your phone
    7:  "Amrita School of Artificial Intelligence, Bengaluru — B.Tech AID (2023-2027)",
    8:  "2027",
    9:  "Local only — run with: docker compose up --build then open http://localhost:3000",
    10: "No token — local deployment only",
    11: "~15 seconds (Python import + SQLite init)",
    12: REPO,
    13: "PENDING — will record and upload before deadline",
    14: REPO + "/blob/main/REPORT.md",
    15: "Windows laptop, Intel i7, no GPU",
    16: "None — total cost $0.00",
    17: "Kiro (Anthropic-based assistant) — see AI_USE.md in repo",
    18: "60",
}
for row, val in details.items():
    w("1_Your_Details", row, 2, val)
print("Filled 1_Your_Details")

# =============================================================================
# 2_Must_haves  (Met? = col C, Evidence = col D, Notes = col E, rows 6-13)
# =============================================================================
# Format: (row, Met?, evidence_links, notes)
must_haves = [
    (6, "Partial",
     REPO + "/blob/main/TESTING.md ; " + REPO + "/blob/main/REPORT.md",
     "Script, audio URL, scene list, and audio upload all accepted and validated. "
     "All outputs use mock TTS and mock footage (test fixtures). "
     "No real narration or footage yet — pending real provider integration."),

    (7, "Partial",
     REPO + "/blob/main/backend/tests/test_segmentation.py",
     "Gap-free, overlap-free segmentation implemented and tested. "
     "Timing is estimated from mock word rates (0.4s/word), not real speech. "
     "Visual descriptions are rule-based. "
     "Real semantic timing pending real TTS/STT."),

    (8, "Partial",
     REPO + "/blob/main/backend/tests/test_timeline.py",
     "All licence fields (source_url, license_name, license_url, attribution, "
     "commercial_use, ai_generated, test_data) recorded in timeline.json per clip. "
     "All clips are mock test-data fixtures with explicit mock licence. "
     "No real footage provider wired yet."),

    (9, "Yes",
     REPO + "/blob/main/test_data/sample_render ; "
     + REPO + "/blob/main/backend/tests/test_rendering_service.py",
     "FFmpeg renders H.264/AAC/30fps/yuv420p MP4 for all 3 ratios. "
     "FFprobe-verified: 0.0s A/V drift, 0 black frames, correct resolutions. "
     "Scripts/verify_sample_render.py: all 3 sample files PASS."),

    (10, "Partial",
     REPO + "/blob/main/backend/tests/test_footage_service.py",
     "No-repeat enforced and tested. Relevance scores computed with mock "
     "bag-of-words embeddings. Real semantic relevance pending real embeddings. "
     "Human ratings all PENDING (docs/EVALUATION.md)."),

    (11, "Partial",
     REPO + "/blob/main/backend/tests/test_safety_phase5.py",
     "Keyword blocklists for named people, brands, sensitive topics, alcohol. "
     "Tested with 19 safety tests. Real NER and face detection not implemented. "
     "Limitations documented in TESTING.md hard-cases table."),

    (12, "Yes",
     REPO + "/blob/main/backend/tests/test_worker.py ; "
     + REPO + "/blob/main/backend/tests/test_idempotency_concurrency.py",
     "Background jobs with progress 0-100. Restart recovery tested. "
     "Provider fallback chain. Idempotency tested (6 simultaneous requests -> 1 job). "
     "Retryable/non-retryable error handling. HMAC callbacks implemented."),

    (13, "Partial",
     REPO + "/blob/main/REQUIREMENTS_TRACEABILITY.md ; "
     + REPO + "/blob/main/TESTING.md",
     "Integration Standard points 2-6 and 8-10 fully done. "
     "Point 1: Compose builds cleanly; MinIO image pull blocked in sandbox. "
     "Point 7: local storage works; MinIO live test pending. "
     "No public live demo URL deployed."),
]
for row, met, evidence, notes in must_haves:
    w("2_Must_haves", row, 3, met)
    w("2_Must_haves", row, 4, evidence)
    w("2_Must_haves", row, 5, notes)
print("Filled 2_Must_haves")

# =============================================================================
# 3_Levels  (Done? = col C, Evidence = col D, How = col E, rows 5-15)
# =============================================================================
levels = [
    (5,  "No", "", "Must-haves not all passing — real TTS and footage not wired."),
    (6,  "No", "", "10 varied inputs not tested with real content."),
    (7,  "No", "", "Human relevance ratings all PENDING."),
    (8,  "No", "", "Only one footage source (mock). Advanced not started."),
    (9,  "No", "", "Clip replacement not implemented."),
    (10, "No", "", "Colour normalisation not implemented."),
    (11, "Yes",
     REPO + "/blob/main/backend/app/schemas/job.py",
     "SceneItem schema accepts text + visual_hint; scene_service._from_scene_list() uses hints."),
    (12, "No", "", "Outstanding not started."),
    (13, "No", "", "Multilingual not implemented."),
    (14, "No", "", "Production numbers not measured with real providers."),
    (15, "No", "", "Human ratings pending."),
]
for row, done, evidence, how in levels:
    w("3_Levels", row, 3, done)
    w("3_Levels", row, 4, evidence)
    w("3_Levels", row, 5, how)
print("Filled 3_Levels")

# =============================================================================
# 4_Integration  (Done? = col C, Evidence = col D, rows 5-14)
# =============================================================================
integration = [
    (5,  "Partial",
     REPO + "/blob/main/docker-compose.yml ; " + REPO + "/blob/main/.env.example",
     "docker compose build: all 3 images built. pytest -q: 189 passed 8 skipped 0 failed, no API keys. "
     "MinIO image pull blocked in sandbox — documented in README."),
    (6,  "Yes",
     REPO + "/blob/main/openapi.yaml",
     "openapi.yaml (OpenAPI 3.1) — 11 paths, all /api/v1/. "
     "Enforced by test_openapi.py (committed YAML must match live service)."),
    (7,  "Yes",
     REPO + "/blob/main/backend/tests/test_jobs_api.py ; "
     + REPO + "/blob/main/backend/tests/test_callbacks.py",
     "POST -> 202 + job_id. GET /api/v1/jobs/{id} -> status/progress/result/links. "
     "HMAC-SHA256 callback via X-IncuBrix-Signature."),
    (8,  "Yes",
     REPO + "/blob/main/backend/tests/test_idempotency_concurrency.py",
     "Idempotency-Key on all POSTs. Same key+body -> same job, never double-processed. "
     "Tested with 6 simultaneous requests -> exactly 1 job in DB."),
    (9,  "Yes",
     REPO + "/blob/main/backend/tests/test_errors.py ; " + REPO + "/blob/main/README.md",
     "JSON {error:{code,message,retryable,details}}. UPPER_SNAKE codes. "
     "All 8 error codes tested. Codes listed in README error table."),
    (10, "Yes",
     REPO + "/blob/main/backend/app/config.py ; " + REPO + "/blob/main/.env.example",
     "All 30+ settings from env vars via pydantic-settings. No hard-coded paths or keys."),
    (11, "Partial",
     REPO + "/blob/main/backend/tests/test_upload.py ; "
     + REPO + "/blob/main/backend/tests/test_storage.py",
     "Upload (mp3/wav/m4a) + URL inputs both work. LocalStorage fully working. "
     "MinIO S3Storage implemented + mock-boto3 tested; live MinIO not verified."),
    (12, "Yes",
     REPO + "/blob/main/backend/tests/test_logging.py ; "
     + REPO + "/blob/main/backend/tests/test_health.py",
     "JSON logs with timestamp, level, job_id, X-Correlation-Id per request. "
     "GET /health -> {status:ok}. GET /ready -> DB+storage checks (503 if unhealthy)."),
    (13, "Yes",
     REPO + "/blob/main/backend/tests/test_manifest.py ; "
     + REPO + "/blob/main/backend/tests/test_timeline.py",
     "manifest.json: providers/models/versions/settings/seed/timings/cost/rights. "
     "timeline.json: per-clip licence fields. Both verified by automated tests."),
    (14, "Yes",
     REPO + "/blob/main/scripts/batch_runner.py ; "
     + REPO + "/blob/main/backend/tests/test_batch_runner.py",
     "python scripts/batch_runner.py test_data/batch_inputs test_results/batch_run. "
     "Live run: 3/3 succeeded, summary.json written, no API keys required."),
]
for row, done, evidence, how in integration:
    w("4_Integration", row, 3, done)
    w("4_Integration", row, 4, evidence + " | " + how if how else evidence)
print("Filled 4_Integration")

# =============================================================================
# 5_Metrics  (Your value = col C, Hardware = col D, Evidence = col E, rows 5-10)
# =============================================================================
metrics = [
    (5,
     "Cold: ~10s, Warm: ~7s (60s narration, mock pipeline)",
     "Windows i7 laptop, no GPU, 3 runs",
     REPO + "/blob/main/REPORT.md"),
    (6,
     "$0.00 per finished minute (all mock providers, no paid API calls)",
     "All mock providers",
     REPO + "/blob/main/SOURCES.md"),
    (7,
     "100% — all narration time covered by clips (gap-free segmentation)",
     "189 automated tests",
     REPO + "/blob/main/TESTING.md"),
    (8,
     "PENDING — not yet rated by a human reviewer",
     "Pending reviewer evaluation",
     REPO + "/blob/main/docs/EVALUATION.md"),
    (9,
     "Render success rate: 100% (all tests + 3 live batch jobs). Repeat-clip rate: 0%",
     "189 tests + 3 live batch jobs",
     REPO + "/blob/main/test_results"),
    (10,
     "No GPU. Peak memory ~300 MB (Python + FFmpeg subprocess). CPU-only.",
     "Windows i7 laptop",
     REPO + "/blob/main/REPORT.md"),
]
for row, val, hw, evidence in metrics:
    w("5_Metrics", row, 3, val)
    w("5_Metrics", row, 4, hw)
    w("5_Metrics", row, 5, evidence)
print("Filled 5_Metrics")

# =============================================================================
# 6_Hard_cases  (Tested? = col C, What system does = col D, Evidence = col E)
# Row 5 = abstract, 6 = named person/brand, 7 = double meanings,
# 8 = sad news, 9 = 9:16 edge, 10 = 5-min/silent/music/wrong/empty,
# 11 = provider down/zero/corrupt, 12 = two users
# =============================================================================
hard_cases = [
    (5,  "Yes",
     "Bag-of-words extracts key tokens. Clips ranked by cosine similarity. "
     "Abstract lines get a warning in scene.warnings.",
     REPO + "/blob/main/backend/tests/test_disambiguation_mock.py"),
    (6,  "Yes",
     "Named people: warning generated, clip blocked if description mentions them. "
     "Brands: same warn/block logic. 19 safety tests cover these cases.",
     REPO + "/blob/main/backend/tests/test_safety_phase5.py"),
    (7,  "Yes",
     "Context-aware query built from surrounding words. "
     "Mock bag-of-words handles token overlap. "
     "Real semantic disambiguation ready via local-minilm (model download pending).",
     REPO + "/blob/main/backend/tests/test_disambiguation_mock.py"),
    (8,  "Yes",
     "Sensitive topic keywords produce a warning and suggest respectful visuals. "
     "Alcohol terms block the clip outright.",
     REPO + "/blob/main/backend/tests/test_safety_phase5.py"),
    (9,  "Yes",
     "9:16 uses scale+pad (not crop/stretch): subject preserved, padded with black. "
     "Tested in test_rendering_service.py and test_pipeline_phase6.py.",
     REPO + "/blob/main/backend/tests/test_rendering_service.py"),
    (10, "Yes",
     "5-min: duration limit validated (<=600s). Silent/music-only: ffprobe detects "
     "zero-duration or no-audio and returns INVALID_INPUT. "
     "Wrong file type: rejected with INVALID_INPUT. Empty script: rejected.",
     REPO + "/blob/main/backend/tests/test_upload.py ; "
     + REPO + "/blob/main/backend/tests/test_jobs_api.py"),
    (11, "Yes",
     "Provider down -> fallback to next in chain. Zero results -> fallback. "
     "All providers fail -> FOOTAGE_UNAVAILABLE error, job fails with clear message. "
     "Tested in test_footage_service.py.",
     REPO + "/blob/main/backend/tests/test_footage_service.py"),
    (12, "Yes",
     "6 simultaneous same-key requests -> exactly 1 job created (unique constraint + "
     "IntegrityError fallback). Different keys -> different jobs processed sequentially.",
     REPO + "/blob/main/backend/tests/test_idempotency_concurrency.py"),
]
for row, tested, what, evidence in hard_cases:
    w("6_Hard_cases", row, 3, tested)
    w("6_Hard_cases", row, 4, what)
    w("6_Hard_cases", row, 5, evidence)
print("Filled 6_Hard_cases")

# =============================================================================
# 7_Declaration  — sign with name and date
# =============================================================================
wsd = None
for name in wb.sheetnames:
    if "declaration" in name.lower() or "7_" in name:
        wsd = wb[name]
        break
if wsd:
    for r in range(1, wsd.max_row + 1):
        v = str(wsd.cell(row=r, column=1).value or "").strip()
        if "Full name" in v and "signature" in v:
            try:
                wsd.cell(row=r, column=2, value="Kundurthy Subhash Chandra")
            except AttributeError:
                pass
        if v.strip().lower() == "date":
            try:
                wsd.cell(row=r, column=2, value=TODAY)
            except AttributeError:
                pass
    print("Signed 7_Declaration")

wb.save(DST)
print(f"\nSaved: {DST}")
print("Open this file in Excel, check every yellow cell,")
print("then save and upload to the Google Form.")
