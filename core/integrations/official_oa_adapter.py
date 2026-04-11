from __future__ import annotations

from pathlib import Path
from typing import Any

from core.integrations.base_adapter import AdapterResponse, BaseAdapter


class OfficialOaAdapter(BaseAdapter):
    adapter_id = "official_oa"
    display_name = "Official OA"
    official = True
    risk_note = "Nguon uu tien. Huong toi OA/OpenAPI chinh thuc."

    def capabilities(self) -> dict[str, str]:
        return {
            "test_connection": "Yes",
            "send_text": "Yes",
            "get_recent_messages": "Yes",
            "upload_file": "Yes",
            "list_groups": "Limited",
        }

    def default_headers(self) -> dict[str, str]:
        headers = {"access_token": str(self.config.get("access_token") or "")}
        if self.config.get("secret_key"):
            headers["secret_key"] = str(self.config["secret_key"])
        return headers

    def test_connection(self) -> AdapterResponse:
        return self.request(
            "GET",
            "https://openapi.zalo.me/v3.0/oa/getoa",
            headers=self._headers(),
        )

    def send_text(self, *, user_id: str, message: str) -> AdapterResponse:
        return self.request(
            "POST",
            "https://openapi.zalo.me/v3.0/oa/message/cs",
            headers=self._headers(content_type="application/json"),
            json_body={
                "recipient": {"user_id": user_id},
                "message": {"text": message},
            },
        )

    def get_recent_messages(self, *, offset: int = 0, count: int = 20) -> AdapterResponse:
        return self.request(
            "GET",
            "https://openapi.zalo.me/v2.0/oa/listrecentchat",
            headers=self._headers(),
            params={"offset": offset, "count": count},
        )

    def upload_file(self, file_path: Path, **kwargs: Any) -> AdapterResponse:
        if not file_path.exists():
            return AdapterResponse(False, None, "", "POST", "", f"Khong tim thay file: {file_path}")
        with file_path.open("rb") as handle:
            return self.request(
                "POST",
                "https://openapi.zalo.me/v2.0/oa/upload/file",
                headers=self._headers(),
                files={"file": (file_path.name, handle, "application/octet-stream")},
            )

    def list_groups(self, **kwargs: Any) -> AdapterResponse:
        return AdapterResponse(
            ok=False,
            status_code=None,
            request_url="",
            request_method="GET",
            response_text="",
            error="Official OA API khong co endpoint group list ro rang trong adapter nay. Dung API Explorer neu can thu endpoint GMF/webhook cu the.",
        )

    def refresh_access_token(self) -> AdapterResponse:
        return self.request(
            "POST",
            "https://oauth.zaloapp.com/v4/oa/access_token",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "secret_key": str(self.config.get("secret_key") or ""),
            },
            data={
                "app_id": str(self.config.get("app_id") or ""),
                "refresh_token": str(self.config.get("refresh_token") or ""),
                "grant_type": "refresh_token",
            },
        )

    def _headers(self, content_type: str | None = None) -> dict[str, str]:
        headers = self.default_headers()
        if content_type:
            headers["Content-Type"] = content_type
        return headers
