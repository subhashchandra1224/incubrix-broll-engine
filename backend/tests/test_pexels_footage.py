"""Tests for the PexelsFootage provider (mocked HTTP — no real API key needed)."""
from __future__ import annotations
import json
import unittest.mock as mock

import pytest

from app.providers.pexels_footage import PexelsFootage
from app.api.errors import UpstreamProviderError


_FAKE_RESPONSE = {
    'videos': [
        {
            'id': 12345,
            'url': 'https://www.pexels.com/video/12345',
            'duration': 10,
            'user': {'name': 'Test Author'},
            'video_files': [
                {'id': 1, 'width': 1920, 'height': 1080, 'file_type': 'video/mp4',
                 'link': 'https://cdn.pexels.com/video/12345/1920.mp4'},
                {'id': 2, 'width': 1280, 'height': 720, 'file_type': 'video/mp4',
                 'link': 'https://cdn.pexels.com/video/12345/1280.mp4'},
            ],
        },
        {
            'id': 67890,
            'url': 'https://www.pexels.com/video/67890',
            'duration': 8,
            'user': {'name': 'Another Author'},
            'video_files': [
                {'id': 3, 'width': 1080, 'height': 1920, 'file_type': 'video/mp4',
                 'link': 'https://cdn.pexels.com/video/67890/1080.mp4'},
            ],
        },
    ]
}


def _make_provider(api_key='test_key_123', monkeypatch=None):
    if monkeypatch:
        monkeypatch.setenv('PEXELS_API_KEY', api_key)
        import app.config as cfg
        cfg.reset_settings()
    return PexelsFootage()


def _mock_urlopen(fake_data):
    response_bytes = json.dumps(fake_data).encode('utf-8')
    mock_resp = mock.MagicMock()
    mock_resp.read.side_effect = [response_bytes, b'']
    mock_resp.__enter__ = mock.MagicMock(return_value=mock_resp)
    mock_resp.__exit__ = mock.MagicMock(return_value=False)
    return mock_resp


def test_pexels_search_returns_clips(monkeypatch):
    """search() returns FootageClip objects with correct licence fields."""
    monkeypatch.setenv('PEXELS_API_KEY', 'fake_key')
    import app.config as cfg
    cfg.reset_settings()
    provider = PexelsFootage()
    with mock.patch('urllib.request.urlopen', return_value=_mock_urlopen(_FAKE_RESPONSE)):
        clips = provider.search('ocean waves', max_results=5)
    assert len(clips) == 2
    c = clips[0]
    assert c.provider == 'pexels'
    assert c.test_data is False
    assert c.licence.commercial_use is True
    assert c.licence.license_name == 'Pexels Licence'
    assert 'pexels.com/license' in c.licence.license_url
    assert 'Test Author' in c.licence.attribution
    assert c.licence.ai_generated is False
    cfg.reset_settings()


def test_pexels_best_quality_selected(monkeypatch):
    """The highest-resolution mp4 file is chosen as download_url."""
    monkeypatch.setenv('PEXELS_API_KEY', 'fake_key')
    import app.config as cfg
    cfg.reset_settings()
    provider = PexelsFootage()
    with mock.patch('urllib.request.urlopen', return_value=_mock_urlopen(_FAKE_RESPONSE)):
        clips = provider.search('ocean', max_results=5)
    # First video has 1920x1080 as the highest resolution
    assert '1920' in clips[0].licence.download_url
    cfg.reset_settings()


def test_pexels_aspect_ratio_filter_16_9(monkeypatch):
    """aspect_ratio='16:9' passes 'orientation=landscape' to the API query."""
    import app.config as cfg
    monkeypatch.setenv('PEXELS_API_KEY', 'fake_key')
    cfg.reset_settings()
    provider = PexelsFootage()
    captured_urls = []
    original_urlopen = __import__('urllib.request', fromlist=['urlopen']).urlopen
    def patched_urlopen(req, **kwargs):
        captured_urls.append(req.full_url if hasattr(req, 'full_url') else str(req))
        return _mock_urlopen(_FAKE_RESPONSE)
    with mock.patch('urllib.request.urlopen', side_effect=patched_urlopen):
        clips = provider.search('ocean', aspect_ratio='16:9', max_results=5)
    # Verify orientation=landscape was sent to the API
    assert any('landscape' in url for url in captured_urls), (
        f"Expected 'landscape' in API URL, got: {captured_urls}"
    )
    # Clips are returned (filtering is done by Pexels server-side)
    assert len(clips) > 0
    cfg.reset_settings()


def test_pexels_no_api_key_raises(monkeypatch):
    """search() raises UpstreamProviderError when PEXELS_API_KEY is not set."""
    monkeypatch.delenv('PEXELS_API_KEY', raising=False)
    import app.config as cfg
    cfg.reset_settings()
    provider = PexelsFootage()
    with pytest.raises(UpstreamProviderError):
        provider.search('test')
    cfg.reset_settings()


def test_pexels_http_error_raises(monkeypatch):
    """HTTP errors from Pexels are wrapped in UpstreamProviderError."""
    import urllib.error
    monkeypatch.setenv('PEXELS_API_KEY', 'fake_key')
    import app.config as cfg
    cfg.reset_settings()
    provider = PexelsFootage()
    with mock.patch('urllib.request.urlopen',
                   side_effect=urllib.error.HTTPError(None, 429, 'Too Many Requests', {}, None)):
        with pytest.raises(UpstreamProviderError):
            provider.search('test')
    cfg.reset_settings()


def test_pexels_registered_in_factory():
    """The 'pexels' provider is registered in the factory."""
    from app.providers import factory
    assert 'pexels' in factory._FOOTAGE
