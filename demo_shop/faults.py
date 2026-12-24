"""Faults that can be planted in the demo shop on purpose, one for each rule of the shop itself.

`python -m qa_kit faults` starts the shop once per fault, runs the tests, and checks that the
test linked to the broken rule notices.
"""

FAULTS = {
    "unapproved-visible": ("CAT-01", "New products show in the shop before anyone approves them."),
    "sold-out-buyable": ("CAT-02", "A sold-out product can still be added to a cart."),
    "search-skips-arabic": ("CAT-03", "Search never looks at the Arabic name."),
    "old-price": ("CAT-04", "The shop keeps showing the price from before the change."),
    "quantity-ignored": ("CRT-01", "The cart total counts each line once, whatever its quantity."),
    "quantity-eleven": ("CRT-02", "The cart accepts 11 of one product."),
    "shared-cart": ("CRT-03", "Customers see the lines of every open cart."),
    "coupon-rounds-down": ("CPN-01", "The discount loses its last halala instead of rounding it."),
    "expired-coupon": ("CPN-02", "A coupon still works the day after its last day."),
    "coupon-twice": ("CPN-03", "The same customer can use a coupon again and again."),
    "coupon-over-100": ("CPN-04", "A coupon of 150% is accepted, so the shop pays the customer."),
    "double-charge": ("PAY-01", "A repeated checkout request charges the card again."),
    "declined-order": ("PAY-02", "A declined card still creates an order."),
    "charge-before-coupon": ("PAY-03", "The card is charged the total before the coupon."),
    "two-windows": ("PAY-04", "Two windows can both pay for the same cart."),
    "no-reservation": ("STK-01", "Placing an order leaves the stock untouched."),
    "oversell": ("STK-02", "Two customers can both buy the last item."),
    "stock-lost-on-cancel": ("STK-03", "Cancelled stock never comes back."),
    "half-reserved": ("STK-04", "A refused order leaves its first lines reserved."),
    "line-lost": ("ORD-01", "The last line of an order never reaches the warehouse."),
    "ship-half-picked": ("ORD-02", "An order can ship with lines still on the shelf."),
    "stale-status": ("ORD-03", "The customer keeps seeing the first status of the order."),
    "cancel-after-shipping": ("ORD-04", "An order can be cancelled when it is already on its way."),
    "open-orders": ("SEC-01", "Any customer can open any order by its number."),
    "no-staff-check": ("SEC-02", "Anyone who is signed in can pick, ship and deliver."),
    "order-without-payment": ("RES-01", "An order is created while payment is down."),
    "coupon-outage-blocks": ("RES-02", "The whole cart stops working when coupons are down."),
    "event-outage-blocks": ("RES-03", "Checkout fails when events are down."),
    "event-without-total": ("EVT-01", "The purchase event is sent without its total."),
    "phone-in-event": ("EVT-02", "The purchase event carries the customer's phone number."),
    "arabic-left-to-right": ("UI-01", "Arabic pages read from left to right."),
    "typed-quantity-lost": ("CRT-04", "The product list forgets the quantity the customer typed."),
    "old-sign-in-stuck": ("RES-04", "A customer with an old sign-in is stuck."),
    "mouse-only-pay": ("UI-02", "The pay button can't be reached with the keyboard."),
}

# Faults in the web pages: the file, the right code, and the wrong code that replaces it.
PAGE_FAULTS = {
    "arabic-left-to-right": ("shop.js", "language === 'ar' ? 'rtl' : 'ltr'", "'ltr'"),
    "typed-quantity-lost": ("shop.js", "shown.get(product.sku) ?? ", ""),
    "old-sign-in-stuck": ("common.js", "content.error === 'sign_in' && retry", "false"),
    "mouse-only-pay": ("shop.html", '<button id="pay"', '<button id="pay" tabindex="-1"'),
}
