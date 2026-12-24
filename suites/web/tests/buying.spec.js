import { expect, rule, test } from '../support/fixtures.js';

test(
  'a customer pays the total after the coupon',
  rule('PAY-03', 'The amount charged is the cart total after the coupon.'),
  async ({ data, shop }) => {
    const cup = await data.product({ price: '33.35' });
    const coupon = await data.coupon(10);
    await shop.open();
    await shop.add(cup.name_en, 2);
    await shop.useCoupon(coupon);
    await expect(shop.value(shop.cart, 'Subtotal'), 'subtotal is 66.70').toHaveText('66.70 SAR');
    await expect(shop.value(shop.cart, 'Discount'), 'discount is 6.67').toHaveText('6.67 SAR');
    await expect(shop.value(shop.cart, 'Total'), 'total is 60.03').toHaveText('60.03 SAR');

    await shop.pay();
    await expect(shop.message, 'the order is confirmed').toHaveText(
      'Thank you. Your order is placed.',
    );
    await expect(shop.value(shop.order, 'Paid'), 'the paid amount is 60.03').toHaveText(
      '60.03 SAR',
    );
    await expect(shop.emptyCart, 'the cart is empty again').toBeVisible();
  },
);

test(
  'a sold-out product has no working button',
  rule('CAT-02', 'A product with no free stock shows as sold out and cannot be added to a cart.'),
  async ({ data, shop }) => {
    const cup = await data.product({ stock: 0 });
    await shop.open();
    await shop.search.fill(cup.name_en);
    const button = shop.product(cup.name_en).getByRole('button', { name: 'Sold out' });
    await expect(button, 'the button says sold out and is off').toBeDisabled();
  },
);

test(
  'a quantity over ten is refused in plain words',
  rule('CRT-02', 'A quantity is a whole number from 1 to 10.'),
  async ({ data, shop }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en, 11);
    const words = 'Choose a whole number from 1 to 10.';
    await expect(shop.message, 'the message says what is allowed').toHaveText(words);
    await expect(shop.emptyCart, 'nothing was added').toBeVisible();
  },
);

test(
  'a typed quantity survives a slow search',
  rule('CRT-04', 'A quantity the customer typed stays when the product list refreshes.'),
  async ({ data, page, shop }) => {
    const cup = await data.product({ price: '25.00' });
    await shop.open();
    await expect(shop.product('Coffee pot'), 'the full list is shown').toBeVisible();
    const box = shop.quantity(cup.name_en);
    await box.evaluate((node) => (node.dataset.seen = 'yes'));
    // Hold the answer to the search until the customer has typed a quantity.
    let release;
    const typed = new Promise((resolve) => (release = resolve));
    await page.route('**/api/products?search=Cup*', async (route) => {
      await typed;
      await route.continue();
    });
    await shop.search.fill(cup.name_en);
    await box.fill('3');
    release();
    await expect(shop.product('Coffee pot'), 'the list is refreshed').toHaveCount(0);
    await expect(box, 'the quantity is still 3').toHaveValue('3');
    await expect(box, 'it is still the same box').toHaveAttribute('data-seen', 'yes');
    await shop.addButton(cup.name_en).click();
    await expect(shop.value(shop.cart, 'Total'), 'three are in the cart').toHaveText('75.00 SAR');
  },
);

test(
  'an expired coupon is refused and the total stays',
  rule(
    'CPN-02',
    'A coupon works up to its last day, and after that it is refused and the total does not change.',
  ),
  async ({ data, shop }) => {
    const cup = await data.product({ price: '50.00' });
    const coupon = await data.coupon(20, '2025-01-31');
    await shop.open();
    await shop.add(cup.name_en);
    await shop.useCoupon(coupon);
    await expect(shop.message, 'the message says why').toHaveText('This coupon has expired.');
    await expect(shop.value(shop.cart, 'Total'), 'total is still 50.00').toHaveText('50.00 SAR');
  },
);

test(
  'a declined card keeps the cart, and another card works',
  rule('PAY-02', 'A declined card creates no order, holds no stock and keeps the cart.'),
  async ({ data, shop }) => {
    const cup = await data.product({ price: '80.00' });
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay({ card: 'Demo card that is declined' });
    const words = 'Your card was declined. Please try another card.';
    await expect(shop.message, 'the message says what to do').toHaveText(words);
    await expect(shop.order, 'no order is shown').toBeHidden();
    await expect(shop.value(shop.cart, 'Total'), 'the cart is kept').toHaveText('80.00 SAR');

    await shop.pay();
    await expect(shop.value(shop.order, 'Status'), 'the second card works').toHaveText('Placed');
  },
);

test(
  'the page explains a payment outage and keeps the cart',
  rule(
    'RES-01',
    'When payment is down, checkout says so in plain words, creates no order and keeps the cart.',
  ),
  async ({ data, page, shop }) => {
    const cup = await data.product({ price: '80.00' });
    const words =
      'Payment is not available right now. Your cart is saved, so please try again in a few minutes.';
    // The outage is made in this browser only, so the other tests keep a working shop.
    await page.route('**/api/checkout', (route) =>
      route.fulfill({ status: 503, json: { error: 'payment_down', message: words } }),
    );
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    await expect(shop.message, 'the message is in plain words').toHaveText(words);
    await expect(shop.value(shop.cart, 'Total'), 'the cart is kept').toHaveText('80.00 SAR');
    await expect(shop.payButton, 'the customer can try again').toBeEnabled();
  },
);

test(
  'the cart says why a discount is gone during an outage',
  rule('RES-02', 'When coupons are down, the customer can still buy at the full price.'),
  async ({ data, page, shop }) => {
    const cup = await data.product({ price: '50.00' });
    const coupon = await data.coupon(20);
    const words = 'Coupons are not available right now. You can still buy at the full price.';
    await shop.open();
    await shop.add(cup.name_en);
    await shop.useCoupon(coupon);
    await expect(shop.value(shop.cart, 'Total'), 'the coupon works').toHaveText('40.00 SAR');
    // The API's answer during an outage, for this browser only. suites/outages checks the real one.
    await page.route('**/api/cart', async (route) => {
      const cart = await (await route.fetch()).json();
      const down = { discount: '0.00', total: '50.00', notice: words, notice_code: 'coupons_down' };
      await route.fulfill({ json: { ...cart, ...down } });
    });
    await page.reload();
    await expect(shop.value(shop.cart, 'Total'), 'the full price is shown').toHaveText('50.00 SAR');
    await expect(shop.cart.getByText(words), 'the cart says why').toBeVisible();
  },
);

test(
  'a customer from before a restart can still buy',
  rule(
    'RES-04',
    'A customer whose sign-in the shop no longer knows is signed in again and can still buy.',
  ),
  async ({ data, page, shop }) => {
    const cup = await data.product({ price: '25.00' });
    await page.addInitScript(() => {
      if (!localStorage.getItem('token-customer')) localStorage.setItem('token-customer', 'old');
    });
    await shop.open();
    await shop.add(cup.name_en);
    await expect(shop.value(shop.cart, 'Total'), 'the cart works').toHaveText('25.00 SAR');
  },
);
