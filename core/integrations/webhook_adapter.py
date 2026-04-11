from __future__ import annotations

import hashlib
import hmac
import json
import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

from core.integrations.base_adapter import AdapterResponse, BaseAdapter


@dataclass(slots=True)
class WebhookEvent:
    timestamp: str
    event_type: str
    signature_valid: bool
    raw_json: str


class WebhookAdapter(BaseAdapter):
    adapter_id = "webhook"
    display_name = "Webhook Monitor"
    official = True
    risk_note = "Dung de monitor webhook OA / ZNS theo secret key."

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._callback: Callable[[WebhookEvent], None] | None = None

    def capabilities(self) -> dict[str, str]:
        return {
            "test_connection": "Local listener",
            "send_text": "No",
            "get_recent_messages": "Receive only",
            "upload_file": "No",
            "list_groups": "No",
        }

    def test_connection(self) -> AdapterResponse:
        status = "running" if self.is_running() else "stopped"
        url = self.webhook_url()
        return AdapterResponse(True, 200, url, "LOCAL", f"Webhook server {status}: {url}", "")

    def webhook_url(self) -> str:
        host = str(self.config.get("bind_host") or "127.0.0.1")
        port = int(self.config.get("bind_port") or 8899)
        return f"http://{host}:{port}/"

    def is_running(self) -> bool:
        return self._server is not None

    def start_server(self, callback: Callable[[WebhookEvent], None]) -> None:
        if self._server is not None:
            return

        self._callback = callback
        host = str(self.config.get("bind_host") or "127.0.0.1")
        port = int(self.config.get("bind_port") or 8899)
        adapter = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                payload_bytes = self.rfile.read(length)
                payload = payload_bytes.decode("utf-8", errors="replace")
                signature = self.headers.get(str(adapter.config.get("expected_header") or "X-ZEvent-Signature"), "")
                signature_valid = adapter.verify_signature(payload, signature)

                try:
                    event_payload = json.loads(payload)
                    event_type = str(event_payload.get("event_name") or event_payload.get("message") or "unknown")
                except json.JSONDecodeError:
                    event_type = "invalid_json"

                if adapter._callback:
                    adapter._callback(
                        WebhookEvent(
                            timestamp=__import__("datetime").datetime.now().strftime("%H:%M:%S"),
                            event_type=event_type,
                            signature_valid=signature_valid,
                            raw_json=payload,
                        )
                    )

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')

            def log_message(self, format: str, *args: Any) -> None:
                return

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop_server(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        self._server = None
        self._thread = None

    def verify_signature(self, payload: str, signature_header: str) -> bool:
        secret_key = str(self.config.get("secret_key") or "")
        if not secret_key or not signature_header:
            return False
        expected_raw = hmac.new(secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
        candidate = signature_header.replace("mac=", "").strip()
        return hmac.compare_digest(expected_raw, candidate) or candidate.endswith(expected_raw)
