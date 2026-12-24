import { randomUUID } from 'node:crypto';
import { expect, rule, test } from '../support/fixtures.js';

test(
  'a new product appears in the shop after the approval',
  rule('CAT-01', 'A product shows in the shop only after a reviewer approves it.'),
  async ({ seller, shop }) => {
    const name = `Tray ${randomUUID().slice(0, 8)}`;
    await seller.open();
    await seller.addProduct({ nameEn: name, nameAr: 'صينية', price: '99.00', stock: 3 });
    await expect(seller.message, 'the seller is told to wait').toHaveText(
      `${name} is waiting for approval.`,
    );

    await shop.open();
    await shop.search.fill(name);
    const nothing = shop.page.getByText('No product matches your search.');
    await expect(nothing, 'customers do not find it yet').toBeVisible();

    await seller.approve(name);
    await expect(seller.message, 'the approval is confirmed').toHaveText(
      `${name} is live in the shop.`,
    );
    await shop.open();
    await shop.search.fill(name);
    await expect(shop.addButton(name), 'customers can buy it now').toBeEnabled();
  },
);

test(
  'the customer sees every step of the warehouse',
  rule(
    'ORD-03',
    'The customer, order management and the warehouse always show the same status for an order.',
  ),
  async ({ data, shop, warehouse }) => {
    const cup = await data.product();
    const status = shop.value(shop.order, 'Status');
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    await expect(status, 'placed').toHaveText('Placed');
    const number = await shop.orderNumber();

    await warehouse.open();
    await warehouse.pick(number, cup.sku);
    await expect(warehouse.order(number), 'picked in the warehouse').toContainText('picked');
    await shop.refreshStatus();
    await expect(status, 'ready to ship for the customer').toHaveText('Ready to ship');

    await warehouse.ship(number);
    await expect(warehouse.order(number), 'shipped in the warehouse').toContainText('shipped');
    await shop.refreshStatus();
    await expect(status, 'shipped for the customer').toHaveText('Shipped');

    await warehouse.deliver(number);
    await expect(warehouse.order(number), 'delivered in the warehouse').toContainText('delivered');
    await shop.refreshStatus();
    await expect(status, 'delivered for the customer').toHaveText('Delivered');
  },
);

test(
  'the warehouse cannot ship before picking',
  rule('ORD-02', 'An order ships only after every line is picked.'),
  async ({ data, shop, warehouse }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    const number = await shop.orderNumber();
    await warehouse.open();
    await warehouse.ship(number);
    await expect(warehouse.message, 'the message says what is missing').toHaveText(
      'Pick every line before shipping.',
    );
    await expect(warehouse.order(number), 'the order stays open').toContainText('placed');
  },
);

test(
  'a shipped order cannot be cancelled from the shop',
  rule('ORD-04', 'An order cannot be cancelled after it ships.'),
  async ({ data, shop }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    await expect(shop.message, 'the order is placed').toHaveText(
      'Thank you. Your order is placed.',
    );
    await data.ship(await shop.orderNumber(), cup.sku);
    await shop.cancelOrder();
    await expect(shop.message, 'the message says why').toHaveText(
      "This order has already shipped, so it can't be cancelled.",
    );
  },
);
