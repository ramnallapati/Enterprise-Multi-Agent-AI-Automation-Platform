
"""SQLite persistence layer for agent memories."""

import json
import sqlite3

from pathlib import Path
from threading import RLock
from uuid import UUID

from src.memory.models import (
    MemoryRecord,
    MemorySearchRequest,
    MemorySearchResult,
)


class MemoryRepository:
    """Store and retrieve persistent user memories."""

    def __init__(
        self,
        database_path: str | Path = "data/memory/memories.sqlite3",
    ) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._lock = RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            str(self.database_path),
            timeout=30,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._lock:
            with self._connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS memories (
                        memory_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        user_id TEXT NOT NULL,
                        memory_type TEXT NOT NULL,
                        content TEXT NOT NULL,
                        source TEXT NOT NULL,
                        metadata TEXT NOT NULL,
                        importance REAL NOT NULL,
                        created_at TEXT NOT NULL,
                        expires_at TEXT
                    )
                    """
                )

                connection.execute(
                    """
                    CREATE INDEX IF NOT EXISTS
                    idx_memories_tenant_user
                    ON memories(tenant_id, user_id)
                    """
                )

                connection.execute(
                    """
                    CREATE INDEX IF NOT EXISTS
                    idx_memories_type
                    ON memories(memory_type)
                    """
                )

    def save(self, memory: MemoryRecord) -> MemoryRecord:
        """Insert or update a memory record."""

        with self._lock:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO memories (
                        memory_id,
                        tenant_id,
                        user_id,
                        memory_type,
                        content,
                        source,
                        metadata,
                        importance,
                        created_at,
                        expires_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(memory_id) DO UPDATE SET
                        content = excluded.content,
                        source = excluded.source,
                        metadata = excluded.metadata,
                        importance = excluded.importance,
                        expires_at = excluded.expires_at
                    """,
                    (
                        str(memory.memory_id),
                        str(memory.tenant_id),
                        str(memory.user_id),
                        memory.memory_type.value,
                        memory.content,
                        memory.source,
                        json.dumps(memory.metadata),
                        memory.importance,
                        memory.created_at.isoformat(),
                        (
                            memory.expires_at.isoformat()
                            if memory.expires_at
                            else None
                        ),
                    ),
                )

        return memory

    def get(
        self,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
    ) -> MemoryRecord | None:
        """Retrieve one memory owned by the specified user."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM memories
                WHERE memory_id = ?
                  AND tenant_id = ?
                  AND user_id = ?
                """,
                (
                    str(memory_id),
                    str(tenant_id),
                    str(user_id),
                ),
            ).fetchone()

        return self._row_to_memory(row) if row else None

    def search(
        self,
        request: MemorySearchRequest,
    ) -> list[MemorySearchResult]:
        """Search active memories using tenant-scoped text matching."""

        query_terms = [
            term.lower()
            for term in request.query.split()
            if len(term) > 1
        ]

        if not query_terms:
            return []

        conditions = [
            "tenant_id = ?",
            "user_id = ?",
            "(expires_at IS NULL OR expires_at > ?)",
        ]

        from datetime import datetime, timezone

        parameters: list[object] = [
            str(request.tenant_id),
            str(request.user_id),
            datetime.now(timezone.utc).isoformat(),
        ]

        if request.memory_types:
            placeholders = ",".join(
                "?" for _ in request.memory_types
            )
            conditions.append(
                f"memory_type IN ({placeholders})"
            )
            parameters.extend(
                item.value for item in request.memory_types
            )

        term_conditions = []
        for term in query_terms:
            term_conditions.append(
                "(LOWER(content) LIKE ?)"
            )
            parameters.append(f"%{term}%")

        conditions.append(
            "(" + " OR ".join(term_conditions) + ")"
        )

        sql = (
            "SELECT * FROM memories WHERE "
            + " AND ".join(conditions)
            + " ORDER BY importance DESC, created_at DESC "
            + "LIMIT ?"
        )

        parameters.append(request.limit)

        with self._connect() as connection:
            rows = connection.execute(
                sql,
                parameters,
            ).fetchall()

        results = []

        for row in rows:
            memory = self._row_to_memory(row)

            if memory is None:
                continue

            content = memory.content.lower()

            matches = sum(
                1 for term in query_terms if term in content
            )

            score = min(
                1.0,
                matches / max(1, len(query_terms)),
            )

            results.append(
                MemorySearchResult(
                    memory=memory,
                    relevance_score=score,
                )
            )

        return results

    def delete(
        self,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Delete a memory only when the owner matches."""

        with self._lock:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    DELETE FROM memories
                    WHERE memory_id = ?
                      AND tenant_id = ?
                      AND user_id = ?
                    """,
                    (
                        str(memory_id),
                        str(tenant_id),
                        str(user_id),
                    ),
                )

                return cursor.rowcount > 0

    def list_user_memories(
        self,
        tenant_id: UUID,
        user_id: UUID,
        limit: int = 100,
    ) -> list[MemoryRecord]:
        """List active memories for one user."""

        from datetime import datetime, timezone

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM memories
                WHERE tenant_id = ?
                  AND user_id = ?
                  AND (expires_at IS NULL OR expires_at > ?)
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (
                    str(tenant_id),
                    str(user_id),
                    datetime.now(timezone.utc).isoformat(),
                    limit,
                ),
            ).fetchall()

        return [
            memory
            for row in rows
            if (memory := self._row_to_memory(row)) is not None
        ]

    @staticmethod
    def _row_to_memory(
        row: sqlite3.Row | None,
    ) -> MemoryRecord | None:
        if row is None:
            return None

        return MemoryRecord(
            memory_id=row["memory_id"],
            tenant_id=row["tenant_id"],
            user_id=row["user_id"],
            memory_type=row["memory_type"],
            content=row["content"],
            source=row["source"],
            metadata=json.loads(row["metadata"]),
            importance=row["importance"],
            created_at=row["created_at"],
            expires_at=row["expires_at"],
        )
