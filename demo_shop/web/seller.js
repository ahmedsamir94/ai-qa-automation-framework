import { $, api, attempt, element } from './common.js';

function show(product) {
  $('none').hidden = true;
  const item = element('li');
  const row = element('div', undefined, { className: 'row' });
  const status = element('span', 'Waiting for approval');
  const approve = element('button', 'Approve as reviewer', { type: 'button', className: 'plain' });
  approve.setAttribute('aria-label', `Approve as reviewer: ${product.name}`);
  approve.addEventListener('click', () =>
    attempt(async () => {
      await api('POST', `/api/review/products/${product.sku}/approve`, {}, 'reviewer');
      status.textContent = 'Live in the shop';
      approve.disabled = true;
      return `${product.name} is live in the shop.`;
    }),
  );
  row.append(status, approve);
  item.append(element('h3', product.name), row);
  $('added').prepend(item);
}

$('add').addEventListener('submit', (event) => {
  event.preventDefault();
  attempt(async () => {
    const name = $('name-en').value.trim();
    const { sku } = await api(
      'POST',
      '/api/seller/products',
      {
        name_en: name,
        name_ar: $('name-ar').value.trim(),
        price: $('price').value.trim(),
        stock: Number($('stock').value),
      },
      'seller',
    );
    show({ sku, name });
    event.target.reset();
    return `${name} is waiting for approval.`;
  });
});
