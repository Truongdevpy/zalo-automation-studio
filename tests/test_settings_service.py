from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.settings_service import AppSettings, SettingsService


class SettingsServiceTests(unittest.TestCase):
    def test_build_default_contains_runtime_and_storage_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_dir = Path(temp_dir) / "project"
            project_dir.mkdir(parents=True, exist_ok=True)
            (project_dir / "index.js").write_text("console.log('ok')", encoding="utf-8")
            storage_path = Path(temp_dir) / "settings.json"

            service = SettingsService(storage_path=storage_path, default_project_dir=project_dir)
            settings = service.build_default()

            self.assertEqual(settings.project_dir, str(project_dir))
            self.assertEqual(settings.entry_file, "index.js")
            self.assertEqual(settings.data_dir, "data")
            self.assertEqual(settings.log_dir, "logs")
            self.assertEqual(settings.request_timeout_seconds, 180)

    def test_save_and_load_roundtrip_new_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_dir = Path(temp_dir) / "project"
            project_dir.mkdir(parents=True, exist_ok=True)
            (project_dir / "index.js").write_text("console.log('ok')", encoding="utf-8")
            storage_path = Path(temp_dir) / "settings.json"

            service = SettingsService(storage_path=storage_path, default_project_dir=project_dir)
            original = AppSettings(
                project_dir=str(project_dir),
                node_executable="node",
                entry_file="index.js",
                data_dir="custom-data",
                log_dir="custom-logs",
                auto_restart=False,
                max_log_lines=500,
                dark_theme=False,
                max_workers=8,
                request_timeout_seconds=240,
                batch_confirm_threshold=9,
                session_operation_limit=777,
                dry_run=True,
            )
            original.seeding_group_test.enabled = True
            original.seeding_group_test.detect_group_links = True
            original.seeding_group_test.join_detected_groups = True
            original.seeding_group_test.send_welcome_message = True
            original.seeding_group_test.log_join_activity = True
            original.seeding_group_test.message_template_file = "noidung.txt"
            original.seeding_group_test.queue_file = "linknhom.txt"
            original.seeding_group_test.joined_file = "nhomdathamgia.txt"
            original.seeding_group_test.session_link_limit = 55
            service.save(original)

            loaded = service.load()

            self.assertEqual(loaded.data_dir, "custom-data")
            self.assertEqual(loaded.log_dir, "custom-logs")
            self.assertEqual(loaded.max_workers, 8)
            self.assertEqual(loaded.request_timeout_seconds, 240)
            self.assertEqual(loaded.batch_confirm_threshold, 9)
            self.assertEqual(loaded.session_operation_limit, 777)
            self.assertTrue(loaded.dry_run)
            self.assertTrue(loaded.seeding_group_test.enabled)
            self.assertEqual(loaded.seeding_group_test.message_template_file, "noidung.txt")
            self.assertEqual(loaded.seeding_group_test.session_link_limit, 55)


if __name__ == "__main__":
    unittest.main()
