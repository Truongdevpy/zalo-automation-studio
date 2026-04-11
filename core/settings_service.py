from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from core.utils import detect_node_executable, discover_entry_files, safe_load_json, safe_save_json


@dataclass(slots=True)
class SeedingScenarioSettings:
    enabled: bool = False
    detect_group_links: bool = True
    join_detected_groups: bool = True
    send_welcome_message: bool = True
    log_join_activity: bool = True
    message_template_file: str = "noidung.txt"
    queue_file: str = "linknhom.txt"
    joined_file: str = "nhomdathamgia.txt"
    session_link_limit: int = 30


@dataclass(slots=True)
class AppSettings:
    project_dir: str
    node_executable: str
    entry_file: str
    data_dir: str
    log_dir: str
    auto_restart: bool = True
    max_log_lines: int = 2000
    dark_theme: bool = True
    max_workers: int = 4
    request_timeout_seconds: int = 180
    batch_confirm_threshold: int = 5
    session_operation_limit: int = 200
    dry_run: bool = False
    seeding_group_test: SeedingScenarioSettings = field(default_factory=SeedingScenarioSettings)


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
            data_dir="data",
            log_dir="logs",
        )

    def load(self) -> AppSettings:
        payload = safe_load_json(self.storage_path)
        defaults = self.build_default()
        seeding_payload = payload.get("seeding_group_test") or {}
        seeding_defaults = defaults.seeding_group_test
        return AppSettings(
            project_dir=str(payload.get("project_dir") or defaults.project_dir),
            node_executable=str(payload.get("node_executable") or defaults.node_executable),
            entry_file=str(payload.get("entry_file") or defaults.entry_file),
            data_dir=str(payload.get("data_dir") or defaults.data_dir),
            log_dir=str(payload.get("log_dir") or defaults.log_dir),
            auto_restart=bool(payload.get("auto_restart", defaults.auto_restart)),
            max_log_lines=int(payload.get("max_log_lines", defaults.max_log_lines)),
            dark_theme=bool(payload.get("dark_theme", defaults.dark_theme)),
            max_workers=int(payload.get("max_workers", defaults.max_workers)),
            request_timeout_seconds=int(payload.get("request_timeout_seconds", defaults.request_timeout_seconds)),
            batch_confirm_threshold=int(payload.get("batch_confirm_threshold", defaults.batch_confirm_threshold)),
            session_operation_limit=int(payload.get("session_operation_limit", defaults.session_operation_limit)),
            dry_run=bool(payload.get("dry_run", defaults.dry_run)),
            seeding_group_test=SeedingScenarioSettings(
                enabled=bool(seeding_payload.get("enabled", seeding_defaults.enabled)),
                detect_group_links=bool(seeding_payload.get("detect_group_links", seeding_defaults.detect_group_links)),
                join_detected_groups=bool(seeding_payload.get("join_detected_groups", seeding_defaults.join_detected_groups)),
                send_welcome_message=bool(seeding_payload.get("send_welcome_message", seeding_defaults.send_welcome_message)),
                log_join_activity=bool(seeding_payload.get("log_join_activity", seeding_defaults.log_join_activity)),
                message_template_file=str(seeding_payload.get("message_template_file") or seeding_defaults.message_template_file),
                queue_file=str(seeding_payload.get("queue_file") or seeding_defaults.queue_file),
                joined_file=str(seeding_payload.get("joined_file") or seeding_defaults.joined_file),
                session_link_limit=int(seeding_payload.get("session_link_limit", seeding_defaults.session_link_limit)),
            ),
        )

    def save(self, settings: AppSettings) -> None:
        safe_save_json(self.storage_path, asdict(settings))
