from __future__ import annotations

from typing import Any

from core.integrations.base_adapter import AdapterResponse, BaseAdapter


class ZnsAdapter(BaseAdapter):
    adapter_id = "zns"
    display_name = "ZNS"
    official = True
    risk_note = "Nguon uu tien cho thong bao mau / tracking_id."

    def capabilities(self) -> dict[str, str]:
        return {
            "test_connection": "Development send",
            "send_text": "Template send",
            "get_recent_messages": "No",
            "upload_file": "No",
            "list_groups": "No",
        }

    def default_headers(self) -> dict[str, str]:
        return {"access_token": str(self.config.get("access_token") or "")}

    def test_connection(self) -> AdapterResponse:
        template_id = str(self.config.get("template_id") or "")
        if not template_id:
            return AdapterResponse(False, None, "", "POST", "", "Can template_id de gui test ZNS che do development.")
        return AdapterResponse(
            ok=False,
            status_code=None,
            request_url="https://business.openapi.zalo.me/message/template",
            request_method="POST",
            response_text="",
            error="ZNS khong co health check bi dong an toan trong adapter. Dung send_test_template() voi mode=development de thu.",
        )

    def send_text(self, **kwargs: Any) -> AdapterResponse:
        payload = {
            "phone": str(kwargs.get("phone") or ""),
            "template_id": str(kwargs.get("template_id") or self.config.get("template_id") or ""),
            "template_data": kwargs.get("template_data") or {},
            "tracking_id": str(kwargs.get("tracking_id") or self.config.get("tracking_id") or ""),
        }
        if bool(kwargs.get("development_mode", self.config.get("development_mode", True))):
            payload["mode"] = "development"
        return self.request(
            "POST",
            "https://business.openapi.zalo.me/message/template",
            headers={**self.default_headers(), "Content-Type": "application/json"},
            json_body=payload,
        )
