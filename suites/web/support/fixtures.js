import { test as base } from '@playwright/test';
import { SellerPage } from '../pages/seller-page.js';
import { ShopPage } from '../pages/shop-page.js';
import { WarehousePage } from '../pages/warehouse-page.js';
import { Data } from './data.js';

export { expect } from '@playwright/test';
export { rule } from './rule.js';

export const test = base.extend({
  data: async ({ request }, use, info) => {
    await use(
      new Data(request, (text) => info.annotations.push({ type: 'data', description: text })),
    );
  },
  shop: async ({ page }, use) => {
    await use(new ShopPage(page));
  },
  // Staff work in windows of their own, next to the customer.
  seller: async ({ context }, use) => {
    await use(new SellerPage(await context.newPage()));
  },
  warehouse: async ({ context }, use) => {
    await use(new WarehousePage(await context.newPage()));
  },
});
