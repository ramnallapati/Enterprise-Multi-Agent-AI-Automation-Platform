import asyncio
from uuid import UUID, uuid4

from src.collaboration.exceptions import BlackboardError
from src.collaboration.models import BlackboardEntry


class SharedBlackboard:
    """Workflow-scoped shared storage for collaborating agents."""

    def __init__(self, max_entries: int = 10000) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be greater than zero.")

        self._entries: dict[tuple[UUID, str], BlackboardEntry] = {}
        self._max_entries = max_entries
        self._lock = asyncio.Lock()

    async def write(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        key: str,
        value: dict[str, object],
        created_by: str,
    ) -> BlackboardEntry:
        if not key.strip():
            raise BlackboardError("Blackboard key cannot be empty.")

        if not created_by.strip():
            raise BlackboardError("created_by cannot be empty.")

        storage_key = (workflow_id, key)

        async with self._lock:
            if (
                storage_key not in self._entries
                and len(self._entries) >= self._max_entries
            ):
                raise BlackboardError("Blackboard capacity reached.")

            existing = self._entries.get(storage_key)

            if existing and existing.tenant_id != tenant_id:
                raise BlackboardError(
                    "Tenant mismatch for this workflow entry."
                )

            entry = BlackboardEntry(
              entry_id=existing.entry_id if existing else uuid4(),
              workflow_id=workflow_id,
              tenant_id=tenant_id,
              key=key,
              value=value,
              created_by=created_by,
            )
            self._entries[storage_key] = entry
            return entry

    async def read(
        self,
        workflow_id: UUID,
        key: str,
        tenant_id: UUID,
    ) -> BlackboardEntry | None:
        async with self._lock:
            entry = self._entries.get((workflow_id, key))

            if entry is None:
                return None

            if entry.tenant_id != tenant_id:
                raise BlackboardError(
                    "Tenant is not authorized to read this entry."
                )

            return entry.model_copy(deep=True)

    async def read_all(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
    ) -> list[BlackboardEntry]:
        async with self._lock:
            entries = [
                entry.model_copy(deep=True)
                for entry in self._entries.values()
                if entry.workflow_id == workflow_id
                and entry.tenant_id == tenant_id
            ]

        return entries

    async def delete(
        self,
        workflow_id: UUID,
        key: str,
        tenant_id: UUID,
    ) -> bool:
        async with self._lock:
            storage_key = (workflow_id, key)
            entry = self._entries.get(storage_key)

            if entry is None:
                return False

            if entry.tenant_id != tenant_id:
                raise BlackboardError(
                    "Tenant is not authorized to delete this entry."
                )

            del self._entries[storage_key]
            return True

    async def clear_workflow(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
    ) -> int:
        async with self._lock:
            keys = [
                key
                for key, entry in self._entries.items()
                if entry.workflow_id == workflow_id
                and entry.tenant_id == tenant_id
            ]

            for key in keys:
                del self._entries[key]

            return len(keys)