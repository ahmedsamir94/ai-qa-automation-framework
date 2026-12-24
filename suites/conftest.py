import os
from datetime import timedelta

import pytest

from demo_shop.app import start
from suites.support.data import Data
from suites.support.ledger import Ledger
from suites.support.shop import Shop


@pytest.fixture(scope="session")
def server(tmp_path_factory):
    """A demo shop of its own for this run. DEMO_FAULT plants a fault in it."""
    running = start(tmp_path_factory.mktemp("shop"), fault=os.environ.get("DEMO_FAULT"))
    yield running
    running.shutdown()


@pytest.fixture
def shop(server, check):
    return Shop(server.url, check.keep)


@pytest.fixture
def data(shop):
    """Makes the products, coupons and people each test needs, new every time."""
    return Data(shop)


@pytest.fixture
def ledger(server):
    return Ledger(server.company.folder)


@pytest.fixture
def move_to(server):
    """Moves the shop to another day during a test: 1 is tomorrow."""
    real = server.company.today
    yield lambda days: setattr(server.company, "today", lambda: real() + timedelta(days=days))
    server.company.today = real


@pytest.fixture
def outage(shop):
    """Switches services off during a test, and always back on after it."""
    stopped = []

    def switch_off(service):
        stopped.append(service)
        shop.outage(service, down=True)

    yield switch_off
    for service in stopped:
        shop.outage(service, down=False)
