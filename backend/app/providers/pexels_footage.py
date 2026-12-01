"""Footage adapter for Pexels.

Pexels Licence: https://www.pexels.com/license/
Commercial use: permitted with attribution.
API key: free from https://www.pexels.com/api/
Set PIXABAY_API_KEY ... wait — Pexels uses PEXELS_API_KEY in config.

This adapter:
- Searches the Pexels video API for clips matching a query.
- Filters by orientation (landscape/portrait/square) where possible.
- Returns FootageClip objects with real licence metadata.
- Raises UpstreamProviderError on network or API failures so the
  provider fallback chain can try another source.
"""
from __future__ import annotations

import logging
import os
import urllib.error
import urllib.request
import json

from app.api.errors import UpstreamProviderError
from app.providers.base import FootageProvider
from app.schemas.providers import FootageClip, LicenceInfo

log = logging.getLogger(__name__)

PEXELS_VIDEO_SEARCH = "https://api.pexels.com/v1/videos/search"
LICENCE_NAME = "Pexels Licence"
LICENCE_URL  = "https://www.pexels.com/license/"


def _orientation(aspect_ratio: str | None) -> str | None:
    if aspect_ratio == "16:9":
        return "landscape"
    if aspect_ratio == "9:16":
        return "portrait"
    if aspect_ratio == "1:1":
        return "square"
    return None


def _best_file(video_files: list[dict]) -> dict | None:
    """Pick the best quality mp4 file from a Pexels video's file list."""
    mp4s = [f for f in video_files if f.get("file_type") == "video/mp4"]
    if not mp4s:
        mp4s = video_files
    # Sort by width descending; prefer ≤ 1920 to avoid huge files.
    mp4s.sort(key=lambda f: f.get("width", 0), reverse=True)
    suitable = [f for f in mp4s if f.get("width", 9999) <= 1920]
    return suitable[0] if suitable else (mp4s[0] if mp4s else None)


class PexelsFootage(FootageProvider):
    """Pexels video footage. Requires PEXELS_API_KEY in environment."""

    name = "pexels"

    def __init__(self, api_key: str | None = None) -> None:
        if api_key is None:
            from app.config import get_settings
            api_key = get_settings().pexels_api_key or ""
        self._key = api_key

    def search(
        self,
        query: str,
        aspect_ratio: str | None = None,
        max_results: int = 5,
    ) -> list[FootageClip]:
        params = f"query={urllib.parse.quote(query)}&per_page={max_results}"
        orient = _orientation(aspect_ratio)
        if orient:
            params += f"&orientation={orient}"
        url = f"{PEXELS_VIDEO_SEARCH}?{params}"

        if not self._key:
            raise UpstreamProviderError(
                "PEXELS_API_KEY is not set. Add it to your .env file.",
                {"provider": "pexels"},
            )

        req = urllib.request.Request(
            url,
            headers={"Authorization": self._key},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            raise UpstreamProviderError(
                f"Pexels API error {exc.code}: {exc.reason}",
                {"url": url},
            )
        except Exception as exc:  # noqa: BLE001
            raise UpstreamProviderError(
                f"Pexels network error: {exc}",
                {"url": url},
            )

        clips: list[FootageClip] = []
        for video in data.get("videos", []):
            best = _best_file(video.get("video_files", []))
            if best is None:
                continue

            photographer = video.get("user", {}).get("name", "Unknown")
            video_url    = video.get("url", "")
            asset_id     = str(video.get("id", ""))

            licence = LicenceInfo(
                provider="pexels",
                asset_id=asset_id,
                source_url=video_url,
                download_url=best.get("link"),
                local_path=None,
                license_name=LICENCE_NAME,
                license_url=LICENCE_URL,
                attribution=f"Video by {photographer} on Pexels",
                commercial_use=True,
                ai_generated=False,
            )
            clips.append(FootageClip(
                provider="pexels",
                asset_id=asset_id,
                description=query,
                tags=[t.strip() for t in video.get("tags", [])],
                duration_seconds=float(video.get("duration", 0)),
                width=best.get("width", 0),
                height=best.get("height", 0),
                licence=licence,
                test_data=False,
            ))
        return clips


# Fix missing import at module level
import urllib.parse  # noqa: E402
