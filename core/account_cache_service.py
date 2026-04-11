from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any

from core.utils import ensure_directory, safe_load_json, safe_save_json


SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


class AccountCacheService:
    """Stores reusable account API payloads for quick reload from local cache."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        ensure_directory(self.cache_dir)

    def save(self, profile_name: str, cache_key: str, payload: Any) -> Path:
        path = self._cache_path(profile_name, cache_key)
        safe_save_json(
            path,
            {
                "profile_name": profile_name,
                "cache_key": cache_key,
                "updated_at": datetime.now().isoformat(timespec="seconds"),
                "payload": payload,
            },
        )
        return path

    def load(self, profile_name: str, cache_key: str) -> dict[str, Any] | None:
        path = self._cache_path(profile_name, cache_key)
        if not path.exists():
            return None
        payload = safe_load_json(path)
        if not payload:
            return None
        return payload

    def _cache_path(self, profile_name: str, cache_key: str) -> Path:
        safe_profile = SAFE_NAME_RE.sub("_", profile_name.strip() or "default")
        safe_key = SAFE_NAME_RE.sub("_", cache_key.strip() or "cache")
        return self.cache_dir / f"{safe_profile}.{safe_key}.json"
