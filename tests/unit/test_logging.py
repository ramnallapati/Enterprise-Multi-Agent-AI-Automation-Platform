
"""Tests for structured logging."""

import json
import logging

from src.core.logging import JSONFormatter


def test_json_formatter():
    record = logging.makeLogRecord(
        {
            "name": "test.logger",
            "levelno": logging.INFO,
            "levelname": "INFO",
            "msg": "Application started",
            "args": (),
            "module": "test_logging",
            "funcName": "test_json_formatter",
            "lineno": 10,
        }
    )

    formatter = JSONFormatter()
    output = formatter.format(record)

    result = json.loads(output)

    assert result["level"] == "INFO"
    assert result["logger"] == "test.logger"
    assert result["message"] == "Application started"
    assert "timestamp" in result


def test_json_formatter_with_exception():
    try:
        raise ValueError("Test exception")
    except ValueError:
        record = logging.makeLogRecord(
            {
                "name": "test.logger",
                "levelno": logging.ERROR,
                "levelname": "ERROR",
                "msg": "Operation failed",
                "args": (),
                "module": "test_logging",
                "funcName": "test_json_formatter_with_exception",
                "lineno": 30,
                "exc_info": __import__("sys").exc_info(),
            }
        )

    output = JSONFormatter().format(record)
    result = json.loads(output)

    assert "exception" in result
    assert "Test exception" in result["exception"]
