from __future__ import annotations

from pathlib import Path

from core.integrations.base_adapter import AdapterResponse, BaseAdapter


class CommunityZcaAdapter(BaseAdapter):
    adapter_id = "community_zca"
    display_name = "Community zca-js"
    official = False

    def __init__(self, config: dict[str, object], project_dir: Path) -> None:
        super().__init__(config)
        self.project_dir = project_dir
        self.risk_note = str(config.get("risk_note") or "Unofficial adapter")

    def capabilities(self) -> dict[str, str]:
        return {
            "test_connection": "Session only",
            "send_text": "Handled by Node bot",
            "get_recent_messages": "Handled by Node bot",
            "upload_file": "Handled by Node bot",
            "list_groups": "Handled by Node bot",
        }

    def test_connection(self) -> AdapterResponse:
        account_file = self.project_dir / "account.json"
        cookie_file = self.project_dir / "cookie.json"
        if account_file.exists() and cookie_file.exists():
            return AdapterResponse(True, 200, str(account_file), "LOCAL", "Session files ton tai.", "")
        return AdapterResponse(False, None, str(account_file), "LOCAL", "", "Thieu account.json hoac cookie.json cho nguon unofficial.")
