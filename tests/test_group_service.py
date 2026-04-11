from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.group_service import GroupService
from core.utils import strip_ansi_sequences


class GroupServiceTests(unittest.TestCase):
    def test_strip_ansi_sequences_removes_console_color_codes(self) -> None:
        self.assertEqual(strip_ansi_sequences("\x1b[31mERROR\x1b[0m Logged in as 123"), "ERROR Logged in as 123")

    def test_collect_joined_groups_uses_joined_map_and_existing_sqlite_rows_only(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_dir = Path(temp_dir)
            plugins_dir = project_dir / "plugins"
            data_dir = project_dir / "data"
            plugins_dir.mkdir(parents=True, exist_ok=True)
            data_dir.mkdir(parents=True, exist_ok=True)

            joined_map_path = plugins_dir / "nhomdathamgia_map.json"
            joined_map_path.write_text(
                json.dumps({"https://zalo.me/g/abc123": "123456789"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (project_dir / "nhomdathamgia.txt").write_text("https://zalo.me/g/abc123\n", encoding="utf-8")

            sqlite_path = data_dir / "sqlite.db"
            connection = sqlite3.connect(sqlite_path)
            try:
                connection.execute("CREATE TABLE Threads (threadId TEXT, data TEXT)")
                connection.execute(
                    "INSERT INTO Threads (threadId, data) VALUES (?, ?)",
                    ("123456789", json.dumps({"threadName": "Nhóm đã tham gia"}, ensure_ascii=False)),
                )
                connection.execute(
                    "INSERT INTO Threads (threadId, data) VALUES (?, ?)",
                    ("999999999", json.dumps({"threadName": "Khong duoc lay"}, ensure_ascii=False)),
                )
                connection.commit()
            finally:
                connection.close()

            service = GroupService()
            groups = service.collect_joined_groups(project_dir)

            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0].group_id, "123456789")
            self.assertEqual(groups[0].name, "Nhóm đã tham gia")
            self.assertIn("nhomdathamgia_map.json", groups[0].sources)


if __name__ == "__main__":
    unittest.main()
