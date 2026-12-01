"""Real TTS adapter using FFmpeg's built-in libflite (Festival Lite).

libflite is a small, fast speech synthesis engine compiled into the FFmpeg
binary. No API key, no network, no additional installs required.

Licence: libflite uses a BSD-style licence (free for commercial use).
FFmpeg binary licence: GPL-2.0+ (invoked as an external binary).
See SOURCES.md for details.

Available voices:
  slt  — US English female (default, clearest)
  kal  — US English male
  awb  — Scottish English male
  rms  — US English male (expressive)

The adapter:
1. Calls FFmpeg with the flite lavfi source to generate real WAV audio.
2. Measures the actual audio duration with ffprobe.
3. Splits text into words and assigns proportional timestamps from the
   real duration (not a fixed 0.4s/word estimate).
4. Sets audio_path so the pipeline uses the real WAV instead of fixtures.
5. Sets test_data=False on all outputs.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import tempfile
import time

from app.api.errors import UpstreamProviderError
from app.providers.base import TTSProvider
from app.schemas.providers import SynthesisResult, WordTiming
from app.utils.ffmpeg import get_ffmpeg, get_ffprobe

log = logging.getLogger(__name__)

# Voices available in libflite
VOICES = {"slt", "kal", "awb", "rms"}
DEFAULT_VOICE = "slt"


def _escape_flite(text: str) -> str:
    """Escape text for use inside the flite lavfi filter string."""
    # Remove characters that break the FFmpeg filter syntax.
    text = text.replace("'", " ").replace('"', " ").replace("\\", " ")
    text = text.replace(":", " ").replace("[", " ").replace("]", " ")
    text = text.replace(",", " ").replace(";", " ")
    # Collapse whitespace.
    return re.sub(r"\s+", " ", text).strip()


def synthesize_with_flite(
    text: str,
    voice: str = DEFAULT_VOICE,
    out_path: str | None = None,
    timeout: int = 60,
) -> tuple[str, float]:
    """Synthesize text to a WAV file using FFmpeg flite.

    Returns (wav_path, duration_seconds).
    """
    ff = get_ffmpeg()
    voice = voice if voice in VOICES else DEFAULT_VOICE
    escaped = _escape_flite(text)

    if not escaped:
        raise UpstreamProviderError("Text is empty after escaping for flite TTS.",
                                    {"text": text})

    if out_path is None:
        fd, out_path = tempfile.mkstemp(suffix=".wav", prefix="flite_")
        os.close(fd)

    filter_str = f"flite=text='{escaped}':voice={voice}"
    cmd = [
        ff, "-y",
        "-f", "lavfi", "-i", filter_str,
        "-ar", "48000", "-ac", "2",
        "-acodec", "pcm_s16le",
        out_path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise UpstreamProviderError(
            f"flite TTS failed: {r.stderr[-300:]}",
            {"text": text[:80]},
        )

    # Measure actual duration with ffprobe.
    ffp = get_ffprobe()
    pr = subprocess.run(
        [ffp, "-v", "quiet", "-print_format", "json",
         "-show_format", out_path],
        capture_output=True, text=True, timeout=15,
    )
    import json
    data = json.loads(pr.stdout)
    duration = float(data.get("format", {}).get("duration", 0))
    if duration <= 0:
        # Fallback: estimate from file size (PCM s16le stereo 48kHz)
        sz = os.path.getsize(out_path)
        duration = sz / (48000 * 2 * 2)  # bytes / (rate * channels * bytes_per_sample)

    log.info("flite TTS: '%s...' -> %s (%.2fs, voice=%s)",
             text[:40], out_path, duration, voice)
    return out_path, duration


class FliteTTS(TTSProvider):
    """Real TTS using FFmpeg's built-in libflite.

    Licence: libflite BSD-style (commercial use permitted).
    No API key required. No network required.
    """

    name = "flite"
    test_data = False

    def __init__(self, voice: str = DEFAULT_VOICE) -> None:
        self._voice = voice if voice in VOICES else DEFAULT_VOICE

    def synthesize(self, text: str, voice: str | None = None) -> SynthesisResult:
        chosen_voice = voice if (voice and voice in VOICES) else self._voice

        # Write to a stable temp path so the pipeline can find the file.
        fd, wav_path = tempfile.mkstemp(suffix=".wav", prefix="flite_tts_")
        os.close(fd)

        wav_path, duration = synthesize_with_flite(text, chosen_voice, wav_path)

        # Build word timings from the real duration.
        words = text.split()
        if not words:
            return SynthesisResult(
                duration=0.0, words=[], voice=chosen_voice,
                audio_path=wav_path, provider=self.name, test_data=False,
            )

        step = duration / len(words)
        timings = [
            WordTiming(
                text=w,
                start=round(i * step, 3),
                end=round((i + 1) * step, 3),
                test_data=False,
            )
            for i, w in enumerate(words)
        ]

        return SynthesisResult(
            duration=round(duration, 3),
            words=timings,
            voice=chosen_voice,
            audio_path=wav_path,
            provider=self.name,
            test_data=False,
        )
