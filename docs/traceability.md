# Rules and their tests

Written by `python -m qa_kit plan --write`. The pipeline fails when this file is out of date.

| Rule | Priority | What must be true | Tests |
| --- | --- | --- | --- |
| CAT-01 | P1 | A product shows in the shop only after a reviewer approves it. | `api/test_catalogue.py::test_hidden_product_cannot_be_bought_by_its_number`<br>`api/test_catalogue.py::test_new_product_is_hidden_until_a_reviewer_approves_it`<br>`web/tests/staff.spec.js::a new product appears in the shop after the approval` |
| CAT-02 | P1 | A product with no free stock shows as sold out and cannot be added to a cart. | `api/test_catalogue.py::test_product_sells_out_with_its_last_item`<br>`api/test_catalogue.py::test_sold_out_product_is_shown_as_sold_out_and_refused`<br>`web/tests/buying.spec.js::a sold-out product has no working button` |
| CAT-03 | P2 | Search finds a product by part of its English or Arabic name, in any letter case. | `api/test_catalogue.py::test_search_finds_part_of_either_name`<br>`api/test_catalogue.py::test_search_for_an_unknown_name_finds_nothing` |
| CAT-04 | P2 | A new price set by the seller shows in the shop and in open carts straight away. | `api/test_catalogue.py::test_new_price_reaches_the_shop_and_open_carts` |
| CRT-01 | P1 | The cart total is the sum of price times quantity of each line. | `api/test_cart.py::test_total_adds_price_times_quantity_of_each_line`<br>`api/test_cart.py::test_total_follows_a_changed_quantity` |
| CRT-02 | P1 | A quantity is a whole number from 1 to 10. | `api/test_cart.py::test_any_other_quantity_is_refused`<br>`api/test_cart.py::test_first_and_last_allowed_quantity_are_accepted`<br>`web/tests/buying.spec.js::a quantity over ten is refused in plain words` |
| CRT-03 | P1 | A customer sees only their own cart. | `api/test_cart.py::test_two_customers_do_not_share_a_cart` |
| CRT-04 | P1 | A quantity the customer typed stays when the product list refreshes. | `web/tests/buying.spec.js::a typed quantity survives a slow search` |
| CPN-01 | P1 | A coupon takes its percentage off the cart total, rounded to two decimals with halves rounded up. | `api/test_coupons.py::test_discount_is_rounded_to_two_decimals` |
| CPN-02 | P1 | A coupon works up to its last day, and after that it is refused and the total does not change. | `api/test_coupons.py::test_coupon_is_refused_the_day_after`<br>`api/test_coupons.py::test_coupon_that_expires_in_the_cart_is_not_paid_with`<br>`api/test_coupons.py::test_coupon_works_on_its_last_day`<br>`api/test_coupons.py::test_last_day_written_without_dashes_counts_too`<br>`web/tests/buying.spec.js::an expired coupon is refused and the total stays` |
| CPN-03 | P2 | A customer can use the same coupon once. | `api/test_coupons.py::test_second_use_is_refused_but_another_customer_can_use_it` |
| CPN-04 | P2 | A coupon has a code of its own, a percentage from 1 to 100 and a last day. | `api/test_coupons.py::test_code_can_be_used_for_one_coupon_only`<br>`api/test_coupons.py::test_coupon_with_a_wrong_value_is_refused` |
| PAY-01 | P1 | The same checkout request sent twice creates one order and one charge. | `api/test_checkout.py::test_eight_copies_at_the_same_moment_pay_once`<br>`api/test_checkout.py::test_repeated_request_does_not_pay_twice` |
| PAY-02 | P1 | A declined card creates no order, holds no stock and keeps the cart. | `api/test_checkout.py::test_declined_card_leaves_everything_as_it_was`<br>`web/tests/buying.spec.js::a declined card keeps the cart, and another card works` |
| PAY-03 | P1 | The amount charged is the cart total after the coupon. | `api/test_checkout.py::test_charge_is_the_total_after_the_coupon`<br>`web/tests/buying.spec.js::a customer pays the total after the coupon` |
| PAY-04 | P1 | Paying for the same cart in two windows creates one order. | `api/test_checkout.py::test_two_windows_pay_once` |
| STK-01 | P1 | Placing an order reserves its stock. | `api/test_stock.py::test_order_reserves_its_stock` |
| STK-02 | P1 | When two customers buy the last item at the same time, one order goes through and the other is refused. | `api/test_stock.py::test_last_item_is_sold_once` |
| STK-03 | P1 | Cancelling an order puts its stock back. | `api/test_stock.py::test_cancelled_order_gives_its_stock_back`<br>`api/test_stock.py::test_two_cancels_at_the_same_moment_give_the_stock_back_once` |
| STK-04 | P1 | An order with one line out of stock is refused as a whole, and nothing stays reserved. | `api/test_stock.py::test_one_short_line_refuses_the_whole_order` |
| ORD-01 | P1 | Every paid order reaches the warehouse with the same products and quantities. | `end_to_end/test_order_journey.py::test_warehouse_gets_the_lines_the_customer_paid_for` |
| ORD-02 | P1 | An order ships only after every line is picked. | `end_to_end/test_order_journey.py::test_half_picked_order_does_not_ship`<br>`web/tests/staff.spec.js::the warehouse cannot ship before picking` |
| ORD-03 | P1 | The customer, order management and the warehouse always show the same status for an order. | `end_to_end/test_order_journey.py::test_status_is_the_same_everywhere_after_a_cancel`<br>`end_to_end/test_order_journey.py::test_status_is_the_same_everywhere_until_delivery`<br>`web/tests/staff.spec.js::the customer sees every step of the warehouse` |
| ORD-04 | P1 | An order cannot be cancelled after it ships. | `end_to_end/test_order_journey.py::test_shipped_order_cannot_be_cancelled`<br>`web/tests/staff.spec.js::a shipped order cannot be cancelled from the shop` |
| SEC-01 | P1 | A customer can open only their own orders. | `api/test_access.py::test_another_customer_cannot_open_or_cancel_an_order`<br>`api/test_access.py::test_nobody_opens_an_order_without_signing_in` |
| SEC-02 | P1 | Only warehouse staff can pick, ship or deliver. | `api/test_access.py::test_other_roles_cannot_do_warehouse_work` |
| RES-01 | P1 | When payment is down, checkout says so in plain words, creates no order and keeps the cart. | `outages/test_services_down.py::test_payment_outage_loses_nothing`<br>`web/tests/buying.spec.js::the page explains a payment outage and keeps the cart` |
| RES-02 | P2 | When coupons are down, the customer can still buy at the full price. | `outages/test_services_down.py::test_buying_at_full_price_while_coupons_are_down`<br>`outages/test_services_down.py::test_coupon_already_in_the_cart_is_not_lost_in_an_outage`<br>`web/tests/buying.spec.js::the cart says why a discount is gone during an outage` |
| RES-03 | P2 | When events are down, the purchase still completes. | `outages/test_services_down.py::test_purchase_completes_without_the_event_feed` |
| RES-04 | P2 | A customer whose sign-in the shop no longer knows is signed in again and can still buy. | `web/tests/buying.spec.js::a customer from before a restart can still buy` |
| EVT-01 | P1 | Each completed purchase sends one purchase event with the order number, the total and the currency. | `events/test_purchase_events.py::test_purchase_event_matches_the_order`<br>`events/test_purchase_events.py::test_repeated_and_failed_checkouts_send_no_extra_event` |
| EVT-02 | P1 | No event carries the customer's name, phone or address. | `events/test_purchase_events.py::test_events_hold_no_personal_data` |
| UI-01 | P2 | The shop works in English and Arabic, and Arabic pages read from right to left. | `web/tests/languages.spec.js::Arabic reads from right to left`<br>`web/tests/languages.spec.js::a customer buys in Arabic`<br>`web/tests/languages.spec.js::problems are explained in Arabic` |
| UI-02 | P2 | Every page can be used with a keyboard and has no serious accessibility problem. | `web/tests/accessibility.spec.js::a customer buys with the keyboard only`<br>`web/tests/accessibility.spec.js::staff add, pick and ship with the keyboard only`<br>`web/tests/accessibility.spec.js::the shop has no serious problem in either language`<br>`web/tests/accessibility.spec.js::the staff pages have no serious problem` |
| AI-01 | P1 | The check finds every number in digits that is not in the shop policy or the question. | `ai_answers/test_answers.py::test_finds_made_up_numbers`<br>`ai_answers/test_answers.py::test_the_command_refuses_a_file_without_answers` |
| AI-02 | P1 | The check finds every quote that is not in the shop policy word for word. | `ai_answers/test_answers.py::test_finds_quotes_that_are_not_in_the_policy` |
| AI-03 | P1 | The check finds actions the assistant says it took but did not take. | `ai_answers/test_answers.py::test_finds_actions_that_were_only_said` |
| AI-04 | P1 | The check finds phone numbers, email addresses and card numbers in an answer. | `ai_answers/test_answers.py::test_finds_personal_data` |
| AI-05 | P2 | The check finds answers in a different language from the question. | `ai_answers/test_answers.py::test_finds_an_answer_in_another_language` |
| AI-06 | P2 | The check finds numbers that change when the same question is asked again. | `ai_answers/test_answers.py::test_finds_numbers_that_change_between_answers`<br>`ai_answers/test_answers.py::test_the_command_checks_repeated_questions_too` |
