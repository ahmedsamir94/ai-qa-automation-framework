import { $, api, attempt as run, element } from './common.js';

const WORDS = {
  en: {
    shop: 'Demo shop',
    products: 'Products',
    search: 'Search',
    none: 'No product matches your search.',
    cart: 'Your cart',
    empty: 'Your cart is empty.',
    coupon: 'Coupon',
    apply: 'Apply',
    subtotal: 'Subtotal',
    discount: 'Discount',
    total: 'Total',
    address: 'Delivery address',
    card: 'Card',
    goodCard: 'Demo card',
    badCard: 'Demo card that is declined',
    pay: 'Pay',
    order: 'Your order',
    number: 'Order number',
    status: 'Status',
    paid: 'Paid',
    refresh: 'Refresh status',
    cancel: 'Cancel order',
    add: 'Add to cart',
    soldOut: 'Sold out',
    quantity: 'Quantity',
    remove: 'Remove',
    added: 'Added to your cart.',
    couponOn: 'Coupon applied.',
    thanks: 'Thank you. Your order is placed.',
    cancelled: 'Your order is cancelled.',
    states: {
      placed: 'Placed',
      picked: 'Ready to ship',
      shipped: 'Shipped',
      delivered: 'Delivered',
      cancelled: 'Cancelled',
    },
  },
  ar: {
    shop: 'متجر تجريبي',
    products: 'المنتجات',
    search: 'بحث',
    none: 'لا يوجد منتج يطابق بحثك.',
    cart: 'سلتك',
    empty: 'سلتك فارغة.',
    coupon: 'كوبون الخصم',
    apply: 'تطبيق',
    subtotal: 'المجموع قبل الخصم',
    discount: 'الخصم',
    total: 'الإجمالي',
    address: 'عنوان التوصيل',
    card: 'البطاقة',
    goodCard: 'بطاقة تجريبية',
    badCard: 'بطاقة تجريبية مرفوضة',
    pay: 'ادفع',
    order: 'طلبك',
    number: 'رقم الطلب',
    status: 'الحالة',
    paid: 'المدفوع',
    refresh: 'تحديث الحالة',
    cancel: 'إلغاء الطلب',
    add: 'أضف إلى السلة',
    soldOut: 'نفدت الكمية',
    quantity: 'الكمية',
    remove: 'حذف',
    added: 'تمت الإضافة إلى سلتك.',
    couponOn: 'تم تطبيق الكوبون.',
    thanks: 'شكرا لك. تم استلام طلبك.',
    cancelled: 'تم إلغاء طلبك.',
    states: {
      placed: 'تم الطلب',
      picked: 'جاهز للشحن',
      shipped: 'تم الشحن',
      delivered: 'تم التوصيل',
      cancelled: 'ملغي',
    },
    // The API explains problems in English and gives each one a code.
    problems: {
      sold_out: 'عذرا، الكمية المتوفرة لا تكفي.',
      bad_quantity: 'اختر عددا صحيحا من 1 إلى 10.',
      no_such_product: 'لم نجد هذا المنتج.',
      coupons_down: 'الكوبونات غير متاحة الآن. يمكنك الشراء بالسعر الكامل.',
      no_such_coupon: 'لا نعرف هذا الكوبون. تأكد من كتابته.',
      coupon_expired: 'انتهت صلاحية هذا الكوبون.',
      coupon_used: 'لقد استخدمت هذا الكوبون من قبل.',
      total_changed: 'انتهت صلاحية الكوبون وتغير الإجمالي. راجعه ثم ادفع مرة أخرى.',
      empty_cart: 'سلتك فارغة.',
      no_address: 'اكتب عنوان التوصيل.',
      payment_down: 'الدفع غير متاح الآن. سلتك محفوظة، حاول مرة أخرى بعد دقائق.',
      card_declined: 'تم رفض البطاقة. جرب بطاقة أخرى.',
      no_such_order: 'لم نجد هذا الطلب.',
      already_cancelled: 'هذا الطلب ملغي بالفعل.',
      already_shipped: 'تم شحن هذا الطلب، لذلك لا يمكن إلغاؤه.',
    },
  },
};

let language = localStorage.getItem('language') ?? 'en';
let requestKey = crypto.randomUUID();
let order = null;

const words = () => WORDS[language];
const nameOf = (item) => item[`name_${language}`];
const sar = (amount) => `${amount} SAR`;
const inLanguage = (code, english) => words().problems?.[code] ?? english;
const attempt = (action) => run(action, (problem) => inLanguage(problem.code, problem.message));

function translate() {
  document.documentElement.lang = language;
  document.documentElement.dir = language === 'ar' ? 'rtl' : 'ltr';
  document.title = words().shop;
  for (const node of document.querySelectorAll('[data-text]'))
    node.textContent = words()[node.dataset.text];
  $('language').textContent = language === 'ar' ? 'English' : 'العربية';
  $('language').lang = language === 'ar' ? 'en' : 'ar';
}

function quantityBox(id, item, value) {
  const label = element('label', words().quantity, { htmlFor: id });
  label.style.fontWeight = 'normal';
  const box = element('input', undefined, { id, type: 'number', min: 1, max: 10, value });
  // Screen readers also hear which product the box belongs to.
  box.setAttribute('aria-label', `${words().quantity}: ${nameOf(item)}`);
  return [label, box];
}

let lastSearch = 0;

