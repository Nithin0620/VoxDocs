"""Dependency-free Prometheus metrics for request and upstream timing."""
import re
import threading
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Dict, Mapping, Tuple

CONTENT_TYPE_LATEST = "text/plain; version=0.0.4; charset=utf-8"

_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
_lock = threading.Lock()
_counters: Dict[Tuple[str, Tuple[Tuple[str, str], ...]], int] = defaultdict(int)
_histograms: Dict[Tuple[str, Tuple[Tuple[str, str], ...]], list] = defaultdict(list)


def _labels_key(labels: Mapping[str, object] | None) -> Tuple[Tuple[str, str], ...]:
    return tuple(sorted((str(key), str(value)) for key, value in (labels or {}).items()))


def increment(name: str, labels: Mapping[str, object] | None = None, amount: int = 1) -> None:
    with _lock:
        _counters[(name, _labels_key(labels))] += amount


def observe(name: str, labels: Mapping[str, object] | None, value: float) -> None:
    with _lock:
        _histograms[(name, _labels_key(labels))].append(float(value))


def reset_metrics() -> None:
    with _lock:
        _counters.clear()
        _histograms.clear()


@asynccontextmanager
async def observe_upstream(service: str, operation: str):
    labels = {"service": service, "operation": operation}
    start = time.perf_counter()
    try:
        yield
    except Exception:
        increment("voxdocs_upstream_failures_total", labels)
        raise
    finally:
        observe(
            "voxdocs_upstream_duration_seconds",
            labels,
            time.perf_counter() - start,
        )


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _format_labels(
    labels: Tuple[Tuple[str, str], ...], extra: Mapping[str, str] | None = None
) -> str:
    pairs = dict(labels)
    pairs.update(extra or {})
    if not pairs:
        return ""
    body = ",".join(
        f'{re.sub(r"[^a-zA-Z_]", "_", key)}="{_escape(value)}"'
        for key, value in sorted(pairs.items())
    )
    return f"{{{body}}}"


def render_prometheus() -> str:
    """Render all collected metrics in Prometheus text exposition format."""
    with _lock:
        counters = dict(_counters)
        histograms = {key: list(values) for key, values in _histograms.items()}

    lines = []
    counter_names = {name for name, _ in counters}
    for name in sorted(counter_names):
        lines.append(f"# HELP {name} Count of {name.replace('_', ' ')}.")
        lines.append(f"# TYPE {name} counter")
        for (metric, labels), value in sorted(counters.items()):
            if metric == name:
                lines.append(f"{name}{_format_labels(labels)} {value}")

    histogram_names = {name for name, _ in histograms}
    for name in sorted(histogram_names):
        lines.append(f"# HELP {name} Duration of {name.replace('_', ' ')} in seconds.")
        lines.append(f"# TYPE {name} histogram")
        for (metric, labels), values in sorted(histograms.items()):
            if metric != name:
                continue
            for bucket in _BUCKETS:
                count = sum(1 for value in values if value <= bucket)
                lines.append(f'{name}_bucket{_format_labels(labels, {"le": str(bucket)})} {count}')
            lines.append(f'{name}_bucket{_format_labels(labels, {"le": "+Inf"})} {len(values)}')
            lines.append(f"{name}_sum{_format_labels(labels)} {sum(values)}")
            lines.append(f"{name}_count{_format_labels(labels)} {len(values)}")

    return "\n".join(lines) + "\n"
