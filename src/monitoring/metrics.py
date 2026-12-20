"""Prometheus application metrics."""

from prometheus_client import Counter, Gauge, Histogram

API_REQUEST_COUNT = Counter(
    "enterprise_ai_api_requests_total",
    "Total number of API requests.",
    ["method", "endpoint", "status_code"],
)

API_REQUEST_LATENCY = Histogram(
    "enterprise_ai_api_request_duration_seconds",
    "API request processing duration in seconds.",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)

API_REQUESTS_IN_PROGRESS = Gauge(
    "enterprise_ai_api_requests_in_progress",
    "Number of API requests currently being processed.",
    ["method"],
)

API_PROCESS_START_TIME = Gauge(
    "enterprise_ai_process_start_time_seconds",
    "Unix timestamp when the API process started.",
)

API_PROCESS_START_TIME.set_to_current_time()