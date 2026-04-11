from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.integrations.base_adapter import BaseAdapter
from core.integrations.community_zca_adapter import CommunityZcaAdapter
from core.integrations.official_oa_adapter import OfficialOaAdapter
from core.integrations.webhook_adapter import WebhookAdapter
from core.integrations.zns_adapter import ZnsAdapter
from core.utils import safe_load_json, safe_save_json


@dataclass(slots=True)
class IntegrationSettings:
    official_oa: dict[str, Any]
    zns: dict[str, Any]
    webhook: dict[str, Any]
    community_zca: dict[str, Any]
    explorer_history: list[dict[str, Any]]


class IntegrationService:
    def __init__(self, storage_path: Path) -> None:
        self.storage_path = storage_path

    def defaults(self) -> IntegrationSettings:
        return IntegrationSettings(
            official_oa={
                "app_id": "",
                "oa_id": "",
                "access_token": "",
                "refresh_token": "",
                "secret_key": "",
            },
            zns={
                "app_id": "",
                "template_id": "",
                "tracking_id": "",
                "access_token": "",
                "secret_key": "",
                "development_mode": True,
            },
            webhook={
                "bind_host": "127.0.0.1",
                "bind_port": 8899,
                "secret_key": "",
                "expected_header": "X-ZEvent-Signature",
            },
            community_zca={
                "risk_note": "Unofficial, tham khao repo cong dong. Khong nen xem la kenh production mac dinh.",
            },
            explorer_history=[],
        )

    def load(self) -> IntegrationSettings:
        payload = safe_load_json(self.storage_path)
        defaults = self.defaults()
        return IntegrationSettings(
            official_oa={**defaults.official_oa, **payload.get("official_oa", {})},
            zns={**defaults.zns, **payload.get("zns", {})},
            webhook={**defaults.webhook, **payload.get("webhook", {})},
            community_zca={**defaults.community_zca, **payload.get("community_zca", {})},
            explorer_history=list(payload.get("explorer_history", [])),
        )

    def save(self, settings: IntegrationSettings) -> None:
        safe_save_json(
            self.storage_path,
            {
                "official_oa": settings.official_oa,
                "zns": settings.zns,
                "webhook": settings.webhook,
                "community_zca": settings.community_zca,
                "explorer_history": settings.explorer_history[-50:],
            },
        )

    def build_official_oa_adapter(self, settings: IntegrationSettings) -> OfficialOaAdapter:
        return OfficialOaAdapter(settings.official_oa)

    def build_zns_adapter(self, settings: IntegrationSettings) -> ZnsAdapter:
        return ZnsAdapter(settings.zns)

    def build_webhook_adapter(self, settings: IntegrationSettings) -> WebhookAdapter:
        return WebhookAdapter(settings.webhook)

    def build_community_adapter(self, settings: IntegrationSettings, project_dir: Path) -> CommunityZcaAdapter:
        return CommunityZcaAdapter(settings.community_zca, project_dir)

    def build_adapter(self, adapter_id: str, settings: IntegrationSettings, project_dir: Path) -> BaseAdapter:
        mapping: dict[str, BaseAdapter] = {
            "official_oa": self.build_official_oa_adapter(settings),
            "zns": self.build_zns_adapter(settings),
            "webhook": self.build_webhook_adapter(settings),
            "community_zca": self.build_community_adapter(settings, project_dir),
        }
        if adapter_id not in mapping:
            raise KeyError(f"Adapter khong duoc ho tro: {adapter_id}")
        return mapping[adapter_id]

    def build_all_adapters(self, settings: IntegrationSettings, project_dir: Path) -> list[BaseAdapter]:
        return [
            self.build_official_oa_adapter(settings),
            self.build_zns_adapter(settings),
            self.build_webhook_adapter(settings),
            self.build_community_adapter(settings, project_dir),
        ]

    def capability_rows(self, settings: IntegrationSettings, project_dir: Path) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for adapter in self.build_all_adapters(settings, project_dir):
            capabilities = adapter.capabilities()
            rows.append(
                {
                    "adapter": adapter.display_name,
                    "adapter_id": adapter.adapter_id,
                    "official": "Chinh thuc" if adapter.official else "Cong dong",
                    "risk": adapter.risk_note,
                    "test_connection": capabilities.get("test_connection", "-"),
                    "send_text": capabilities.get("send_text", "-"),
                    "get_recent_messages": capabilities.get("get_recent_messages", "-"),
                    "upload_file": capabilities.get("upload_file", "-"),
                    "list_groups": capabilities.get("list_groups", "-"),
                }
            )
        return rows
