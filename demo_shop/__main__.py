"""Run the demo shop: python -m demo_shop"""

import argparse
import contextlib
import os
import threading

from .app import start
from .faults import FAULTS

PRODUCTS = [
    ("Arabic coffee, 250 g", "قهوة عربية، 250 جرام", "38.00", 40),
    ("Coffee pot", "دلة قهوة", "145.50", 12),
    ("Box of dates, 1 kg", "علبة تمر، 1 كيلو", "62.75", 25),
    ("Ceramic cups, set of 6", "فناجين سيراميك، طقم 6", "54.00", 8),
    ("Cardamom, 100 g", "هيل، 100 جرام", "29.95", 30),
    ("Copper tray", "صينية نحاس", "210.00", 0),
]


def main():
    options = argparse.ArgumentParser(description="Run the demo shop.")
    options.add_argument("--port", type=int, default=8080)
    options.add_argument("--data", default="build/shop", help="folder for the databases, emptied at every start")
    options.add_argument("--fault", default=os.environ.get("DEMO_FAULT") or None, choices=sorted(FAULTS))
    chosen = options.parse_args()

    server = start(chosen.data, chosen.port, chosen.fault)
    for name_en, name_ar, price, stock in PRODUCTS:
        server.company.approve_product(server.company.add_product(name_en, name_ar, price, stock)["sku"])
    server.company.add_coupon("WELCOME10", 10, "2099-12-31")
    server.company.add_coupon("SUMMER25", 25, "2025-08-31")
    print(f"Shop       {server.url}/\nSeller     {server.url}/seller\nWarehouse  {server.url}/warehouse")
    if chosen.fault:
        print(f"Planted fault: {FAULTS[chosen.fault][1]}")
    print("Press Ctrl+C to stop.", flush=True)
    with contextlib.suppress(KeyboardInterrupt):
        threading.Event().wait()


if __name__ == "__main__":
    main()
