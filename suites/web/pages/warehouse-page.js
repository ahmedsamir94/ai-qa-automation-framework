export class WarehousePage {
  constructor(page) {
    this.page = page;
    this.message = page.getByRole('status');
  }

  async open() {
    await this.page.goto('/warehouse');
  }

  order(number) {
    return this.page.getByRole('region', { name: `Order ${number}` });
  }

  async pick(number, sku) {
    await this.order(number)
      .getByRole('button', { name: `Pick ${sku}` })
      .click();
  }

  async ship(number) {
    await this.order(number).getByRole('button', { name: 'Ship order' }).click();
  }

  async deliver(number) {
    await this.order(number).getByRole('button', { name: 'Mark as delivered' }).click();
  }
}
