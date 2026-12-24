"""Load test at five levels: what happens as more people arrive at the same time?

    python -m suites.load.levels --url http://127.0.0.1:8080

Every user searches, opens the cart, changes it and pays, as fast as the shop allows. The result
is one line per level and the breaking point: the first level that is too slow or gives errors.
"""

import argparse
import json
import random
import sys
import threading
import time
from pathlib import Path

from ..support.data import Data
from ..support.shop import Shop

LEVELS = (1, 5, 10, 20, 40)
PRODUCTS = 50  # with one product the test would mostly measure how that one is found again


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * share))]


def run_level(url, skus, users, seconds):
    """Keep this many users busy for this long and measure every answer."""
    times, errors, lock = [], [], threading.Lock()
    people = [Data(Shop(url)).customer(f"Load user {number}") for number in range(users)]
    until = time.perf_counter() + seconds

    def use_the_shop(person):
        actions = [
            lambda: person.shop.call("GET", f"/api/products?search=Load cup {random.randrange(PRODUCTS)}", person),
            lambda: person.put_in_cart(random.choice(skus)),
            person.cart,
            person.checkout,
        ]
        while time.perf_counter() < until:
            for action in actions:
                started = time.perf_counter()
                try:
                    problem = action().status >= 400
                except OSError:
                    problem = True
                with lock:
                    times.append((time.perf_counter() - started) * 1000)
                    errors.append(problem)

    threads = [threading.Thread(target=use_the_shop, args=(person,)) for person in people]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return {
        "users": users,
        "requests": len(times),
        "per_second": round(len(times) / seconds),
        "p50": round(percentile(times, 0.50), 1),
        "p95": round(percentile(times, 0.95), 1),
        "p99": round(percentile(times, 0.99), 1),
        "errors": round(100 * sum(errors) / len(errors), 2),
    }


def breaking_point(levels, limit_ms, errors_allowed=1.0):
    """The first level that is slower than the limit or gives too many errors, or None."""
    return next((one for one in levels if one["p95"] > limit_ms or one["errors"] > errors_allowed), None)


def main():
    options = argparse.ArgumentParser(description="Load test at five levels.")
    options.add_argument("--url", default="http://127.0.0.1:8080")
    options.add_argument("--seconds", type=float, default=5, help="length of each level")
    options.add_argument("--limit", type=float, default=500, help="slowest p95 allowed, in milliseconds")
    options.add_argument("--save", type=Path, help="also save the numbers as JSON")
    chosen = options.parse_args()

    data = Data(Shop(chosen.url))
    skus = [data.product(name_en=f"Load cup {number}", stock=10_000_000) for number in range(PRODUCTS)]
    done = []
    print("users  requests  per second    p50 ms    p95 ms    p99 ms  errors")
    for users in LEVELS:
        one = run_level(chosen.url, skus, users, chosen.seconds)
        done.append(one)
        print(
            f"{one['users']:5}  {one['requests']:8}  {one['per_second']:10}"
            f"  {one['p50']:8}  {one['p95']:8}  {one['p99']:8}  {one['errors']:5}%"
        )
    broken = breaking_point(done, chosen.limit)
    print(f"Breaking point: {broken['users']} users" if broken else f"No breaking point up to {LEVELS[-1]} users")
    if chosen.save:
        chosen.save.parent.mkdir(parents=True, exist_ok=True)
        chosen.save.write_text(json.dumps({"levels": done, "limit_ms": chosen.limit}, indent=2), encoding="utf-8")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
