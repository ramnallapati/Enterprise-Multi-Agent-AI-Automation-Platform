
"""SQLite checkpoint management for LangGraph workflows."""

from contextlib import asynccontextmanager
from pathlib import Path
from collections.abc import AsyncIterator

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


class SQLiteCheckpointManager:
    """Manage persistent asynchronous LangGraph checkpoints.

    The manager owns the SQLite checkpoint database lifecycle.
    Use it as an asynchronous context manager when compiling
    and executing a LangGraph workflow.
    """

    def __init__(
        self,
        database_path: str | Path = "data/checkpoints/langgraph.sqlite",
    ) -> None:
        self.database_path = Path(database_path)

    def _prepare_database_directory(self) -> None:
        """Create the parent directory when it does not exist."""

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    @asynccontextmanager
    async def connection(
        self,
    ) -> AsyncIterator[AsyncSqliteSaver]:
        """Open and manage an asynchronous SQLite checkpointer.

        Yields:
            An initialized AsyncSqliteSaver instance.

        Example:
            async with manager.connection() as checkpointer:
                graph = builder.build(checkpointer=checkpointer)
                result = await graph.ainvoke(
                    initial_state,
                    config=config,
                )
        """

        self._prepare_database_directory()

        async with AsyncSqliteSaver.from_conn_string(
            str(self.database_path)
        ) as checkpointer:
            await checkpointer.setup()
            yield checkpointer

    def get_database_path(self) -> str:
        """Return the configured checkpoint database path."""

        return str(self.database_path)
