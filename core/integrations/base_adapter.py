from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


@dataclass(slots=True)
class AdapterResponse:
    ok: bool
    status_code: int | None
    request_url: str
    request_method: str
    response_text: str
    error: str = ""


class BaseAdapter:
    adapter_id = "base"
    display_name = "Base Adapter"
    official = False
    risk_note = "Unknown"

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.timeout = 20

    def default_headers(self) -> dict[str, str]:
        return {}

    def capabilities(self) -> dict[str, str]:
        raise NotImplementedError

    def test_connection(self) -> AdapterResponse:
        raise NotImplementedError

    def send_text(self, **kwargs: Any) -> AdapterResponse:
        return AdapterResponse(False, None, "", "POST", "", "Adapter chua ho tro send_text().")

    def get_recent_messages(self, **kwargs: Any) -> AdapterResponse:
        return AdapterResponse(False, None, "", "GET", "", "Adapter chua ho tro get_recent_messages().")

    def upload_file(self, file_path: Path, **kwargs: Any) -> AdapterResponse:
        return AdapterResponse(False, None, "", "POST", "", f"Adapter chua ho tro upload_file() cho {file_path}.")

    def list_groups(self, **kwargs: Any) -> AdapterResponse:
        return AdapterResponse(False, None, "", "GET", "", "Adapter chua ho tro list_groups().")

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> AdapterResponse:
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_body,
                data=data,
                files=files,
                timeout=self.timeout,
            )
            return AdapterResponse(
                ok=response.ok,
                status_code=response.status_code,
                request_url=response.url,
                request_method=method.upper(),
                response_text=response.text,
                error="" if response.ok else f"HTTP {response.status_code}",
            )
        except requests.RequestException as error:
            return AdapterResponse(
                ok=False,
                status_code=None,
                request_url=url,
                request_method=method.upper(),
                response_text="",
                error=str(error),
            )
