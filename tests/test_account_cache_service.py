from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.account_cache_service import AccountCacheService


class AccountCacheServiceTests(unittest.TestCase):
    def test_save_and_load_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            service = AccountCacheService(Path(temp_dir))
            service.save("Default", "getAllGroups", {"items": [1, 2, 3]})
            cached = service.load("Default", "getAllGroups")
            self.assertIsNotNone(cached)
            assert cached is not None
            self.assertEqual(cached["profile_name"], "Default")
            self.assertEqual(cached["cache_key"], "getAllGroups")
            self.assertEqual(cached["payload"], {"items": [1, 2, 3]})


if __name__ == "__main__":
    unittest.main()
