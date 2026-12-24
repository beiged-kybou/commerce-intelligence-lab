"""Counters and timers that Prometheus collects from the API and the worker."""

from prometheus_client import Counter, Histogram

HTTP_REQUESTS = Counter(
    "intel_lab_http_requests_total", "HTTP requests served", ["method", "route", "status"]
)
HTTP_DURATION = Histogram(
    "intel_lab_http_request_seconds", "Time taken to serve a request", ["method", "route"]
)
RUNS_FINISHED = Counter("intel_lab_runs_finished_total", "Finished runs", ["kind", "status"])
RUN_DURATION = Histogram(
    "intel_lab_run_seconds", "Time taken by a run", ["kind"], buckets=(1, 5, 15, 30, 60, 120, 300)
)
