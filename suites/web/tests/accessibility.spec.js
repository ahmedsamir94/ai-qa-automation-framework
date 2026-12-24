import AxeBuilder from '@axe-core/playwright';
import { expect, rule, test } from '../support/fixtures.js';
import { tabTo } from '../support/keyboard.js';

const EVERYONE = 'Every page can be used with a keyboard and has no serious accessibility problem.';

async function seriousProblems(page) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  return violations
    .filter((one) => ['serious', 'critical'].includes(one.impact))
    .map((one) => `${one.id}: ${one.nodes.length} places`);
}

test(
  'the shop has no serious problem in either language',
  rule('UI-02', EVERYONE),
  async ({ data, page, shop }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en);
    await expect(shop.payButton, 'the cart is open').toBeVisible();
    expect(await seriousProblems(page), 'no serious problem in English').toEqual([]);
    await shop.languageButton.click();
    await expect(shop.languageButton, 'the page is Arabic').toHaveText('English');
    expect(await seriousProblems(page), 'no serious problem in Arabic').toEqual([]);
  },
);

test(
  'the staff pages have no serious problem',
  rule('UI-02', EVERYONE),
  async ({ data, seller, shop, warehouse }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    const number = await shop.orderNumber();
    await seller.open();
    expect(await seriousProblems(seller.page), 'no serious problem for the seller').toEqual([]);
    await warehouse.open();
    await expect(warehouse.order(number), 'the order is listed').toBeVisible();
    expect(await seriousProblems(warehouse.page), 'no serious problem in the warehouse').toEqual(
      [],
    );
  },
);

test(
  'a customer buys with the keyboard only',
  rule('UI-02', EVERYONE),
  async ({ data, page, shop }) => {
    const cup = await data.product({ price: '54.00' });
    await shop.open();
    await expect(shop.product('Coffee pot'), 'the products are listed').toBeVisible();
    await tabTo(page, shop.search);
    await page.keyboard.type(cup.name_en);
    await expect(shop.product('Coffee pot'), 'the search is done').toHaveCount(0);
    await tabTo(page, shop.addButton(cup.name_en));
    await page.keyboard.press('Enter');
    await expect(shop.message, 'the product is in the cart').toHaveText('Added to your cart.');
    await tabTo(page, shop.address);
    await page.keyboard.type('12 Demo Street, Riyadh');
    await tabTo(page, shop.payButton);
    await page.keyboard.press('Enter');
    await expect(shop.message, 'the order is placed').toHaveText(
      'Thank you. Your order is placed.',
    );
  },
);

test(
  'staff add, pick and ship with the keyboard only',
  rule('UI-02', EVERYONE),
  async ({ data, seller, shop, warehouse }) => {
    const cup = await data.product();
    await shop.open();
    await shop.add(cup.name_en);
    await shop.pay();
    const number = await shop.orderNumber();

    const form = seller.page;
    await seller.open();
    const name = `Tray ${number}`;
    const values = { 'Name in English': name, 'Name in Arabic': 'صينية', 'Price in SAR': '9.00' };
    for (const [label, value] of Object.entries({ ...values, Stock: '3' })) {
      await tabTo(form, form.getByLabel(label));
      await form.keyboard.press('ControlOrMeta+A');
      await form.keyboard.type(value);
    }
    await tabTo(form, form.getByRole('button', { name: 'Send for approval' }));
    await form.keyboard.press('Enter');
    await expect(seller.message, 'the product is sent').toHaveText(
      `${name} is waiting for approval.`,
    );

    await warehouse.open();
    const job = warehouse.order(number);
    await expect(job, 'the order is listed').toContainText('placed');
    await tabTo(warehouse.page, job.getByRole('button', { name: `Pick ${cup.sku}` }));
    await warehouse.page.keyboard.press('Enter');
    await expect(job, 'the order is picked').toContainText('picked');
    await tabTo(warehouse.page, job.getByRole('button', { name: 'Ship order' }));
    await warehouse.page.keyboard.press('Enter');
    await expect(job, 'the order is shipped').toContainText('shipped');
  },
);
