import { $, api, attempt, element } from './common.js';

const call = (method, address, body) =>
  api(method, `/api/warehouse/orders${address}`, body, 'warehouse');

function action(text, run, plain = false) {
  const button = element('button', text, { type: 'button', className: plain ? 'plain' : '' });
  button.addEventListener('click', () =>
    attempt(async () => {
      await run();
      await show();
    }),
  );
  return button;
}

function card(job) {
  const section = element('section');
  section.setAttribute('aria-label', `Order ${job.order}`);
  const head = element('div', undefined, { className: 'row' });
  head.append(element('h2', job.order), element('strong', job.status));
  const lines = element('ul');
  for (const line of job.lines) {
    const row = element('div', undefined, { className: 'row' });
    row.append(element('span', `${line.quantity} x ${line.sku}`));
    row.append(
      line.picked
        ? element('span', 'Picked')
        : action(
            `Pick ${line.sku}`,
            () => call('POST', `/${job.order}/pick`, { sku: line.sku }),
            true,
          ),
    );
    const item = element('li');
    item.append(row);
    lines.append(item);
  }
  section.append(head, lines);
  if (['placed', 'picked'].includes(job.status)) {
    section.append(action('Ship order', () => call('POST', `/${job.order}/ship`)));
  }
  if (job.status === 'shipped') {
    section.append(action('Mark as delivered', () => call('POST', `/${job.order}/deliver`)));
  }
  return section;
}

async function show() {
  const jobs = await call('GET', '');
  $('none').hidden = jobs.length > 0;
  $('jobs').replaceChildren(...jobs.map(card));
}

$('reload').addEventListener('click', () => attempt(show));
attempt(show);
