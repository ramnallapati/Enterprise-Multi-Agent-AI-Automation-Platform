
from collections import deque

from src.tools.schemas import ToolAuditRecord


class ToolAuditLogger:
    """Stores a bounded history of tool execution events."""

    def __init__(self, max_records: int = 10000):
        if max_records <= 0:
            raise ValueError("max_records must be positive.")

        self._records = deque(maxlen=max_records)

    def record(self, event: ToolAuditRecord) -> None:
        self._records.append(event)

    def list_records(
        self,
        agent_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[ToolAuditRecord]:
        records = list(self._records)

        if agent_id is not None:
            records = [
                record for record in records
                if record.agent_id == agent_id
            ]

        if tenant_id is not None:
            records = [
                record for record in records
                if record.tenant_id == tenant_id
            ]

        return records

    def count(self) -> int:
        return len(self._records)
