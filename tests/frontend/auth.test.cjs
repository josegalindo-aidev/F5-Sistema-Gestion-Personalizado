const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function loadAuth() {
  const values = new Map();
  const listeners = {};
  const location = { replaced: null, replace(path) { this.replaced = path; }, reload() {} };
  const context = {
    sessionStorage: {
      setItem: (key, value) => values.set(key, value),
      getItem: (key) => values.get(key) ?? null,
      removeItem: (key) => values.delete(key),
    },
    document: {
      hidden: false,
      addEventListener: (name, callback) => { listeners[name] = callback; },
      querySelectorAll: () => [],
      getElementById: () => null,
    },
    window: {
      location,
      addEventListener: (name, callback) => { listeners[`window:${name}`] = callback; },
    },
    fetch: async () => { throw new Error('fetch inesperado'); },
    URLSearchParams,
    atob: (value) => Buffer.from(value, 'base64').toString('binary'),
    setTimeout,
    clearTimeout,
    Date,
    console,
  };
  vm.createContext(context);
  vm.runInContext(fs.readFileSync('src/restaurante/web/auth.js', 'utf8'), context);
  return { context, values, location };
}

test('session token can be saved, read and cleared', () => {
  const { context, values } = loadAuth();
  context.saveSession('jwt-example');
  assert.equal(context.getAccessToken(), 'jwt-example');
  assert.equal(values.size, 1);
  context.clearSession();
  assert.equal(context.getAccessToken(), null);
});

test('logout clears token and returns to login page', () => {
  const { context, location } = loadAuth();
  context.saveSession('jwt-example');
  context.logout();
  assert.equal(context.getAccessToken(), null);
  assert.equal(location.replaced, '/web/login.html');
});

test('role redirect sends customer to menu and staff to home', () => {
  const { context, location } = loadAuth();
  context.redirectByRole({ rol: 'cliente' });
  assert.equal(location.replaced, '/web/menus.html');
  context.redirectByRole({ rol: 'empleado' });
  assert.equal(location.replaced, '/web/');
});

test('unknown role clears session and redirects to login', () => {
  const { context, location } = loadAuth();
  context.saveSession('jwt-example');
  context.redirectByRole({ rol: 'invalid' });
  assert.equal(context.getAccessToken(), null);
  assert.equal(location.replaced, '/web/login.html');
});
