// The customer's page. Locators use what a person sees or a screen reader says.
export class ShopPage {
  constructor(page) {
    this.page = page;
    this.message = page.getByRole('status');
    this.search = page.getByLabel('Search');
    this.cart = page.getByRole('region', { name: 'Your cart' });
    this.emptyCart = page.getByText('Your cart is empty.', { exact: true });
    this.coupon = page.getByLabel('Coupon');
    this.address = page.getByLabel('Delivery address');
    this.card = page.getByLabel('Card', { exact: true });
    this.payButton = page.getByRole('button', { name: 'Pay' });
    this.order = page.getByRole('region', { name: 'Your order' });
    this.languageButton = page.getByRole('button', { name: /العربية|English/ });
  }

  async open() {
    await this.page.goto('/');
  }

  // The value next to a name in the cart or order summary, for example "Total".
  value(area, name) {
    return area.getByRole('definition').and(area.locator(`dt:text-is("${name}") + dd`));
  }

  product(name) {
    return this.page.getByRole('listitem').filter({ hasText: name });
  }

  // The box in the product list. The cart has one with the same name, further down the page.
  quantity(name) {
    return this.product(name).getByLabel(`Quantity: ${name}`).first();
  }

  addButton(name) {
    return this.page.getByRole('button', { name: `Add to cart: ${name}` });
  }

  async add(name, quantity = 1) {
    await this.search.fill(name);
    await this.quantity(name).fill(String(quantity));
    await this.addButton(name).click();
  }

  async useCoupon(code) {
    await this.coupon.fill(code);
    await this.page.getByRole('button', { name: 'Apply' }).click();
  }

  async pay({ card = 'Demo card', address = '12 Demo Street, Riyadh' } = {}) {
    await this.address.fill(address);
    await this.card.selectOption({ label: card });
    await this.payButton.click();
  }

  async orderNumber() {
    return this.value(this.order, 'Order number').innerText();
  }

  async refreshStatus() {
    await this.page.getByRole('button', { name: 'Refresh status' }).click();
  }

  async cancelOrder() {
    await this.page.getByRole('button', { name: 'Cancel order' }).click();
  }
}
