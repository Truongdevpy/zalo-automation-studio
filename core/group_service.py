from __future__ import annotations

import json
import re
import sqlite3
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.utils import safe_load_json, safe_read_text, safe_write_text, strip_ansi_sequences


GROUP_LINK_PATTERN = re.compile(r"^https://zalo\.me/g/[a-zA-Z0-9]+$")
GROUP_ID_PATTERN = re.compile(r"ID:\s*(\d+)", re.IGNORECASE)


@dataclass(slots=True)
class LinkRecord:
    link: str
    sources: str
    source_files: list[str]
    joined: bool
    group_id: str


@dataclass(slots=True)
class GroupTarget:
    group_id: str
    name: str
    sources: str
    link: str


class GroupService:
    def link_files(self, project_dir: Path) -> dict[str, Path]:
        return {
            "all_zalo_links": project_dir / "plugins" / "links_storage" / "all_zalo_links.txt",
            "linknhom": project_dir / "linknhom.txt",
            "nhomdathamgia": project_dir / "nhomdathamgia.txt",
        }

    def group_files(self, project_dir: Path) -> dict[str, Path]:
        return {
            "groups": project_dir / "groups.txt",
            "joined_map": project_dir / "plugins" / "nhomdathamgia_map.json",
            "sqlite": project_dir / "data" / "sqlite.db",
            "message": project_dir / "noidung.txt",
            "bridge": project_dir / "desktop_group_bridge.js",
        }

    def collect_links(self, project_dir: Path) -> list[LinkRecord]:
        link_paths = self.link_files(project_dir)
        joined_links = set(self._read_links(link_paths["nhomdathamgia"]))
        joined_map = safe_load_json(self.group_files(project_dir)["joined_map"])
        records: dict[str, dict[str, Any]] = {}

        for source_name, file_path in link_paths.items():
            for link in self._read_links(file_path):
                item = records.setdefault(
                    link,
                    {
                        "sources": set(),
                        "files": [],
                        "joined": False,
                        "group_id": "",
                    },
                )
                item["sources"].add(source_name)
                item["files"].append(str(file_path))

        for link, item in records.items():
            item["joined"] = link in joined_links
            group_id = joined_map.get(link)
            if group_id:
                item["group_id"] = str(group_id)

        return sorted(
            [
                LinkRecord(
                    link=link,
                    sources=", ".join(sorted(item["sources"])),
                    source_files=sorted(set(item["files"])),
                    joined=bool(item["joined"]),
                    group_id=str(item["group_id"] or ""),
                )
                for link, item in records.items()
            ],
            key=lambda item: (not item.joined, item.link),
        )

    def collect_groups(self, project_dir: Path) -> list[GroupTarget]:
        files = self.group_files(project_dir)
        groups: dict[str, dict[str, Any]] = {}
        joined_map = safe_load_json(files["joined_map"])

        for group_id in self._read_group_ids(files["groups"]):
            item = groups.setdefault(group_id, {"sources": set(), "name": "", "link": ""})
            item["sources"].add("groups.txt")

        for link, group_id in joined_map.items():
            group_id_text = str(group_id).strip()
            if not group_id_text:
                continue
            item = groups.setdefault(group_id_text, {"sources": set(), "name": "", "link": ""})
            item["sources"].add("nhomdathamgia_map.json")
            if self._is_valid_link(link):
                item["link"] = str(link)

        sqlite_path = files["sqlite"]
        if sqlite_path.exists():
            self._merge_sqlite_groups(sqlite_path, groups)

        return sorted(
            [
                GroupTarget(
                    group_id=group_id,
                    name=str(item["name"] or ""),
                    sources=", ".join(sorted(item["sources"])),
                    link=str(item["link"] or ""),
                )
                for group_id, item in groups.items()
            ],
            key=lambda item: item.group_id,
        )

    def collect_joined_groups(self, project_dir: Path) -> list[GroupTarget]:
        files = self.group_files(project_dir)
        groups: dict[str, dict[str, Any]] = {}
        joined_map = safe_load_json(files["joined_map"])

        for link, group_id in joined_map.items():
            group_id_text = str(group_id).strip()
            if not group_id_text:
                continue
            item = groups.setdefault(group_id_text, {"sources": set(), "name": "", "link": ""})
            item["sources"].add("nhomdathamgia_map.json")
            if self._is_valid_link(str(link)):
                item["link"] = str(link)

        for record in self.collect_links(project_dir):
            if not record.joined or not record.group_id:
                continue
            item = groups.setdefault(record.group_id, {"sources": set(), "name": "", "link": ""})
            item["sources"].add("nhomdathamgia")
            if not item["link"] and self._is_valid_link(record.link):
                item["link"] = record.link

        sqlite_path = files["sqlite"]
        if sqlite_path.exists():
            self._merge_sqlite_groups(sqlite_path, groups, only_existing=True)

        return sorted(
            [
                GroupTarget(
                    group_id=group_id,
                    name=str(item["name"] or ""),
                    sources=", ".join(sorted(item["sources"])),
                    link=str(item["link"] or ""),
                )
                for group_id, item in groups.items()
            ],
            key=lambda item: item.group_id,
        )

    def load_message_template(self, project_dir: Path) -> str:
        return safe_read_text(self.group_files(project_dir)["message"])

    def save_message_template(self, project_dir: Path, text: str) -> None:
        safe_write_text(self.group_files(project_dir)["message"], text)

    def join_links(self, node_executable: str, project_dir: Path, links: list[str]) -> dict[str, Any]:
        return self._run_bridge(node_executable, project_dir, "join_links", {"links": links})

    def send_group_message(
        self,
        node_executable: str,
        project_dir: Path,
        group_ids: list[str],
        message: str,
    ) -> dict[str, Any]:
        return self._run_bridge(
            node_executable,
            project_dir,
            "send_group_message",
            {"group_ids": group_ids, "message": message},
        )

    def _run_bridge(self, node_executable: str, project_dir: Path, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not node_executable:
            raise RuntimeError("Chua cau hinh Node executable.")

        bridge_path = self.group_files(project_dir)["bridge"]
        if not bridge_path.exists():
            raise FileNotFoundError(f"Khong tim thay bridge script: {bridge_path}")

        completed = subprocess.run(
            [node_executable, str(bridge_path), action],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(project_dir),
            timeout=300,
        )

        stdout = strip_ansi_sequences(completed.stdout).strip()
        stderr = strip_ansi_sequences(completed.stderr).strip()
        if completed.returncode != 0:
            raise RuntimeError(stderr or stdout or f"Bridge thoat voi ma {completed.returncode}.")
        if not stdout:
            raise RuntimeError("Bridge khong tra ve JSON.")

        try:
            result = json.loads(stdout)
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Bridge tra ve JSON loi: {error.msg}") from error

        if stderr:
            result["stderr"] = stderr
        return result

    def _read_links(self, file_path: Path) -> list[str]:
        return [line for line in self._read_lines(file_path) if self._is_valid_link(line)]

    def _read_group_ids(self, file_path: Path) -> list[str]:
        ids: list[str] = []
        for line in self._read_lines(file_path):
            if line.isdigit():
                ids.append(line)
                continue
            match = GROUP_ID_PATTERN.search(line)
            if match:
                ids.append(match.group(1))
        return list(dict.fromkeys(ids))

    def _read_lines(self, file_path: Path) -> list[str]:
        return [line.strip() for line in safe_read_text(file_path).splitlines() if line.strip()]

    def _merge_sqlite_groups(self, sqlite_path: Path, groups: dict[str, dict[str, Any]], *, only_existing: bool = False) -> None:
        try:
            connection = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
        except sqlite3.Error:
            return

        try:
            rows = connection.execute("SELECT threadId, data FROM Threads").fetchall()
        except sqlite3.Error:
            connection.close()
            return

        try:
            for thread_id, raw_data in rows:
                group_id = str(thread_id or "").strip()
                if not group_id:
                    continue
                if only_existing and group_id not in groups:
                    continue
                item = groups.setdefault(group_id, {"sources": set(), "name": "", "link": ""})
                item["sources"].add("sqlite.db")
                if not raw_data:
                    continue
                try:
                    payload = json.loads(raw_data)
                except json.JSONDecodeError:
                    continue
                item["name"] = str(
                    payload.get("threadName")
                    or payload.get("groupName")
                    or payload.get("name")
                    or item["name"]
                    or ""
                )
        finally:
            connection.close()

    def _is_valid_link(self, value: str) -> bool:
        return bool(GROUP_LINK_PATTERN.match(value.strip()))
