from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

from core.utils import ensure_directory, safe_load_json, safe_save_json
from core.zca_bridge_service import ZcaBridgeService, ZcaProfile, ZcaExecutionResult


@dataclass(slots=True)
class SessionProfile:
    name: str
    account_file: str
    proxy: str = ""
    login_qrcode: bool = False


class AccountService:
    def __init__(self, storage_path: Path, project_dir: Path, bridge_service: ZcaBridgeService) -> None:
        self.storage_path = storage_path
        self.project_dir = project_dir
        self.bridge_service = bridge_service

    def load_profiles(self) -> list[SessionProfile]:
        payload = safe_load_json(self.storage_path)
        profiles = payload.get("profiles") or []
        result: list[SessionProfile] = []
        for item in profiles:
            if not isinstance(item, dict):
                continue
            result.append(
                SessionProfile(
                    name=str(item.get("name") or "Default"),
                    account_file=str(item.get("account_file") or "account.json"),
                    proxy=str(item.get("proxy") or ""),
                    login_qrcode=bool(item.get("login_qrcode", False)),
                )
            )
        if not result:
            result.append(SessionProfile(name="Default", account_file="account.json"))
        return result

    def save_profiles(self, profiles: list[SessionProfile]) -> None:
        safe_save_json(self.storage_path, {"profiles": [asdict(profile) for profile in profiles]})

    def import_session(self, profile_name: str, account_path: Path, cookie_path: Path) -> SessionProfile:
        session_dir = self.project_dir / "sessions" / profile_name
        ensure_directory(session_dir)
        target_cookie = session_dir / cookie_path.name
        shutil.copy2(cookie_path, target_cookie)
        account_payload = safe_load_json(account_path)
        account_payload["cookie"] = str(Path("sessions") / profile_name / cookie_path.name)
        target_account = session_dir / "account.json"
        safe_save_json(target_account, account_payload)
        return SessionProfile(name=profile_name, account_file=str(Path("sessions") / profile_name / "account.json"))

    def export_session(self, profile: SessionProfile, destination_dir: Path) -> Path:
        ensure_directory(destination_dir)
        source_account = self.project_dir / profile.account_file
        if not source_account.exists():
            raise FileNotFoundError(f"Khong tim thay account file: {source_account}")
        target_dir = destination_dir / profile.name
        ensure_directory(target_dir)
        shutil.copy2(source_account, target_dir / "account.json")
        account_payload = safe_load_json(source_account)
        cookie_file = str(account_payload.get("cookie") or "cookie.json")
        source_cookie = self.project_dir / cookie_file
        if source_cookie.exists():
            shutil.copy2(source_cookie, target_dir / source_cookie.name)
        return target_dir

    def build_bridge_profile(self, profile: SessionProfile) -> ZcaProfile:
        return ZcaProfile(
            name=profile.name,
            account_file=profile.account_file,
            proxy=profile.proxy,
            login_qrcode=profile.login_qrcode,
        )

    def execute(
        self,
        node_executable: str,
        profile: SessionProfile,
        method: str,
        args: list[object] | None = None,
        timeout_seconds: int = 180,
    ) -> ZcaExecutionResult:
        return self.bridge_service.execute(
            node_executable,
            method,
            args=args or [],
            profile=self.build_bridge_profile(profile),
            timeout_seconds=timeout_seconds,
        )
