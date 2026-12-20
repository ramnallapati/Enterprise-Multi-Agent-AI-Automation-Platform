"""Read-only database connector."""

import re
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.integrations.exceptions import (
    IntegrationConnectionError,
    UnsafeQueryError,
)


class DatabaseConnector:
    """Execute restricted read-only SQL queries."""

    BLOCKED_KEYWORDS = re.compile(
        r"\b("
        r"INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|"
        r"GRANT|REVOKE|MERGE|CALL|EXEC|EXECUTE|"
        r"ATTACH|DETACH|VACUUM|PRAGMA"
        r")\b",
        re.IGNORECASE,
    )

    def __init__(
        self,
        database_url: str | None = None,
        engine: Engine | None = None,
        max_rows: int = 500,
    ) -> None:
        if engine is None and not database_url:
            raise ValueError(
                "A database URL or SQLAlchemy engine is required."
            )

        if not 1 <= max_rows <= 5000:
            raise ValueError("max_rows must be between 1 and 5000.")

        self.engine = engine or create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
        )
        self.max_rows = max_rows

    @classmethod
    def validate_query(cls, query: str) -> str:
        if not query or not query.strip():
            raise UnsafeQueryError("SQL query cannot be empty.")

        cleaned = query.strip()

        if len(cleaned) > 10000:
            raise UnsafeQueryError("SQL query is too long.")

        # Permit one optional trailing semicolon, not multiple statements.
        if cleaned.endswith(";"):
            cleaned = cleaned[:-1].rstrip()

        if ";" in cleaned:
            raise UnsafeQueryError(
                "Multiple SQL statements are not allowed."
            )

        if not re.match(
            r"^(SELECT|WITH)\b",
            cleaned,
            re.IGNORECASE,
        ):
            raise UnsafeQueryError(
                "Only SELECT and WITH queries are allowed."
            )

        if cls.BLOCKED_KEYWORDS.search(cleaned):
            raise UnsafeQueryError(
                "Query contains a prohibited SQL operation."
            )

        return cleaned

    def execute_query(
        self,
        query: str,
        parameters: dict[str, Any] | None = None,
    ) -> dict:
        safe_query = self.validate_query(query)

        try:
            with self.engine.connect() as connection:
                result = connection.execute(
                    text(safe_query),
                    parameters or {},
                )

                rows = [
                    dict(row)
                    for row in result.mappings().fetchmany(
                        self.max_rows + 1
                    )
                ]

            truncated = len(rows) > self.max_rows
            rows = rows[:self.max_rows]

            return {
                "rows": rows,
                "row_count": len(rows),
                "truncated": truncated,
            }

        except UnsafeQueryError:
            raise

        except Exception as exc:
            raise IntegrationConnectionError(
                "Database query execution failed."
            ) from exc

    def health_check(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    def dispose(self) -> None:
        self.engine.dispose()