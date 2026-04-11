from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from core.utils import ensure_directory


@dataclass(slots=True)
class AuditLogRecord:
    created_at: str
    category: str
    operation: str
    profile_name: str
    item_count: int
    status: str
    summary: str
    dry_run: bool
    payload_json: str
    warnings_json: str


class AuditLogService:
    """SQLite-backed audit log for user-triggered batch operations."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        ensure_directory(database_path.parent)
        self._initialize()

    def record_event(
        self,
        *,
        category: str,
        operation: str,
        profile_name: str,
        item_count: int,
        status: str,
        summary: str,
        payload: dict[str, Any] | list[Any] | None = None,
        warnings: list[str] | None = None,
        dry_run: bool = False,
    ) -> None:
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                """
                INSERT INTO audit_events (
                    created_at,
                    category,
                    operation,
                    profile_name,
                    item_count,
                    status,
                    summary,
                    dry_run,
                    payload_json,
                    warnings_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    category,
                    operation,
                    profile_name,
                    int(item_count),
                    status,
                    summary,
                    1 if dry_run else 0,
                    json.dumps(payload or {}, ensure_ascii=False),
                    json.dumps(warnings or [], ensure_ascii=False),
                ),
            )
            connection.commit()
        finally:
            connection.close()

    def fetch_recent(self, limit: int = 50) -> list[AuditLogRecord]:
        connection = sqlite3.connect(self.database_path)
        try:
            rows = connection.execute(
                """
                SELECT created_at, category, operation, profile_name, item_count, status, summary, dry_run, payload_json, warnings_json
                FROM audit_events
                ORDER BY id DESC
                LIMIT ?
                """,
                (max(limit, 1),),
            ).fetchall()
        finally:
            connection.close()
        return [
            AuditLogRecord(
                created_at=str(row[0]),
                category=str(row[1]),
                operation=str(row[2]),
                profile_name=str(row[3]),
                item_count=int(row[4]),
                status=str(row[5]),
                summary=str(row[6]),
                dry_run=bool(row[7]),
                payload_json=str(row[8] or ""),
                warnings_json=str(row[9] or ""),
            )
            for row in rows
        ]

    def _initialize(self) -> None:
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    category TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    profile_name TEXT NOT NULL,
                    item_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    dry_run INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    warnings_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            connection.commit()
        finally:
            connection.close()
