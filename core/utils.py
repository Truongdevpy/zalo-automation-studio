from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

ANSI_ESCAPE_RE = re.compile(r"\x1B\[[0-?]*[ -/]*[@-~]")


@dataclass(slots=True)
class FileState:
    path: Path
    exists: bool
    size_bytes: int
    modified_at: str
    detail: str = "-"


@dataclass(slots=True)
class NodeRuntimeInfo:
    executable: str
    version_text: str = ""
    major: int | None = None
    minor: int | None = None
    patch: int | None = None
    error: str = ""

    def is_supported(self, minimum_major: int = 20) -> bool:
        return self.major is not None and self.major >= minimum_major


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def strip_ansi_sequences(text: str) -> str:
    return ANSI_ESCAPE_RE.sub("", text or "")


def safe_read_text(path: Path, default: str = "", encoding: str = "utf-8") -> str:
    try:
        return path.read_text(encoding=encoding)
    except FileNotFoundError:
        return default
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return default


def safe_write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
    ensure_directory(path.parent)
    path.write_text(content, encoding=encoding)


def safe_load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if default is None:
        default = {}
    try:
        return json.loads(safe_read_text(path, "{}"))
    except json.JSONDecodeError:
        return dict(default)


def safe_save_json(path: Path, payload: dict[str, Any]) -> None:
    safe_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False))


def format_bytes(size: int) -> str:
    units = ["B", "KB", "MB", "GB"]
    value = float(size)
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1
    return f"{int(value)} {units[index]}" if index == 0 else f"{value:.1f} {units[index]}"


def format_datetime(timestamp: float | None) -> str:
    if timestamp is None:
        return "-"
    return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M:%S")


def file_modified_at(path: Path) -> str:
    try:
        return format_datetime(path.stat().st_mtime)
    except OSError:
        return "-"


def count_lines(path: Path) -> int:
    total = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            total += chunk.count(b"\n")
    return total


def file_state(path: Path, detail: str = "-") -> FileState:
    if not path.exists():
        return FileState(path=path, exists=False, size_bytes=0, modified_at="-", detail=detail)

    return FileState(
        path=path,
        exists=True,
        size_bytes=path.stat().st_size,
        modified_at=file_modified_at(path),
        detail=detail,
    )


def folder_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return total
    for child in path.rglob("*"):
        if child.is_file():
            try:
                total += child.stat().st_size
            except OSError:
                continue
    return total


def detect_node_executable() -> str:
    return shutil.which("node") or ""


def inspect_node_runtime(node_executable: str) -> NodeRuntimeInfo:
    executable = (node_executable or "").strip()
    if not executable:
        return NodeRuntimeInfo(executable="", error="Chua cau hinh Node executable.")

    try:
        completed = subprocess.run(
            [executable, "-v"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return NodeRuntimeInfo(executable=executable, error="Khong tim thay Node executable.")
    except OSError as error:
        return NodeRuntimeInfo(executable=executable, error=f"Khong chay duoc Node executable: {error}")
    except subprocess.TimeoutExpired:
        return NodeRuntimeInfo(executable=executable, error="Kiem tra phien ban Node bi timeout.")

    output = (completed.stdout or completed.stderr or "").strip()
    match = re.search(r"v?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)", output)
    if completed.returncode != 0 and not match:
        return NodeRuntimeInfo(
            executable=executable,
            version_text=output,
            error=output or f"Lenh kiem tra Node that bai voi ma {completed.returncode}.",
        )
    if not match:
        return NodeRuntimeInfo(
            executable=executable,
            version_text=output,
            error="Khong doc duoc phien ban Node.",
        )

    return NodeRuntimeInfo(
        executable=executable,
        version_text=match.group(0),
        major=int(match.group("major")),
        minor=int(match.group("minor")),
        patch=int(match.group("patch")),
    )


def discover_entry_files(project_dir: Path) -> list[str]:
    candidates = []
    for preferred in ["index.js", "Zeid.js"]:
        if (project_dir / preferred).exists():
            candidates.append(preferred)
    for file in sorted(project_dir.glob("*.js")):
        if file.name not in candidates:
            candidates.append(file.name)
    return candidates


def sqlite_row_count(db_path: Path, table_name: str) -> int | None:
    if not db_path.exists():
        return None
    try:
        connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            row = connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
            return int(row[0]) if row else 0
        finally:
            connection.close()
    except sqlite3.Error:
        return None


def open_in_system(path: Path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
            return
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
            return
        subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        pass


def copy_path(source: Path, destination: Path) -> None:
    ensure_directory(destination.parent)
    if source.is_dir():
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(source, destination)
        return
    shutil.copy2(source, destination)


def tail_text(path: Path, max_lines: int = 300) -> str:
    if not path.exists():
        return ""
    lines = safe_read_text(path).splitlines()
    return "\n".join(lines[-max_lines:])
