"""Tests for the FliteTTS provider.

Skipped when ffmpeg/libflite is not available in the current environment.
"""
from __future__ import annotations
import os
import pytest

pytest.importorskip('app.providers.flite_tts')

from app.utils.ffmpeg import ffmpeg_available, ffprobe_available

skip_no_ffmpeg = pytest.mark.skipif(
    not (ffmpeg_available() and ffprobe_available()),
    reason='ffmpeg/ffprobe not in PATH',
)


@skip_no_ffmpeg
def test_flite_synthesize_returns_real_audio(tmp_path, monkeypatch):
    """FliteTTS.synthesize produces a real WAV, non-zero bytes, duration > 0."""
    import app.config as cfg
    monkeypatch.setenv('STORAGE_LOCAL_ROOT', str(tmp_path))
    cfg.reset_settings()
    from app.providers.flite_tts import FliteTTS
    tts = FliteTTS()
    result = tts.synthesize('Hello world this is a test', voice='slt')
    assert result.test_data is False
    assert result.audio_path is not None
    assert os.path.isfile(result.audio_path)
    assert os.path.getsize(result.audio_path) > 0
    assert result.duration > 0.5
    assert len(result.words) > 0
    assert all(w.test_data is False for w in result.words)
    cfg.reset_settings()


@skip_no_ffmpeg
def test_flite_word_timings_cover_duration(tmp_path, monkeypatch):
    """Word timings span the full audio duration."""
    import app.config as cfg
    monkeypatch.setenv('STORAGE_LOCAL_ROOT', str(tmp_path))
    cfg.reset_settings()
    from app.providers.flite_tts import FliteTTS
    tts = FliteTTS()
    result = tts.synthesize('The quick brown fox', voice='slt')
    assert result.words[-1].end <= result.duration + 0.05  # allow tiny rounding
    cfg.reset_settings()


@skip_no_ffmpeg
def test_flite_synthesize_twice_consistent_duration(tmp_path, monkeypatch):
    """Calling synthesize twice with the same text produces consistent durations."""
    import app.config as cfg
    monkeypatch.setenv('STORAGE_LOCAL_ROOT', str(tmp_path))
    cfg.reset_settings()
    from app.providers.flite_tts import FliteTTS
    tts = FliteTTS()
    r1 = tts.synthesize('Consistent duration test', voice='slt')
    r2 = tts.synthesize('Consistent duration test', voice='slt')
    # Both runs should produce audio with the same duration (within 0.1s)
    assert abs(r1.duration - r2.duration) < 0.1
    assert r1.test_data is False
    assert r2.test_data is False
    cfg.reset_settings()


def test_flite_registered_in_factory():
    """The 'flite' provider is registered in the factory when FFmpeg is available."""
    from app.providers import factory
    if not (ffmpeg_available() and ffprobe_available()):
        pytest.skip('ffmpeg not available')
    assert 'flite' in factory._TTS
