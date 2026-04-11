from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True, frozen=True)
class ExecutionPolicy:
    confirmation_threshold: int = 5
    session_operation_limit: int = 200
    dry_run: bool = False


@dataclass(slots=True)
class BatchAssessment:
    operation_name: str
    item_count: int
    requires_confirmation: bool
    exceeds_limit: bool
    warnings: list[str] = field(default_factory=list)

    @property
    def is_allowed(self) -> bool:
        return not self.exceeds_limit


def assess_batch_operation(operation_name: str, item_count: int, policy: ExecutionPolicy) -> BatchAssessment:
    warnings: list[str] = []
    requires_confirmation = item_count >= max(policy.confirmation_threshold, 1)
    exceeds_limit = item_count > max(policy.session_operation_limit, 1)

    if item_count <= 0:
        warnings.append("Khong co muc du lieu de xu ly.")
    if requires_confirmation:
        warnings.append(f"Tac vu {operation_name} se xu ly {item_count} muc va can xac nhan ro rang.")
    if exceeds_limit:
        warnings.append(
            f"So luong {item_count} vuot gioi han phien {policy.session_operation_limit}. "
            "Hay giam batch hoac tang quota co kiem soat."
        )
    if policy.dry_run:
        warnings.append("Dry-run dang bat: he thong chi ghi audit log, khong thuc thi lenh.")

    return BatchAssessment(
        operation_name=operation_name,
        item_count=item_count,
        requires_confirmation=requires_confirmation,
        exceeds_limit=exceeds_limit,
        warnings=warnings,
    )
