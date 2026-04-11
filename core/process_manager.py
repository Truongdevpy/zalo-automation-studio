from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal

from core.log_service import LogEntry, LogLevel, LogService
from core.utils import inspect_node_runtime


@dataclass(slots=True)
class ProcessSnapshot:
    status: str
    project_dir: str
    entry_file: str
    uptime_text: str
    last_exit_code: int | None
    last_crash_reason: str
    recent_error_count: int
    is_running: bool


class ProcessManager(QObject):
    snapshot_changed = pyqtSignal(object)
    log_received = pyqtSignal(object)
    stderr_received = pyqtSignal(object)
    status_message = pyqtSignal(str)

    def __init__(self, log_service: LogService, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.log_service = log_service
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.started.connect(self._on_started)
        self.process.readyReadStandardOutput.connect(self._read_stdout)
        self.process.readyReadStandardError.connect(self._read_stderr)
        self.process.finished.connect(self._on_finished)
        self.process.errorOccurred.connect(self._on_process_error)

        self._uptime_timer = QTimer(self)
        self._uptime_timer.setInterval(1000)
        self._uptime_timer.timeout.connect(self._emit_snapshot)

        self.project_dir = Path.cwd()
        self.node_executable = ""
        self.entry_file = "index.js"
        self.auto_restart = True
        self.status = "Offline"
        self.started_at: datetime | None = None
        self.last_exit_code: int | None = None
        self.last_crash_reason = ""
        self.recent_error_count = 0
        self._expected_stop = False
        self._restart_pending = False
        self._stdout_buffer = ""
        self._stderr_buffer = ""
        self.minimum_supported_node_major = 20

    def configure(self, project_dir: Path, node_executable: str, entry_file: str, auto_restart: bool) -> None:
        self.project_dir = project_dir
        self.node_executable = node_executable
        self.entry_file = entry_file
        self.auto_restart = auto_restart
        self.process.setWorkingDirectory(str(project_dir))
        self._emit_snapshot()

    def is_running(self) -> bool:
        return self.process.state() == QProcess.ProcessState.Running

    def start(self) -> None:
        if self.is_running():
            return
        if not self.node_executable:
            self._set_error("Khong tim thay Node executable.")
            return
        node_runtime = inspect_node_runtime(self.node_executable)
        if node_runtime.error:
            self._set_error(node_runtime.error)
            return
        if not node_runtime.is_supported(self.minimum_supported_node_major):
            version_text = node_runtime.version_text or "khong ro"
            self._set_error(
                f"Node.js {version_text} khong duoc ho tro cho bot hien tai. "
                f"Vui long cau hinh Node.js {self.minimum_supported_node_major}+ trong tab Cai dat."
            )
            return
        if not (self.project_dir / self.entry_file).exists():
            self._set_error(f"Khong tim thay entry file: {self.entry_file}")
            return

        self._expected_stop = False
        self._restart_pending = False
        self.status = "Starting"
        self.status_message.emit("Dang khoi dong bot...")
        self._push_system_log("INFO", f"Start process: {self.node_executable} {self.entry_file}")
        self.process.start(self.node_executable, [self.entry_file])
        self._emit_snapshot()

    def stop(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.status = "Offline"
            self._emit_snapshot()
            return
        self._expected_stop = True
        self._restart_pending = False
        self.status = "Stopping"
        self.status_message.emit("Dang dung bot...")
        self._push_system_log("WARN", "Stop process requested")
        self.process.terminate()
        QTimer.singleShot(2500, self.kill_if_needed)
        self._emit_snapshot()

    def restart(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.status = "Restarting"
            self._emit_snapshot()
            QTimer.singleShot(200, self.start)
            return
        self._restart_pending = True
        self._expected_stop = True
        self.status = "Restarting"
        self._push_system_log("WARN", "Restart process requested")
        self.process.terminate()
        QTimer.singleShot(2500, self.kill_if_needed)
        self._emit_snapshot()

    def kill(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            return
        self._expected_stop = True
        self._restart_pending = False
        self.status = "Stopping"
        self._push_system_log("ERROR", "Force kill process requested")
        self.process.kill()
        self._emit_snapshot()

    def kill_if_needed(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self._push_system_log("ERROR", "Process khong tu dung, tien hanh kill an toan.")
            self.process.kill()

    def uptime_text(self) -> str:
        if not self.started_at:
            return "--"
        delta = datetime.now() - self.started_at
        total_seconds = int(delta.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def snapshot(self) -> ProcessSnapshot:
        return ProcessSnapshot(
            status=self.status,
            project_dir=str(self.project_dir),
            entry_file=self.entry_file,
            uptime_text=self.uptime_text(),
            last_exit_code=self.last_exit_code,
            last_crash_reason=self.last_crash_reason,
            recent_error_count=self.recent_error_count,
            is_running=self.is_running(),
        )

    def _on_started(self) -> None:
        self.status = "Running"
        self.started_at = datetime.now()
        self.last_crash_reason = ""
        self._stdout_buffer = ""
        self._stderr_buffer = ""
        self._uptime_timer.start()
        self.status_message.emit("Bot dang chay.")
        self._push_system_log("INFO", "Process started")
        self._emit_snapshot()

    def _read_stdout(self) -> None:
        self._stdout_buffer += bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        self._consume_buffer("stdout")

    def _read_stderr(self) -> None:
        self._stderr_buffer += bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
        self._consume_buffer("stderr")

    def _consume_buffer(self, stream: str) -> None:
        if stream == "stdout":
            lines = self._stdout_buffer.splitlines(keepends=True)
            buffer_attr = "_stdout_buffer"
        else:
            lines = self._stderr_buffer.splitlines(keepends=True)
            buffer_attr = "_stderr_buffer"

        pending = ""
        if lines and not lines[-1].endswith(("\n", "\r")):
            pending = lines.pop()

        chunk = "".join(lines)
        setattr(self, buffer_attr, pending)

        for entry in self.log_service.create_entries_from_chunk(chunk, stream.upper()):
            if entry.level == LogLevel.ERROR or stream == "stderr":
                self.recent_error_count += 1
                self.last_crash_reason = entry.message
                self.stderr_received.emit(entry)
            self.log_received.emit(entry)

        if chunk:
            self._emit_snapshot()

    def _on_finished(self, exit_code: int, _exit_status: QProcess.ExitStatus) -> None:
        self._uptime_timer.stop()
        self.last_exit_code = exit_code
        self.started_at = None
        self._flush_pending_buffers()

        if self._restart_pending:
            self._restart_pending = False
            self.status = "Restarting"
            self._push_system_log("WARN", f"Process restarted after exit code {exit_code}")
            self._emit_snapshot()
            QTimer.singleShot(600, self.start)
            return

        if self._expected_stop:
            self._expected_stop = False
            self.status = "Offline"
            self._push_system_log("INFO", f"Process stopped with exit code {exit_code}")
            self.status_message.emit("Bot da dung.")
            self._emit_snapshot()
            return

        self.status = "Error"
        if not self.last_crash_reason:
            self.last_crash_reason = f"Process thoat voi exit code {exit_code}"
        self._push_system_log("ERROR", self.last_crash_reason)
        self.status_message.emit("Bot bi dung bat thuong.")
        self._emit_snapshot()

        if self.auto_restart:
            self.status = "Restarting"
            self._push_system_log("WARN", "Bat auto restart sau su co.")
            self._emit_snapshot()
            QTimer.singleShot(1000, self.start)

    def _on_process_error(self, error: QProcess.ProcessError) -> None:
        self._set_error(f"QProcess error: {error.name}")

    def _set_error(self, message: str) -> None:
        self.status = "Error"
        self.last_crash_reason = message
        self.recent_error_count += 1
        self.status_message.emit(message)
        self._push_system_log("ERROR", message)
        self._emit_snapshot()

    def _push_system_log(self, level_name: str, message: str) -> None:
        level = LogLevel[level_name]
        entry = LogEntry(
            timestamp=datetime.now().strftime("%H:%M:%S"),
            stream="SYSTEM",
            level=level,
            message=message,
        )
        if level == LogLevel.ERROR:
            self.stderr_received.emit(entry)
        self.log_received.emit(entry)

    def _emit_snapshot(self) -> None:
        self.snapshot_changed.emit(self.snapshot())

    def _flush_pending_buffers(self) -> None:
        if self._stdout_buffer:
            buffered = self._stdout_buffer
            self._stdout_buffer = ""
            for entry in self.log_service.create_entries_from_chunk(buffered, "STDOUT"):
                self.log_received.emit(entry)
        if self._stderr_buffer:
            buffered = self._stderr_buffer
            self._stderr_buffer = ""
            for entry in self.log_service.create_entries_from_chunk(buffered, "STDERR"):
                self.recent_error_count += 1
                self.last_crash_reason = entry.message
                self.stderr_received.emit(entry)
                self.log_received.emit(entry)
