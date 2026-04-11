from __future__ import annotations

from core.zca_bridge_service import ZcaBridgeService, ZcaExecutionResult, ZcaProfile


class GroupAdminService:
    def __init__(self, bridge_service: ZcaBridgeService) -> None:
        self.bridge_service = bridge_service

    def execute(self, node_executable: str, profile: ZcaProfile, method: str, args: list[object]) -> ZcaExecutionResult:
        return self.bridge_service.execute(node_executable, method, args=args, profile=profile)
