from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.utils import safe_load_json, safe_save_json, safe_read_text, safe_write_text


@dataclass(slots=True)
class RawConfigResult:
    data: dict[str, Any]
    raw_text: str


class ConfigValidationError(Exception):
    pass


class RawYamlError(Exception):
    pass


class ConfigService:
    CONFIG_NAME = "config.yml"
    AUTOJOIN_CONFIG = Path("plugins") / "autojoin_config.json"

    def load(self, project_dir: Path) -> RawConfigResult:
        config_path = project_dir / self.CONFIG_NAME
        raw_text = safe_read_text(config_path)
        data = self._parse_yaml(raw_text)

        companion = safe_load_json(project_dir / self.AUTOJOIN_CONFIG, {"enabled": False})
        data.setdefault("gemini_api_keys", [])
        data.setdefault("welcome_enabled", bool(data.get("welcome_enabled", True)))
        data.setdefault("antiout_enabled", bool(data.get("antiout_enabled", False)))
        data["autojoin_enabled"] = bool(companion.get("enabled", False))

        return RawConfigResult(data=data, raw_text=raw_text)

    def save_from_form(self, project_dir: Path, form_data: dict[str, Any]) -> None:
        self.validate_form_data(form_data)
        existing = self.load(project_dir).data
        payload = dict(existing)
        payload.update(form_data)
        autojoin_enabled = bool(payload.pop("autojoin_enabled", False))
        config_path = project_dir / self.CONFIG_NAME
        autojoin_path = project_dir / self.AUTOJOIN_CONFIG

        safe_write_text(
            config_path,
            yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, default_flow_style=False),
        )
        safe_save_json(autojoin_path, {"enabled": autojoin_enabled})

    def save_raw(self, project_dir: Path, raw_text: str) -> dict[str, Any]:
        try:
            data = self._parse_yaml(raw_text)
        except RawYamlError:
            raise

        config_path = project_dir / self.CONFIG_NAME
        safe_write_text(config_path, raw_text)
        companion_path = project_dir / self.AUTOJOIN_CONFIG
        if "autojoin_enabled" in data:
            safe_save_json(companion_path, {"enabled": bool(data["autojoin_enabled"])})
        return data

    def validate_form_data(self, form_data: dict[str, Any]) -> None:
        prefix = str(form_data.get("prefix") or "").strip()
        if not prefix:
            raise ConfigValidationError("Prefix khong duoc de trong.")

        admin_ids = form_data.get("admin_bot") or []
        if not isinstance(admin_ids, list):
            raise ConfigValidationError("Admin IDs phai la danh sach.")
        for admin_id in admin_ids:
            if not str(admin_id).strip().isdigit():
                raise ConfigValidationError(f"Admin ID khong hop le: {admin_id}")

        api_keys = form_data.get("gemini_api_keys") or []
        if not isinstance(api_keys, list):
            raise ConfigValidationError("API keys phai la danh sach.")

    def _parse_yaml(self, raw_text: str) -> dict[str, Any]:
        if not raw_text.strip():
            return {}
        try:
            parsed = yaml.safe_load(raw_text) or {}
        except yaml.MarkedYAMLError as error:
            line = error.problem_mark.line + 1 if error.problem_mark else "?"
            column = error.problem_mark.column + 1 if error.problem_mark else "?"
            raise RawYamlError(f"YAML loi tai dong {line}, cot {column}: {error.problem}") from error
        except yaml.YAMLError as error:
            raise RawYamlError(f"YAML loi: {error}") from error

        if not isinstance(parsed, dict):
            raise RawYamlError("config.yml phai la mot object YAML.")
        return parsed
