"""Lightweight API observability counters and latency snapshots."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from statistics import quantiles
from threading import Lock


class ApiObservability:
    """In-memory observability collector for API runtime signals."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._request_total = 0
        self._status_counter: Counter[int] = Counter()
        self._path_counter: Counter[str] = Counter()
        self._method_counter: Counter[str] = Counter()
        self._latency_all = deque(maxlen=5000)
        self._latency_by_path: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=500))
        self._auth_401 = 0
        self._forbidden_403 = 0
        self._csrf_denied = 0
        self._server_5xx = 0

    def record_request(
        self,
        *,
        method: str,
        path: str,
        status_code: int,
        duration: float,
        csrf_failed: bool = False,
    ) -> None:
        with self._lock:
            self._request_total += 1
            self._status_counter[status_code] += 1
            self._path_counter[path] += 1
            self._method_counter[method.upper()] += 1
            self._latency_all.append(duration)
            self._latency_by_path[path].append(duration)

            if status_code == 401:
                self._auth_401 += 1
            if status_code == 403:
                self._forbidden_403 += 1
                if csrf_failed:
                    self._csrf_denied += 1
            if status_code >= 500:
                self._server_5xx += 1

    @staticmethod
    def _p95(values: list[float]) -> float:
        if not values:
            return 0.0
        if len(values) < 2:
            return round(values[0], 4)
        return round(quantiles(values, n=20)[18], 4)

    def snapshot(self) -> dict:
        with self._lock:
            all_latencies = list(self._latency_all)
            hot_paths = self._path_counter.most_common(10)
            path_latency = {
                path: self._p95(list(self._latency_by_path[path]))
                for path, _ in hot_paths
            }
            return {
                "requests_total": self._request_total,
                "status_counts": dict(self._status_counter),
                "method_counts": dict(self._method_counter),
                "top_paths": [{"path": path, "count": count} for path, count in hot_paths],
                "latency": {
                    "p95_seconds": self._p95(all_latencies),
                    "p95_by_top_path_seconds": path_latency,
                },
                "errors": {
                    "auth_401": self._auth_401,
                    "forbidden_403": self._forbidden_403,
                    "csrf_denied_403": self._csrf_denied,
                    "server_5xx": self._server_5xx,
                },
            }


api_observability = ApiObservability()

