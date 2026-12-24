// The same journey as levels.py, written for k6:
//   k6 run -e SHOP_URL=http://127.0.0.1:8080 suites/load/shop.k6.js
import http from 'k6/http';
import { check } from 'k6';

const URL = __ENV.SHOP_URL || 'http://127.0.0.1:8080';
const HOLD = __ENV.HOLD || '5s';

export const options = {
  stages: [1, 5, 10, 20, 40].flatMap((users) => [
    { duration: '1s', target: users },
    { duration: HOLD, target: users },
  ]),
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    checks: ['rate>0.99'],
  },
};

const send = (method, path, body, token) =>
  http.request(method, `${URL}${path}`, JSON.stringify(body || {}), {
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token || ''}` },
    tags: { name: path.split('?')[0].replace(/SKU-\w+/, 'SKU') },
  });

const signIn = (role) => send('POST', '/api/login', { name: `k6 ${role}`, role }).json('token');

// Fresh data for every run: 50 products nobody else uses, with enough stock for all levels.
export function setup() {
  const [seller, reviewer] = [signIn('seller'), signIn('reviewer')];
  return Array.from({ length: 50 }, (_, number) => {
    const name = `k6 cup number ${number} `;
    const product = { name_en: name, name_ar: 'كوب', price: '25.00', stock: 10000000 };
    const sku = send('POST', '/api/seller/products', product, seller).json('sku');
    send('POST', `/api/review/products/${sku}/approve`, {}, reviewer);
    return { sku, name };
  });
}

let token;

export default function (products) {
  const product = products[Math.floor(Math.random() * products.length)];
  token = token || signIn('customer');
  const found = http.get(`${URL}/api/products?search=${encodeURIComponent(product.name.trim())}`, {
    tags: { name: '/api/products' },
  });
  check(found, {
    'the product is found': (answer) => answer.json().some((one) => one.sku === product.sku),
  });
  const cart = send('PUT', `/api/cart/lines/${product.sku}`, { quantity: 2 }, token);
  check(cart, { 'the total is right': (answer) => answer.json('total') === '50.00' });
  const pay = { card: 'demo-card-ok', address: '12 Demo Street', request_key: `${__VU}-${__ITER}` };
  const order = send('POST', '/api/checkout', pay, token);
  check(order, { 'the order is placed': (answer) => answer.json('status') === 'placed' });
}