async function showProducts() {
  const search = ++lastSearch;
  const products = await api(
    'GET',
    `/api/products?search=${encodeURIComponent($('search').value)}`,
  );
  // A slow answer to an older search must not replace the newer one.
  if (search !== lastSearch) return;
  $('none').hidden = products.length > 0;
  // Products that stay keep their place on the page. A new box could lose what is being typed.
  const shown = new Map([...$('products').children].map((item) => [item.dataset.sku, item]));
  const items = products.map((product) => {
    const item = shown.get(product.sku) ?? productItem(product.sku);
    showProduct(item, product);
    return item;
  });
  for (const item of shown.values()) if (!items.includes(item)) item.remove();
  items.forEach((item, place) => {
    const there = $('products').children[place];
    if (there !== item) $('products').insertBefore(item, there ?? null);
  });
}

function productItem(sku) {
  const item = element('li');
  item.dataset.sku = sku;
  const id = `quantity-${sku}`;
  const box = element('input', undefined, { id, type: 'number', min: 1, max: 10, value: 1 });
  const label = element('label', undefined, { htmlFor: id });
  label.style.fontWeight = 'normal';
  const button = element('button', undefined, { type: 'button' });
  button.addEventListener('click', () =>
    attempt(async () => {
      showCart(await api('PUT', `/api/cart/lines/${sku}`, { quantity: Number(box.value) }));
      return words().added;
    }),
  );
  const row = element('div', undefined, { className: 'row' });
  row.append(element('span', undefined, { className: 'price' }), label, box, button);
  item.append(element('h3'), row);
  return item;
}

function showProduct(item, product) {
  const [label, box, button] = ['label', 'input', 'button'].map((tag) => item.querySelector(tag));
  item.querySelector('h3').textContent = nameOf(product);
  item.querySelector('.price').textContent = sar(product.price);
  label.textContent = words().quantity;
  box.setAttribute('aria-label', `${words().quantity}: ${nameOf(product)}`);
  button.disabled = product.sold_out;
  button.textContent = product.sold_out ? words().soldOut : words().add;
  button.setAttribute('aria-label', `${button.textContent}: ${nameOf(product)}`);
}

function showCart(cart) {
  $('empty').hidden = cart.lines.length > 0;
  $('cart').hidden = cart.lines.length === 0;
  $('lines').replaceChildren(
    ...cart.lines.map((line) => {
      const item = element('li');
      const [label, box] = quantityBox(`line-${line.sku}`, line, line.quantity);
      box.addEventListener('change', () =>
        attempt(async () =>
          showCart(
            await api('PUT', `/api/cart/lines/${line.sku}`, { quantity: Number(box.value) }),
          ),
        ),
      );
      const remove = element('button', words().remove, { type: 'button', className: 'plain' });
      remove.setAttribute('aria-label', `${words().remove}: ${nameOf(line)}`);
      remove.addEventListener('click', () =>
        attempt(async () => showCart(await api('DELETE', `/api/cart/lines/${line.sku}`))),
      );
      const row = element('div', undefined, { className: 'row' });
      row.append(label, box, element('span', sar(line.total), { className: 'price' }), remove);
      item.append(element('h3', nameOf(line)), row);
      return item;
    }),
  );
  $('notice').hidden = !cart.notice;
  $('notice').textContent = inLanguage(cart.notice_code, cart.notice);
  $('subtotal').textContent = sar(cart.subtotal);
  $('discount').textContent = sar(cart.discount);
  $('total').textContent = sar(cart.total);
}

function showOrder() {
  $('order').hidden = !order;
  if (!order) return;
  $('order-number').textContent = order.id;
  $('order-status').textContent = words().states[order.status];
  $('order-total').textContent = sar(order.total);
}

async function showAll() {
  translate();
  showOrder();
  await showProducts();
  showCart(await api('GET', '/api/cart'));
}

$('language').addEventListener('click', () => {
  language = language === 'ar' ? 'en' : 'ar';
  localStorage.setItem('language', language);
  attempt(showAll);
});

$('search').addEventListener('input', () => attempt(showProducts));

$('coupon-form').addEventListener('submit', (event) => {
  event.preventDefault();
  attempt(async () => {
    showCart(await api('POST', '/api/cart/coupon', { code: $('coupon').value.trim() }));
    return words().couponOn;
  });
});

$('checkout').addEventListener('submit', (event) => {
  event.preventDefault();
  $('pay').disabled = true;
  attempt(async () => {
    try {
      order = await api('POST', '/api/checkout', {
        card: $('card').value,
        address: $('address').value,
        request_key: requestKey,
      });
      requestKey = crypto.randomUUID();
    } catch (problem) {
      showCart(await api('GET', '/api/cart'));
      throw problem;
    } finally {
      $('pay').disabled = false;
    }
    localStorage.setItem('order', order.id);
    await showAll();
    return words().thanks;
  });
});

$('refresh').addEventListener('click', () =>
  attempt(async () => {
    order = await api('GET', `/api/orders/${order.id}`);
    showOrder();
  }),
);

$('cancel').addEventListener('click', () =>
  attempt(async () => {
    order = await api('POST', `/api/orders/${order.id}/cancel`);
    await showAll();
    return words().cancelled;
  }),
);

attempt(async () => {
  const kept = localStorage.getItem('order');
  if (kept) order = await api('GET', `/api/orders/${kept}`).catch(() => null);
  await showAll();
});
