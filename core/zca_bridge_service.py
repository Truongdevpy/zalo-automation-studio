from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from core.utils import strip_ansi_sequences


@dataclass(slots=True)
class ZcaProfile:
    name: str
    account_file: str = "account.json"
    proxy: str = ""
    login_qrcode: bool = False


@dataclass(slots=True)
class ZcaExecutionResult:
    ok: bool
    method: str
    args: list[Any]
    result: Any
    stderr: str = ""


class ZcaBridgeService:
    def __init__(self, project_dir: Path) -> None:
        self.project_dir = project_dir

    @property
    def bridge_path(self) -> Path:
        return self.project_dir / "node_bridge" / "zca_operator_bridge.js"

    @property
    def events_bridge_path(self) -> Path:
        return self.project_dir / "node_bridge" / "zca_operator_events.js"

    def execute(
        self,
        node_executable: str,
        method: str,
        args: list[Any] | None = None,
        profile: ZcaProfile | None = None,
        timeout_seconds: int = 180,
    ) -> ZcaExecutionResult:
        if not node_executable:
            raise RuntimeError("Chua cau hinh Node executable.")
        if not self.bridge_path.exists():
            raise FileNotFoundError(f"Khong tim thay bridge: {self.bridge_path}")

        payload = {
            "action": "execute",
            "method": method,
            "args": args or [],
            "profile": asdict(profile) if profile else {},
        }

        completed = subprocess.run(
            [node_executable, str(self.bridge_path)],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(self.project_dir),
            timeout=timeout_seconds,
        )

        stdout = strip_ansi_sequences(completed.stdout).strip()
        stderr = strip_ansi_sequences(completed.stderr).strip()
        if completed.returncode != 0:
            raise RuntimeError(stderr or stdout or f"Bridge thoat voi ma {completed.returncode}.")

        try:
            parsed = json.loads(stdout or "{}")
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Bridge tra ve JSON loi: {error.msg}") from error

        return ZcaExecutionResult(
            ok=bool(parsed.get("ok", True)),
            method=str(parsed.get("method") or method),
            args=list(parsed.get("args") or (args or [])),
            result=parsed.get("result"),
            stderr=stderr,
        )
