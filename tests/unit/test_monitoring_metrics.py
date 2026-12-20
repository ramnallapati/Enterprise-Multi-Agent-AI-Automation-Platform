"""Tests for Prometheus monitoring metrics."""

from src.monitoring.metrics import (
    API_PROCESS_START_TIME,
    API_REQUEST_COUNT,
    API_REQUEST_LATENCY,
    API_REQUESTS_IN_PROGRESS,
)


def test_request_counter_is_registered():
    assert API_REQUEST_COUNT is not None


def test_request_latency_histogram_is_registered():
    assert API_REQUEST_LATENCY is not None


def test_requests_in_progress_gauge_is_registered():
    assert API_REQUESTS_IN_PROGRESS is not None


def test_process_start_time_is_registered():
    assert API_PROCESS_START_TIME is not None