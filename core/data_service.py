from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.utils import FileState, copy_path, count_lines, file_state, folder_size, format_bytes, sqlite_row_count


@dataclass(slots=True)
class DataSnapshot:
    files: list[FileState]
    links_count: int | None
    groups_count: int | None
    joined_groups_count: int | None
    message_cache_size: str
    users_count: int | None
    threads_count: int | None
    data_dir_size: str


class DataService:
    def collect(self, project_dir: Path) -> DataSnapshot:
        all_links = project_dir / "plugins" / "links_storage" / "all_zalo_links.txt"
        groups_file = project_dir / "groups.txt"
        joined_file = project_dir / "nhomdathamgia.txt"
        message_cache = project_dir / "data" / "message_cache.json"
        db_path = project_dir / "data" / "sqlite.db"

        files = [
            file_state(project_dir / "config.yml"),
            file_state(project_dir / "account.json"),
            file_state(project_dir / "cookie.json"),
            file_state(project_dir / "qr.png"),
            file_state(project_dir / "bot.log"),
            file_state(all_links),
            file_state(groups_file),
            file_state(joined_file),
            file_state(message_cache),
            file_state(db_path),
        ]

        return DataSnapshot(
            files=files,
            links_count=self._safe_count(all_links),
            groups_count=self._safe_count(groups_file),
            joined_groups_count=self._safe_count(joined_file),
            message_cache_size=format_bytes(message_cache.stat().st_size) if message_cache.exists() else "-",
            users_count=sqlite_row_count(db_path, "Users"),
            threads_count=sqlite_row_count(db_path, "Threads"),
            data_dir_size=format_bytes(folder_size(project_dir / "data")),
        )

    def backup(self, project_dir: Path) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_root = project_dir / "backup" / timestamp
        targets = [
            project_dir / "config.yml",
            project_dir / "account.json",
            project_dir / "cookie.json",
            project_dir / "bot.log",
            project_dir / "groups.txt",
            project_dir / "linknhom.txt",
            project_dir / "nhomdathamgia.txt",
            project_dir / "data",
            project_dir / "plugins" / "join_logs",
            project_dir / "plugins" / "links_storage",
        ]

        for source in targets:
            if not source.exists():
                continue
            destination = backup_root / source.relative_to(project_dir)
            copy_path(source, destination)

        return backup_root

    def cleanup(self, project_dir: Path) -> list[str]:
        cleaned: list[str] = []
        targets = [
            project_dir / "qr.png",
            project_dir / "plugins" / "commands" / "temp",
            project_dir / "plugins" / "events" / "temp",
        ]

        for target in targets:
            if not target.exists():
                continue
            if target.is_dir():
                for child in sorted(target.rglob("*"), reverse=True):
                    if child.is_file():
                        child.unlink(missing_ok=True)
                for child in sorted(target.rglob("*"), reverse=True):
                    if child.is_dir():
                        child.rmdir()
                target.rmdir()
            else:
                target.unlink(missing_ok=True)
            cleaned.append(str(target.relative_to(project_dir)))

        for log_file in [project_dir / "bot.log", project_dir / "plugins" / "join_logs" / "autojoin.log", project_dir / "plugins" / "join_logs" / "spamgr.log"]:
            if log_file.exists():
                log_file.write_text("", encoding="utf-8")
                cleaned.append(str(log_file.relative_to(project_dir)))

        message_cache = project_dir / "data" / "message_cache.json"
        if message_cache.exists():
            message_cache.write_text("{}", encoding="utf-8")
            cleaned.append(str(message_cache.relative_to(project_dir)))

        return cleaned

    def _safe_count(self, path: Path) -> int | None:
        if not path.exists():
            return None
        try:
            return count_lines(path)
        except OSError:
            return None
