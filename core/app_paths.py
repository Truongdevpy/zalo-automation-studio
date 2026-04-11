from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.settings_service import AppSettings


@dataclass(slots=True, frozen=True)
class AppPaths:
    """Centralized filesystem layout for the desktop application."""

    project_dir: Path
    data_dir: Path
    log_dir: Path
    settings_file: Path
    integration_settings_file: Path
    profiles_file: Path
    audit_db_path: Path

    @classmethod
    def from_settings(cls, settings: AppSettings, root_dir: Path) -> "AppPaths":
        project_dir = Path(settings.project_dir).resolve()
        data_dir = Path(settings.data_dir).expanduser()
        log_dir = Path(settings.log_dir).expanduser()
        if not data_dir.is_absolute():
            data_dir = (project_dir / data_dir).resolve()
        if not log_dir.is_absolute():
            log_dir = (project_dir / log_dir).resolve()

        root_dir = root_dir.resolve()
        return cls(
            project_dir=project_dir,
            data_dir=data_dir,
            log_dir=log_dir,
            settings_file=root_dir / "desktop_manager_settings.json",
            integration_settings_file=root_dir / "desktop_integration_settings.json",
            profiles_file=root_dir / "desktop_zca_profiles.json",
            audit_db_path=data_dir / "desktop_audit.sqlite3",
        )
