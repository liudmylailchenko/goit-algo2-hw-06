from __future__ import annotations

import ipaddress
import json
import os
import re
import time
from typing import Iterable, Iterator, Optional

from datasketch import HyperLogLog


LOG_FILE_NAME = "lms-stage-access.log"

_IP_AT_LINE_START = re.compile(
    r'^\s*(?P<ip>[0-9a-fA-F:.]+)\s'
)


def _extract_ip(line: str) -> Optional[str]:
    if not line:
        return None

    line = line.strip()
    if not line:
        return None

    candidate: Optional[str] = None

    if line.startswith("{"):
        try:
            data = json.loads(line)
            for key in ("remote_addr", "ip", "client_ip", "x-forwarded-for"):
                value = data.get(key)
                if isinstance(value, str) and value:
                    candidate = value.split(",")[0].strip()
                    break
        except (ValueError, AttributeError):
            candidate = None

    if candidate is None:
        match = _IP_AT_LINE_START.match(line)
        if match:
            candidate = match.group("ip")

    if not candidate:
        return None

    try:
        ipaddress.ip_address(candidate)
        return candidate
    except ValueError:
        return None


def load_ips(path: str) -> Iterator[str]:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            ip = _extract_ip(raw_line)
            if ip is not None:
                yield ip


def exact_unique_count(ips: Iterable[str]) -> int:
    return len(set(ips))


def hyperloglog_unique_count(ips: Iterable[str], p: int = 14) -> float:
    hll = HyperLogLog(p=p)
    for ip in ips:
        hll.update(ip.encode("utf-8"))
    return hll.count()


def _measure(func, *args, **kwargs):
    start = time.perf_counter()
    result = func(*args, **kwargs)
    elapsed = time.perf_counter() - start
    return result, elapsed


def compare_methods(path: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Log file not found: {path}. "
            f"Make sure '{LOG_FILE_NAME}' is in the project root folder."
        )

    ips = list(load_ips(path))

    exact, exact_time = _measure(exact_unique_count, ips)
    approx, approx_time = _measure(hyperloglog_unique_count, ips)

    header = f"{'':<22}{'Exact count':>22}{'HyperLogLog':>18}"
    row_unique = (
        f"{'Unique elements':<22}{exact:>22.1f}{approx:>18.1f}"
    )
    row_time = (
        f"{'Execution time (sec.)':<22}{exact_time:>22.4f}{approx_time:>18.4f}"
    )

    print("Comparison results:")
    print(header)
    print(row_unique)
    print(row_time)


if __name__ == "__main__":
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), LOG_FILE_NAME)
    compare_methods(log_path)
