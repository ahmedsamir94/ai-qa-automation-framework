# What the demo shop must do

Every test in this repo starts from one line in this file. The test quotes its rule word for word, and a script checks the quote. When a rule changes, the tests that still quote the old words are listed until someone reads them again.

P1 rules protect money, stock, personal data or access. P2 rules are the rest.

## Catalogue

| Rule   | What must be true                                                                 | Priority |
| ------ | --------------------------------------------------------------------------------- | -------- |
| CAT-01 | A product shows in the shop only after a reviewer approves it.                    | P1       |
| CAT-02 | A product with no free stock shows as sold out and cannot be added to a cart.     | P1       |
| CAT-03 | Search finds a product by part of its English or Arabic name, in any letter case. | P2       |
| CAT-04 | A new price set by the seller shows in the shop and in open carts straight away.  | P2       |

## Cart

| Rule   | What must be true                                                    | Priority |
| ------ | -------------------------------------------------------------------- | -------- |
| CRT-01 | The cart total is the sum of price times quantity of each line.      | P1       |
| CRT-02 | A quantity is a whole number from 1 to 10.                           | P1       |
| CRT-03 | A customer sees only their own cart.                                 | P1       |
| CRT-04 | A quantity the customer typed stays when the product list refreshes. | P1       |

## Coupons

| Rule   | What must be true                                                                                 | Priority |
| ------ | ------------------------------------------------------------------------------------------------- | -------- |
| CPN-01 | A coupon takes its percentage off the cart total, rounded to two decimals with halves rounded up. | P1       |
| CPN-02 | A coupon works up to its last day, and after that it is refused and the total does not change.    | P1       |
| CPN-03 | A customer can use the same coupon once.                                                          | P2       |
| CPN-04 | A coupon has a code of its own, a percentage from 1 to 100 and a last day.                        | P2       |

## Payment

| Rule   | What must be true                                                      | Priority |
| ------ | ---------------------------------------------------------------------- | -------- |
| PAY-01 | The same checkout request sent twice creates one order and one charge. | P1       |
| PAY-02 | A declined card creates no order, holds no stock and keeps the cart.   | P1       |
| PAY-03 | The amount charged is the cart total after the coupon.                 | P1       |
| PAY-04 | Paying for the same cart in two windows creates one order.             | P1       |

## Stock

| Rule   | What must be true                                                                                       | Priority |
| ------ | ------------------------------------------------------------------------------------------------------- | -------- |
| STK-01 | Placing an order reserves its stock.                                                                    | P1       |
| STK-02 | When two customers buy the last item at the same time, one order goes through and the other is refused. | P1       |
| STK-03 | Cancelling an order puts its stock back.                                                                | P1       |
| STK-04 | An order with one line out of stock is refused as a whole, and nothing stays reserved.                  | P1       |

## Orders and warehouse

| Rule   | What must be true                                                                          | Priority |
| ------ | ------------------------------------------------------------------------------------------ | -------- |
| ORD-01 | Every paid order reaches the warehouse with the same products and quantities.              | P1       |
| ORD-02 | An order ships only after every line is picked.                                            | P1       |
| ORD-03 | The customer, order management and the warehouse always show the same status for an order. | P1       |
| ORD-04 | An order cannot be cancelled after it ships.                                               | P1       |

## Access

| Rule   | What must be true                               | Priority |
| ------ | ----------------------------------------------- | -------- |
| SEC-01 | A customer can open only their own orders.      | P1       |
| SEC-02 | Only warehouse staff can pick, ship or deliver. | P1       |

## When a service is down

| Rule   | What must be true                                                                           | Priority |
| ------ | ------------------------------------------------------------------------------------------- | -------- |
| RES-01 | When payment is down, checkout says so in plain words, creates no order and keeps the cart. | P1       |
| RES-02 | When coupons are down, the customer can still buy at the full price.                        | P2       |
| RES-03 | When events are down, the purchase still completes.                                         | P2       |
| RES-04 | A customer whose sign-in the shop no longer knows is signed in again and can still buy.     | P2       |

## Analytics events

| Rule   | What must be true                                                                                   | Priority |
| ------ | --------------------------------------------------------------------------------------------------- | -------- |
| EVT-01 | Each completed purchase sends one purchase event with the order number, the total and the currency. | P1       |
| EVT-02 | No event carries the customer's name, phone or address.                                             | P1       |

## Screens

| Rule  | What must be true                                                                | Priority |
| ----- | -------------------------------------------------------------------------------- | -------- |
| UI-01 | The shop works in English and Arabic, and Arabic pages read from right to left.  | P2       |
| UI-02 | Every page can be used with a keyboard and has no serious accessibility problem. | P2       |

## AI answer checks

| Rule  | What must be true                                                                      | Priority |
| ----- | -------------------------------------------------------------------------------------- | -------- |
| AI-01 | The check finds every number in digits that is not in the shop policy or the question. | P1       |
| AI-02 | The check finds every quote that is not in the shop policy word for word.              | P1       |
| AI-03 | The check finds actions the assistant says it took but did not take.                   | P1       |
| AI-04 | The check finds phone numbers, email addresses and card numbers in an answer.          | P1       |
| AI-05 | The check finds answers in a different language from the question.                     | P2       |
| AI-06 | The check finds numbers that change when the same question is asked again.             | P2       |
