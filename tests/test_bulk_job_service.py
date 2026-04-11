from __future__ import annotations

import unittest

from core.bulk_job_service import BulkJob, BulkJobService
from core.zca_bridge_service import ZcaExecutionResult


class BulkJobServiceTests(unittest.TestCase):
    def test_run_jobs_reports_progress_and_results(self) -> None:
        service = BulkJobService()
        events: list[tuple[str, int]] = []

        def executor(method: str, args: list[object]) -> ZcaExecutionResult:
            return ZcaExecutionResult(ok=True, method=method, args=args, result={"echo": method})

        results = service.run_jobs(
            [
                BulkJob(label="A", method="fetchAccountInfo", args=[]),
                BulkJob(label="B", method="getAllGroups", args=[]),
            ],
            executor,
            0.0,
            progress_callback=lambda progress: events.append((progress.phase, progress.percent)),
        )

        self.assertEqual(len(results), 2)
        self.assertTrue(all(item["ok"] for item in results))
        self.assertTrue(any(phase == "running" for phase, _percent in events))
        self.assertTrue(any(phase == "completed" for phase, _percent in events))

    def test_run_jobs_honors_cancellation(self) -> None:
        service = BulkJobService()
        calls: list[str] = []

        def executor(method: str, args: list[object]) -> ZcaExecutionResult:
            calls.append(method)
            return ZcaExecutionResult(ok=True, method=method, args=args, result={"echo": method})

        should_cancel_state = {"cancel": False}

        def should_cancel() -> bool:
            return should_cancel_state["cancel"]

        def on_progress(progress: object) -> None:
            if getattr(progress, "phase", "") == "completed":
                should_cancel_state["cancel"] = True

        results = service.run_jobs(
            [
                BulkJob(label="A", method="fetchAccountInfo", args=[]),
                BulkJob(label="B", method="getAllGroups", args=[]),
            ],
            executor,
            0.0,
            progress_callback=on_progress,
            should_cancel=should_cancel,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(calls, ["fetchAccountInfo"])


if __name__ == "__main__":
    unittest.main()
