// Shared by the three pages: signing in, calling the API, messages and the language.

export const $ = (id) => document.getElementById(id);

export async function api(method, address, body, role = 'customer', retry = true) {
  const pass = await token(role);
  const answer = await fetch(address, {
    method,
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${pass}` },
    body: body ? JSON.stringify(body) : undefined,
  });
  const content = await answer.json();
  if (content.error === 'sign_in' && retry) {
    // The shop starts empty every time, so a token from an earlier start is no longer known.
    if (localStorage.getItem(`token-${role}`) === pass) localStorage.removeItem(`token-${role}`);
    return api(method, address, body, role, false);
  }
  if (!answer.ok) throw Object.assign(new Error(content.message), { code: content.error });
  return content;
}

async function token(role) {
  const kept = localStorage.getItem(`token-${role}`);
  if (kept) return kept;
  const answer = await fetch('/api/login', {
    method: 'POST',
    body: JSON.stringify({ name: 'Guest', role }),
  });
  const person = await answer.json();
  localStorage.setItem(`token-${role}`, person.token);
  return person.token;
}

export function say(text, bad = false) {
  $('message').className = bad ? 'bad' : '';
  $('message').textContent = text;
}

// Run an action and show its message, or the reason it was refused.
export async function attempt(action, explain = (problem) => problem.message) {
  try {
    say((await action()) ?? '');
  } catch (problem) {
    say(explain(problem), true);
  }
}

export function element(tag, text, options = {}) {
  const node = Object.assign(document.createElement(tag), options);
  if (text !== undefined) node.textContent = text;
  return node;
}
