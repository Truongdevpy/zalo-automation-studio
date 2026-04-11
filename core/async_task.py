from __future__ import annotations

import traceback
from typing import Any, Callable

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal, pyqtSlot


class TaskSignals(QObject):
    succeeded = pyqtSignal(str, object)
    failed = pyqtSignal(str, str, str)
    progress = pyqtSignal(str, object)


class FunctionTask(QRunnable):
    def __init__(
        self,
        task_id: str,
        fn: Callable[[], Any] | Callable[[Callable[[object], None]], Any],
        *,
        supports_progress: bool = False,
    ) -> None:
        super().__init__()
        self.task_id = task_id
        self.fn = fn
        self.supports_progress = supports_progress
        self.signals = TaskSignals()
        self.setAutoDelete(True)

    @pyqtSlot()
    def run(self) -> None:
        try:
            if self.supports_progress:
                result = self.fn(lambda payload: self.signals.progress.emit(self.task_id, payload))
            else:
                result = self.fn()
        except Exception as error:  # defensive worker boundary
            self.signals.failed.emit(self.task_id, str(error), traceback.format_exc())
            return
        self.signals.succeeded.emit(self.task_id, result)
