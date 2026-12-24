# Planted faults

Written by `python -m qa_kit faults --write`.

34 of 34 faults were caught by the test linked to the broken rule.

| Fault | Broken rule | Caught | Rules whose tests failed |
| --- | --- | --- | --- |
| New products show in the shop before anyone approves them. | CAT-01 | yes | CAT-01 |
| A sold-out product can still be added to a cart. | CAT-02 | yes | CAT-02 |
| Search never looks at the Arabic name. | CAT-03 | yes | CAT-03 |
| The shop keeps showing the price from before the change. | CAT-04 | yes | CAT-04 |
| The cart total counts each line once, whatever its quantity. | CRT-01 | yes | CAT-04, CRT-01, PAY-03 |
| The cart accepts 11 of one product. | CRT-02 | yes | CRT-02 |
| Customers see the lines of every open cart. | CRT-03 | yes | CAT-02, CAT-04, CPN-01, CPN-02, CPN-03, CRT-01, CRT-02, CRT-03, EVT-01, EVT-02, ORD-01, ORD-02, ORD-03, ORD-04, PAY-01, PAY-02, PAY-03, PAY-04, RES-01, RES-02, RES-03, STK-01, STK-02, STK-03 |
| The discount loses its last halala instead of rounding it. | CPN-01 | yes | CPN-01, EVT-01 |
| A coupon still works the day after its last day. | CPN-02 | yes | CPN-02 |
| The same customer can use a coupon again and again. | CPN-03 | yes | CPN-03 |
| A coupon of 150% is accepted, so the shop pays the customer. | CPN-04 | yes | CPN-04 |
| A repeated checkout request charges the card again. | PAY-01 | yes | PAY-01 |
| A declined card still creates an order. | PAY-02 | yes | EVT-01, PAY-02 |
| The card is charged the total before the coupon. | PAY-03 | yes | PAY-03 |
| Two windows can both pay for the same cart. | PAY-04 | yes | PAY-04 |
| Placing an order leaves the stock untouched. | STK-01 | yes | CAT-02, ORD-03, ORD-04, PAY-02, PAY-04, STK-01, STK-02, STK-03, STK-04 |
| Two customers can both buy the last item. | STK-02 | yes | ORD-03, ORD-04, PAY-02, PAY-04, STK-01, STK-02, STK-03 |
| Cancelled stock never comes back. | STK-03 | yes | STK-03 |
| A refused order leaves its first lines reserved. | STK-04 | yes | STK-04 |
| The last line of an order never reaches the warehouse. | ORD-01 | yes | ORD-01, ORD-02 |
| An order can ship with lines still on the shelf. | ORD-02 | yes | ORD-02 |
| The customer keeps seeing the first status of the order. | ORD-03 | yes | ORD-03, ORD-04, STK-03 |
| An order can be cancelled when it is already on its way. | ORD-04 | yes | ORD-04 |
| Any customer can open any order by its number. | SEC-01 | yes | SEC-01 |
| Anyone who is signed in can pick, ship and deliver. | SEC-02 | yes | SEC-02 |
| An order is created while payment is down. | RES-01 | yes | RES-01 |
| The whole cart stops working when coupons are down. | RES-02 | yes | RES-02 |
| Checkout fails when events are down. | RES-03 | yes | RES-03 |
| The purchase event is sent without its total. | EVT-01 | yes | EVT-01 |
| The purchase event carries the customer's phone number. | EVT-02 | yes | EVT-02 |
| Arabic pages read from left to right. | UI-01 | yes | UI-01 |
| The product list forgets the quantity the customer typed. | CRT-04 | yes | CRT-04 |
| A customer with an old sign-in is stuck. | RES-04 | yes | RES-04 |
| The pay button can't be reached with the keyboard. | UI-02 | yes | UI-02 |
