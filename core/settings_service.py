from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from core.utils import detect_node_executable, discover_entry_files, safe_load_json, safe_save_json


@dataclass(slots=True)
class AppSettings:
    project_dir: str
    node_executable: str
    entry_file: str
    auto_restart: bool = True
    max_log_lines: int = 2000
    dark_theme: bool = True


class SettingsService:
    def __init__(self, storage_path: Path, default_project_dir: Path) -> None:
        self.storage_path = storage_path
        self.default_project_dir = default_project_dir

    def build_default(self) -> AppSettings:
        entry_files = discover_entry_files(self.default_project_dir)
        return AppSettings(
            project_dir=str(self.default_project_dir),
            node_executable=detect_node_executable(),
            entry_file=entry_files[0] if entry_files else "index.js",
        )

    def load(self) -> AppSettings:
        payload = safe_load_json(self.storage_path)
        defaults = self.build_default()
        return AppSettings(
            project_dir=str(payload.get("project_dir") or defaults.project_dir),
            node_executable=str(payload.get("node_executable") or defaults.node_executable),
            entry_file=str(payload.get("entry_file") or defaults.entry_file),
            auto_restart=bool(payload.get("auto_restart", defaults.auto_restart)),
            max_log_lines=int(payload.get("max_log_lines", defaults.max_log_lines)),
            dark_theme=bool(payload.get("dark_theme", defaults.dark_theme)),
        )

    def save(self, settings: AppSettings) -> None:
        safe_save_json(self.storage_path, asdict(settings))
