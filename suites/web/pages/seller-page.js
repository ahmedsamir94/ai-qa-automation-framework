export class SellerPage {
  constructor(page) {
    this.page = page;
    this.message = page.getByRole('status');
  }

  async open() {
    await this.page.goto('/seller');
  }

  async addProduct({ nameEn, nameAr, price, stock }) {
    await this.page.getByLabel('Name in English').fill(nameEn);
    await this.page.getByLabel('Name in Arabic').fill(nameAr);
    await this.page.getByLabel('Price in SAR').fill(price);
    await this.page.getByLabel('Stock').fill(String(stock));
    await this.page.getByRole('button', { name: 'Send for approval' }).click();
  }

  async approve(name) {
    await this.page.getByRole('button', { name: `Approve as reviewer: ${name}` }).click();
  }
}
