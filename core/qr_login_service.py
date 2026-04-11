from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QObject, QProcess, pyqtSignal


class QrLoginService(QObject):
    qr_received = pyqtSignal(str, str)
    status_changed = pyqtSignal(str)
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, bridge_path: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.bridge_path = bridge_path
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self._read_stdout)
        self.process.readyReadStandardError.connect(self._read_stderr)
        self.process.finished.connect(self._on_finished)
        self._stdout_buffer = ""
        self._stderr_buffer = ""
        self._stderr_history = ""

    def is_running(self) -> bool:
        return self.process.state() == QProcess.ProcessState.Running

    def start(self, node_executable: str, project_dir: Path, profile: dict[str, Any]) -> None:
        if self.is_running():
            self.stop()
        if not node_executable:
            raise RuntimeError("Chua cau hinh Node executable.")
        if not self.bridge_path.exists():
            raise FileNotFoundError(f"Khong tim thay QR login bridge: {self.bridge_path}")
        self._stdout_buffer = ""
        self._stderr_buffer = ""
        self._stderr_history = ""
        self.process.setWorkingDirectory(str(project_dir))
        profile_arg = json.dumps(profile, ensure_ascii=False)
        self.process.start(node_executable, [str(self.bridge_path), profile_arg])
        self.status_changed.emit("Dang khoi tao QR login...")

    def stop(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.status_changed.emit("QR login da dung.")
            return
        self.process.terminate()
        if not self.process.waitForFinished(2500):
            self.process.kill()
        self.status_changed.emit("QR login da dung.")

    def _read_stdout(self) -> None:
        self._stdout_buffer += bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        lines = self._stdout_buffer.splitlines(keepends=True)
        pending = ""
        if lines and not lines[-1].endswith(("\n", "\r")):
            pending = lines.pop()
        self._stdout_buffer = pending
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                self.status_changed.emit(line)
                continue
            event_type = str(payload.get("type") or "")
            if event_type == "status":
                self.status_changed.emit(str(payload.get("message") or "Dang xu ly..."))
            elif event_type == "qr":
                self.status_changed.emit(str(payload.get("message") or "Da nhan QR code."))
                self.qr_received.emit(str(payload.get("qr_path") or ""), str(payload.get("image") or ""))
            elif event_type == "declined":
                self.failed.emit(str(payload.get("message") or "Ban da tu choi dang nhap QR."))
            elif event_type == "authenticated":
                self.status_changed.emit(str(payload.get("message") or "Da xac thuc QR."))
            elif event_type == "success":
                self.completed.emit(payload)
                self.status_changed.emit(str(payload.get("message") or "Dang nhap QR thanh cong."))

    def _read_stderr(self) -> None:
        self._stderr_buffer += bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
        lines = self._stderr_buffer.splitlines(keepends=True)
        pending = ""
        if lines and not lines[-1].endswith(("\n", "\r")):
            pending = lines.pop()
        self._stderr_buffer = pending
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            self._stderr_history += line + "\n"

    def _on_finished(self) -> None:
        if self.process.exitCode() != 0:
            self.failed.emit(self._extract_error_message())

    def _extract_error_message(self) -> str:
        text = f"{self._stderr_history}\n{self._stderr_buffer}".strip()
        if not text:
            return f"QR login thoat voi ma {self.process.exitCode()}."

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        priority_patterns = [
            "Cannot get scan result",
            "Cannot get confirm result",
            "Cannot get session",
            "Can't get account info",
            "Can't login",
            "QRCode login declined",
            "QR expired",
            "ZcaApiError:",
            "Error:",
        ]
        for pattern in priority_patterns:
            for line in lines:
                if pattern in line:
                    return line
        return lines[-1]
