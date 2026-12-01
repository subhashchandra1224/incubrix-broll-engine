"""Footage adapter for Pixabay.

Pixabay Licence: https://pixabay.com/service/license-summary/
Commercial use: permitted. Attribution: not required but appreciated.
API key: free from https://pixabay.com/api/docs/

This adapter:
- Searches the Pixabay video API for clips matching a query.
- Picks the best quality mp4 ≤ 1920px wide.
- Returns FootageClip objects with real licence metadata.
- Raises UpstreamProviderError on network or API failures.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from app.api.errors import UpstreamProviderError
from app.providers.base import FootageProvider
from app.schemas.providers import FootageClip, LicenceInfo

log = logging.getLogger(__name__)

PIXABAY_API = "https://pixabay.com/api/videos/"
LICENCE_NAME = "Pixabay Licence"
LICENCE_URL  = "https://pixabay.com/service/license-summary/"


def _best_video_url(videos: dict) -> tuple[str, int, int]:
    """Return (url, width, height) for the best quality mp4 ≤ 1920px."""
    # Pixabay provides: large (up to 3840), medium (up to 2560),
    # small (up to 1920), tiny (up to 1280).
    for size in ("small", "medium", "large", "tiny"):
        v = videos.get(size, {})
        url = v.get("url", "")
        w   = v.get("width", 0)
        h   = v.get("height", 0)
        if url and w <= 1920:
            return url, w, h
    # Fallback: tiny
    v = videos.get("tiny", {})
    return v.get("url", ""), v.get("width", 0), v.get("height", 0)


class PixabayFootage(FootageProvider):
    """Pixabay video footage.  Requires PIXABAY_API_KEY in environment."""

    name = "pixabay"

    def __init__(self, api_key: str | None = None) -> None:
        if api_key is None:
            from app.config import get_settings
            api_key = get_settings().pixabay_api_key or ""
        self._key = api_key

    def search(
        self,
        query: str,
        aspect_ratio: str | None = None,
        max_results: int = 5,
    ) -> list[FootageClip]:
        if not self._key:
            raise UpstreamProviderError(
                "PIXABAY_API_KEY is not set. Add it to your .env file.",
                {"provider": "pixabay"},
            )

        params = {
            "key":        self._key,
            "q":          query,
            "per_page":   str(max_results),
            "video_type": "all",
            "safesearch": "true",
        }
        url = PIXABAY_API + "?" + urllib.parse.urlencode(params)

        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; broll-engine/1.0)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            raise UpstreamProviderError(
                f"Pixabay API error {exc.code}: {exc.reason}",
                {"url": url},
            )
        except Exception as exc:  # noqa: BLE001
            raise UpstreamProviderError(
                f"Pixabay network error: {exc}",
                {"url": url},
            )

        clips: list[FootageClip] = []
        for hit in data.get("hits", []):
            videos    = hit.get("videos", {})
            dl_url, w, h = _best_video_url(videos)
            if not dl_url:
                continue

            asset_id    = str(hit.get("id", ""))
            page_url    = hit.get("pageURL", "")
            tags        = [t.strip() for t in hit.get("tags", "").split(",") if t.strip()]
            user        = hit.get("user", "Unknown")
            duration    = float(hit.get("duration", 0))
            ai_gen      = bool(hit.get("isAiGenerated", False))

            licence = LicenceInfo(
                provider="pixabay",
                asset_id=asset_id,
                source_url=page_url,
                download_url=dl_url,
                local_path=None,
                license_name=LICENCE_NAME,
                license_url=LICENCE_URL,
                attribution=f"Video by {user} on Pixabay",
                commercial_use=True,
                ai_generated=ai_gen,
            )
            clips.append(FootageClip(
                provider="pixabay",
                asset_id=asset_id,
                description=hit.get("name") or query,
                tags=tags,
                duration_seconds=duration,
                width=w,
                height=h,
                licence=licence,
                test_data=False,
            ))
        return clips
