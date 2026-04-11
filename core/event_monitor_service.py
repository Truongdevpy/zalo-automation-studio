from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QObject, QProcess, pyqtSignal


class EventMonitorService(QObject):
    event_received = pyqtSignal(object)
    stderr_received = pyqtSignal(str)
    status_changed = pyqtSignal(str)

    def __init__(self, bridge_path: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.bridge_path = bridge_path
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self._read_stdout)
        self.process.readyReadStandardError.connect(self._read_stderr)
        self.process.finished.connect(self._on_finished)
        self._stdout_buffer = ""

    def is_running(self) -> bool:
        return self.process.state() == QProcess.ProcessState.Running

    def start(
        self,
        node_executable: str,
        project_dir: Path,
        listeners: list[str],
        profile: dict[str, Any] | None = None,
    ) -> None:
        if self.is_running():
            self.stop()
        if not node_executable:
            raise RuntimeError("Chua cau hinh Node executable.")
        if not self.bridge_path.exists():
            raise FileNotFoundError(f"Khong tim thay events bridge: {self.bridge_path}")
        listener_arg = ",".join(listeners)
        self.process.setWorkingDirectory(str(project_dir))
        profile_arg = json.dumps(profile or {}, ensure_ascii=False)
        self.process.start(node_executable, [str(self.bridge_path), listener_arg, profile_arg])
        self.status_changed.emit("starting")

    def stop(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.status_changed.emit("stopped")
            return
        self.process.terminate()
        if not self.process.waitForFinished(2500):
            self.process.kill()
        self.status_changed.emit("stopped")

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
                self.stderr_received.emit(line)
                continue
            if payload.get("type") == "ready":
                self.status_changed.emit("running")
            else:
                self.event_received.emit(payload)

    def _read_stderr(self) -> None:
        message = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace").strip()
        if message:
            self.stderr_received.emit(message)

    def _on_finished(self) -> None:
        self.status_changed.emit("stopped")
