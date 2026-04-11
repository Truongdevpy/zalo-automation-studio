from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from core.zca_bridge_service import ZcaExecutionResult


@dataclass(slots=True)
class BulkJob:
    label: str
    method: str
    args: list[object]
    retry_count: int = 1


@dataclass(slots=True)
class BulkJobProgress:
    current: int
    total: int
    label: str
    method: str
    phase: str
    percent: int
    detail: str = ""


class BulkJobService:
    def run_jobs(
        self,
        jobs: list[BulkJob],
        executor: Callable[[str, list[object]], ZcaExecutionResult],
        delay_seconds: float,
        progress_callback: Callable[[BulkJobProgress], None] | None = None,
        should_cancel: Callable[[], bool] | None = None,
    ) -> list[dict[str, object]]:
        results: list[dict[str, object]] = []
        total = max(len(jobs), 1)
        for index, job in enumerate(jobs, start=1):
            if should_cancel and should_cancel():
                self._emit_progress(progress_callback, index - 1, total, job, "cancelled", "Da nhan lenh huy.")
                break

            last_error = ""
            execution: ZcaExecutionResult | None = None
            attempts_used = 0
            self._emit_progress(progress_callback, index - 1, total, job, "running", "Dang thuc thi job...")
            started_at = time.monotonic()

            for attempt in range(1, job.retry_count + 2):
                attempts_used = attempt
                try:
                    execution = executor(job.method, job.args)
                    last_error = ""
                    break
                except Exception as error:  # defensive worker boundary
                    last_error = str(error)
                    execution = None
                    if attempt <= job.retry_count:
                        self._emit_progress(
                            progress_callback,
                            index - 1,
                            total,
                            job,
                            "retry",
                            f"Retry {attempt}/{job.retry_count}: {last_error}",
                        )
            results.append(
                {
                    "label": job.label,
                    "method": job.method,
                    "ok": execution is not None and execution.ok and not last_error,
                    "error": last_error,
                    "result": execution.result if execution else None,
                    "attempts_used": attempts_used,
                    "duration_ms": int((time.monotonic() - started_at) * 1000),
                }
            )
            self._emit_progress(
                progress_callback,
                index,
                total,
                job,
                "completed",
                "Hoan tat." if not last_error else f"Loi: {last_error}",
            )
            if index < len(jobs) and delay_seconds > 0:
                self._wait_with_cancellation(delay_seconds, should_cancel)
        return results

    def _wait_with_cancellation(self, delay_seconds: float, should_cancel: Callable[[], bool] | None) -> None:
        deadline = time.monotonic() + max(delay_seconds, 0)
        while time.monotonic() < deadline:
            if should_cancel and should_cancel():
                return
            remaining = deadline - time.monotonic()
            time.sleep(min(0.1, max(remaining, 0)))

    def _emit_progress(
        self,
        callback: Callable[[BulkJobProgress], None] | None,
        current: int,
        total: int,
        job: BulkJob,
        phase: str,
        detail: str,
    ) -> None:
        if callback is None:
            return
        percent = int((max(current, 0) / max(total, 1)) * 100)
        callback(
            BulkJobProgress(
                current=current,
                total=total,
                label=job.label,
                method=job.method,
                phase=phase,
                percent=min(percent, 100),
                detail=detail,
            )
        )
