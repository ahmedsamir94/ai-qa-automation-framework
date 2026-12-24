import { expect, rule, test } from '../support/fixtures.js';

const BOTH = 'The shop works in English and Arabic, and Arabic pages read from right to left.';

test('a customer buys in Arabic', rule('UI-01', BOTH), async ({ data, page, shop }) => {
  const cup = await data.product({ price: '54.00' });
  await shop.open();
  await shop.languageButton.click();
  await expect(page, 'the title is Arabic').toHaveTitle('متجر تجريبي');

  await page.getByLabel('بحث').fill(cup.name_ar);
  await page.getByRole('button', { name: `أضف إلى السلة: ${cup.name_ar}` }).click();
  await expect(shop.message, 'the message is Arabic').toHaveText('تمت الإضافة إلى سلتك.');
  await page.getByLabel('عنوان التوصيل').fill('شارع تجريبي 12، الرياض');
  await page.getByRole('button', { name: 'ادفع' }).click();
  await expect(shop.message, 'the order is confirmed in Arabic').toHaveText(
    'شكرا لك. تم استلام طلبك.',
  );
  const order = page.getByRole('region', { name: 'طلبك' });
  await expect(shop.value(order, 'المدفوع'), 'the price keeps its digits').toHaveText('54.00 SAR');
});

test('problems are explained in Arabic', rule('UI-01', BOTH), async ({ data, page, shop }) => {
  const cup = await data.product();
  await shop.open();
  await shop.languageButton.click();
  await page.getByLabel('بحث').fill(cup.name_ar);
  await page.getByRole('button', { name: `أضف إلى السلة: ${cup.name_ar}` }).click();
  await page.getByLabel('عنوان التوصيل').fill('شارع تجريبي 12، الرياض');
  await page.getByLabel('البطاقة', { exact: true }).selectOption({ label: 'بطاقة تجريبية مرفوضة' });
  await page.getByRole('button', { name: 'ادفع' }).click();
  await expect(shop.message, 'the refusal is in Arabic').toHaveText(
    'تم رفض البطاقة. جرب بطاقة أخرى.',
  );
});

test('Arabic reads from right to left', rule('UI-01', BOTH), async ({ page, shop }) => {
  const startOf = async (locator) => (await locator.boundingBox()).x;
  const products = page.getByRole('heading', { level: 1 });
  await shop.open();
  await expect(products, 'the shop name is shown').toBeVisible();
  const english = (await startOf(shop.languageButton)) > (await startOf(products));
  expect(english, 'in English the language button is on the right').toBe(true);

  await shop.languageButton.click();
  await expect(shop.languageButton, 'the button now offers English').toHaveText('English');
  const arabic = (await startOf(shop.languageButton)) < (await startOf(products));
  expect(arabic, 'in Arabic the language button is on the left').toBe(true);

  await page.reload();
  await expect(shop.languageButton, 'the choice is kept after a reload').toHaveText('English');
});
