import pytest

from qa_kit.testing import rule
from suites.support.data import day


@pytest.mark.parametrize(
    ("price", "percent", "total"),
    [
        ("20.00", 25, "15.00"),
        ("33.35", 10, "30.01"),  # 3.335 off, a half that rounds up to 3.34
        ("0.05", 10, "0.04"),  # 0.005 off, the smallest half
        ("10.04", 10, "9.04"),  # 1.004 off, just under a half
        ("99.99", 100, "0.00"),
    ],
)
@rule("CPN-01", "A coupon takes its percentage off the cart total, rounded to two decimals with halves rounded up.")
def test_discount_is_rounded_to_two_decimals(data, check, price, percent, total):
    sku, code, sara = data.product(price=price), data.coupon(percent), data.customer()
    check.used(product=sku, price=price, coupon=code, percent=percent)
    sara.put_in_cart(sku)
    check("total after the coupon", sara.use_coupon(code)["total"], total)


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_coupon_works_on_its_last_day(data, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20, last_day=day(0)), data.customer()
    check.used(coupon=code, last_day=day(0))
    sara.put_in_cart(sku)
    check("total after the coupon", sara.use_coupon(code)["total"], "40.00")


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_coupon_is_refused_the_day_after(data, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20, last_day=day(-1)), data.customer()
    check.used(coupon=code, last_day=day(-1))
    sara.put_in_cart(sku)
    answer = sara.use_coupon(code)
    check("answer", answer.status, 409)
    check("message", answer.message, "This coupon has expired.")
    check("total", sara.cart()["total"], "50.00")


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_coupon_that_expires_in_the_cart_is_not_paid_with(data, ledger, move_to, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20, last_day=day(0)), data.customer()
    check.used(coupon=code, last_day=day(0), paid_on=day(1))
    sara.put_in_cart(sku)
    check("total on the last day", sara.use_coupon(code)["total"], "40.00")
    move_to(1)
    answer = sara.checkout()
    check("answer the day after", answer.status, 409)
    check("orders", ledger.orders_of(sara), [])
    check("total after the refusal", sara.cart()["total"], "50.00")
    check("paid after seeing the new total", sara.checkout()["total"], "50.00")


@rule("CPN-03", "A customer can use the same coupon once.")
def test_second_use_is_refused_but_another_customer_can_use_it(data, check):
    sku, code, sara, omar = data.product(price="50.00"), data.coupon(20), data.customer(), data.customer("Omar Test")
    check.used(product=sku, coupon=code)
    sara.put_in_cart(sku)
    sara.use_coupon(code)
    check("paid on the first order", sara.checkout()["total"], "40.00")
    sara.put_in_cart(sku)
    answer = sara.use_coupon(code)
    check("answer to the second use", answer.status, 409)
    check("message", answer.message, "You have already used this coupon.")
    omar.put_in_cart(sku)
    check("total of another customer", omar.use_coupon(code)["total"], "40.00")


SOUND = "A coupon has a code of its own, a percentage from 1 to 100 and a last day."


@pytest.mark.parametrize(
    ("percent", "last_day"),
    [
        (0, "2099-12-31"),
        (101, "2099-12-31"),
        (150, "2099-12-31"),
        (-10, "2099-12-31"),
        ("10", "2099-12-31"),
        (10, "soon"),
    ],
)
@rule("CPN-04", SOUND)
def test_coupon_with_a_wrong_value_is_refused(data, check, percent, last_day):
    check.used(percent=repr(percent), last_day=last_day)
    coupon = {"code": "TEST-WRONG", "percent": percent, "last_day": last_day}
    check("answer", data.seller.call("POST", "/api/seller/coupons", **coupon).status, 400)
    check("answer when a customer tries it", data.customer().use_coupon("TEST-WRONG").status, 404)


@rule("CPN-04", SOUND)
def test_code_can_be_used_for_one_coupon_only(data, check):
    code = data.coupon(10)
    check.used(coupon=code)
    second = data.seller.call("POST", "/api/seller/coupons", code=code, percent=50, last_day="2099-12-31")
    check("answer", second.status, 409)


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_last_day_written_without_dashes_counts_too(data, check):
    code, yesterday = f"SHORT-{data.customer().id}", day(-1).replace("-", "")
    check.used(coupon=code, last_day=yesterday)
    created = data.seller.call("POST", "/api/seller/coupons", code=code, percent=10, last_day=yesterday)
    check("coupon created", created.status, 200)
    check("answer when a customer uses it", data.customer().use_coupon(code).status, 409)
