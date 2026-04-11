from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from core.utils import strip_ansi_sequences


class LogLevel(str, Enum):
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    DEBUG = "DEBUG"


@dataclass(slots=True)
class LogEntry:
    timestamp: str
    stream: str
    level: LogLevel
    message: str


class LogService:
    LEVEL_COLORS = {
        LogLevel.INFO: "#4b5563",
        LogLevel.WARN: "#d97706",
        LogLevel.ERROR: "#dc2626",
        LogLevel.DEBUG: "#2563eb",
    }

    def create_entries_from_chunk(self, chunk: str, stream: str) -> list[LogEntry]:
        entries: list[LogEntry] = []
        for raw_line in chunk.splitlines():
            line = strip_ansi_sequences(raw_line).rstrip()
            if not line:
                continue
            entries.append(
                LogEntry(
                    timestamp=datetime.now().strftime("%H:%M:%S"),
                    stream=stream,
                    level=self.detect_level(line),
                    message=line,
                )
            )
        return entries

    def detect_level(self, message: str) -> LogLevel:
        lowered = message.lower()
        if "error" in lowered or "loi" in lowered or "[err]" in lowered:
            return LogLevel.ERROR
        if "warn" in lowered or "canh bao" in lowered:
            return LogLevel.WARN
        if "debug" in lowered:
            return LogLevel.DEBUG
        return LogLevel.INFO

    def entry_to_html(self, entry: LogEntry) -> str:
        color = self.LEVEL_COLORS[entry.level]
        safe_message = html.escape(entry.message)
        return (
            f"<span style='color:#6b7280'>[{entry.timestamp}]</span> "
            f"<span style='color:{color}; font-weight:600'>[{entry.level.value}]</span> "
            f"<span style='color:#e5e7eb'>{html.escape(entry.stream)}</span> "
            f"<span style='color:#f9fafb'>{safe_message}</span>"
        )

    def export_entries(self, entries: list[LogEntry]) -> str:
        lines = [f"[{entry.timestamp}] [{entry.level.value}] [{entry.stream}] {entry.message}" for entry in entries]
        return "\n".join(lines)
