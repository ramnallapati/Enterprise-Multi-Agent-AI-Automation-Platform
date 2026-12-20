"""Tests for the read-only database connector."""

import pytest
from sqlalchemy import create_engine, text

from src.integrations.database_connector import DatabaseConnector
from src.integrations.exceptions import UnsafeQueryError


@pytest.fixture
def connector():
    engine = create_engine("sqlite:///:memory:")

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE employees (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    department TEXT
                )
                """
            )
        )

        connection.execute(
            text(
                """
                INSERT INTO employees (name, department)
                VALUES
                    ('Alice', 'Engineering'),
                    ('Bob', 'Finance')
                """
            )
        )

    instance = DatabaseConnector(engine=engine)
    yield instance
    instance.dispose()


def test_select_query(connector):
    result = connector.execute_query(
        "SELECT * FROM employees"
    )

    assert result["row_count"] == 2
    assert result["rows"][0]["name"] == "Alice"


def test_parameterized_query(connector):
    result = connector.execute_query(
        "SELECT * FROM employees WHERE department = :department",
        {"department": "Engineering"},
    )

    assert result["row_count"] == 1
    assert result["rows"][0]["name"] == "Alice"


def test_empty_query_is_rejected():
    with pytest.raises(UnsafeQueryError):
        DatabaseConnector.validate_query("")


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM employees",
        "UPDATE employees SET name = 'test'",
        "DROP TABLE employees",
        "INSERT INTO employees(name) VALUES ('test')",
        "SELECT * FROM employees; DELETE FROM employees",
    ],
)
def test_unsafe_queries_are_rejected(query):
    with pytest.raises(UnsafeQueryError):
        DatabaseConnector.validate_query(query)


def test_select_with_trailing_semicolon():
    query = DatabaseConnector.validate_query(
        "SELECT * FROM employees;"
    )

    assert query == "SELECT * FROM employees"


def test_health_check(connector):
    assert connector.health_check() is True


def test_query_result_limit():
    engine = create_engine("sqlite:///:memory:")

    connector = DatabaseConnector(
        engine=engine,
        max_rows=2,
    )

    with engine.begin() as connection:
        connection.execute(
            text("CREATE TABLE numbers (value INTEGER)")
        )
        connection.execute(
            text(
                "INSERT INTO numbers (value) VALUES "
                "(1), (2), (3)"
            )
        )

    result = connector.execute_query(
        "SELECT * FROM numbers ORDER BY value"
    )

    assert result["row_count"] == 2
    assert result["truncated"] is True

    connector.dispose()