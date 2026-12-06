import json
import platform
import time
from datetime import date
from decimal import Decimal
from .engine import Bond, price


def main():
    bond = Bond(date(2020, 1, 31), date(2030, 1, 31), Decimal("0.06"), 2)
    settlement = date(2026, 3, 15)
    for _ in range(100):
        price(bond, settlement, Decimal("0.05"))
    times = []
    for i in range(1000):
        begin = time.perf_counter_ns()
        price(bond, settlement, Decimal("0.04") + Decimal(i % 30) / Decimal(10000))
        times.append((time.perf_counter_ns() - begin) / 1e6)
    times.sort()
    print(json.dumps({"runtime": platform.python_version(), "platform": platform.platform(),
                      "sample_size": len(times), "warmup": 100, "remaining_cashflows": len([d for d in bond.schedule()[1:] if d > settlement]),
                      "p50_ms": times[499], "p95_ms": times[949], "p99_ms": times[989],
                      "throughput_per_second": 1000 / (sum(times) / 1000)}, indent=2))


if __name__ == "__main__":
    main()
