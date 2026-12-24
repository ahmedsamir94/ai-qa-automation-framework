import { randomUUID } from 'node:crypto';

// Makes the products, coupons and people a browser test needs through the API, new every time.
// Setting up by API keeps the browser for the one thing the test is about.
export class Data {
  constructor(request, note) {
    this.request = request;
    this.note = note;
    this.tokens = {};
  }

  async call(method, path, role, data = {}) {
    const answer = await this.request.fetch(path, {
      method,
      data,
      headers: { Authorization: `Bearer ${await this.token(role)}` },
    });
    if (!answer.ok()) throw new Error(`${method} ${path} as ${role}: ${await answer.text()}`);
    return answer.json();
  }

  async token(role) {
    this.tokens[role] ??= await this.request
      .post('/api/login', { data: { name: `Test ${role}`, role } })
      .then((answer) => answer.json())
      .then((person) => person.token);
    return this.tokens[role];
  }

  async product({ price = '25.00', stock = 50 } = {}) {
    const mark = randomUUID().slice(0, 8);
    const product = { name_en: `Cup ${mark}`, name_ar: `فنجان ${mark}`, price, stock };
    const { sku } = await this.call('POST', '/api/seller/products', 'seller', product);
    await this.call('POST', `/api/review/products/${sku}/approve`, 'reviewer');
    this.note(`product ${sku}: ${product.name_en}, ${price} SAR, stock ${stock}`);
    return { ...product, sku };
  }

  async coupon(percent, lastDay = '2099-12-31') {
    const code = `WEB-${randomUUID().slice(0, 8).toUpperCase()}`;
    const coupon = { code, percent, last_day: lastDay };
    await this.call('POST', '/api/seller/coupons', 'seller', coupon);
    this.note(`coupon ${code}: ${percent}%, last day ${lastDay}`);
    return code;
  }

  // Take an order through the warehouse without the browser.
  async ship(orderId, sku) {
    await this.call('POST', `/api/warehouse/orders/${orderId}/pick`, 'warehouse', { sku });
    await this.call('POST', `/api/warehouse/orders/${orderId}/ship`, 'warehouse');
  }
}
