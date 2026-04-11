from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.audit_log_service import AuditLogService


class AuditLogServiceTests(unittest.TestCase):
    def test_record_and_fetch_recent_events(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "audit.sqlite3"
            service = AuditLogService(database_path)

            service.record_event(
                category="advanced",
                operation="bulk_queue",
                profile_name="Default",
                item_count=3,
                status="success",
                summary="Bulk queue hoan tat.",
                payload={"jobs": ["fetchAccountInfo", "getAllGroups"]},
                warnings=["xac nhan bat buoc"],
                dry_run=False,
            )

            rows = service.fetch_recent()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].operation, "bulk_queue")
            self.assertIn("fetchAccountInfo", rows[0].payload_json)


if __name__ == "__main__":
    unittest.main()
