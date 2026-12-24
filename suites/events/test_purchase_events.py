"""Analytics events decide what the business believes, so they are tested like any other output."""

import json

from qa_kit.testing import rule
from suites.support.shop import ADDRESS

ONE_EVENT = "Each completed purchase sends one purchase event with the order number, the total and the currency."


@rule("EVT-01", ONE_EVENT)
def test_purchase_event_matches_the_order(data, ledger, check):
    sku, code, sara = data.product(price="33.35"), data.coupon(10), data.customer()
    sara.put_in_cart(sku)
    sara.use_coupon(code)
    order = sara.checkout()["id"]
    check.used(order=order, customer=sara.id)
    events = ledger.events(sara, "purchase")
    check("number of purchase events", len(events), 1)
    sent = {key: events[0].get(key) for key in ("order", "total", "currency")}
    check("content of the event", sent, {"order": order, "total": "30.01", "currency": "SAR"})


@rule("EVT-01", ONE_EVENT)
def test_repeated_and_failed_checkouts_send_no_extra_event(data, ledger, check):
    sku, sara = data.product(), data.customer()
    sara.put_in_cart(sku)
    sara.checkout(card="demo-card-declined")
    check("events after a declined card", len(ledger.events(sara, "purchase")), 0)
    sara.checkout(request_key="repeat")
    sara.checkout(request_key="repeat")
    check.used(customer=sara.id, request_key="repeat")
    check("events after the same request twice", len(ledger.events(sara, "purchase")), 1)


@rule("EVT-02", "No event carries the customer's name, phone or address.")
def test_events_hold_no_personal_data(data, ledger, check):
    sara = data.customer("Sara Privacy", "+966 00 000 0001")
    sara.buy(data.product())
    events = ledger.events(sara)
    sent = json.dumps(events, ensure_ascii=False)
    check.used(customer=sara.id, events=len(events))
    check("events were recorded", len(events) >= 2, True)
    for what, value in {"name": sara.name, "phone": sara.phone, "address": ADDRESS}.items():
        check(f"{what} found in the events", value in sent, False)
