// Un seul bandeau cookies à la fois (bandeau publicitaire TCF puis bandeau Prix Bas Malin).
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(new URL("../../js/cookie-consent.js", import.meta.url), "utf8");

function page(withTcf, stored) {
  const store = new Map(stored ? [["pm_cookie_consent_v1", JSON.stringify(stored)]] : []);
  const state = { banners: 0, timers: [], listener: null, scripts: 0 };
  const element = tag => ({ tag, setAttribute() {}, addEventListener() {}, appendChild() {}, remove() {} });
  const document = {
    readyState: "complete", createElement: element, getElementById: () => null, querySelector: () => null,
    head: { appendChild(el) { if (el.tag === "script") state.scripts++; } },
    body: { appendChild(el) { if (el.id === "pm-cookie-banner") state.banners++; } },
  };
  const window = {};
  if (withTcf) window.__tcfapi = (cmd, v, cb) => { state.listener = cb; };
  vm.runInNewContext(source, {
    window, document, location: { pathname: "/" }, setTimeout: fn => state.timers.push(fn),
    localStorage: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) },
  });
  state.choice = () => JSON.parse(store.get("pm_cookie_consent_v1") || "null");
  return state;
}

test("sans bandeau publicitaire, le bandeau PM s'affiche tout de suite", () => {
  assert.equal(page(false).banners, 1);
});
test("le bandeau PM attend, même après 5 s, tant que l'autre est ouvert", () => {
  const p = page(true);
  p.listener({ eventStatus: "cmpuishown" }, true);
  p.timers.forEach(fn => fn());
  assert.equal(p.banners, 0);
  p.listener({ eventStatus: "useractioncomplete", purpose: { consents: { 1: true } } }, true);
  assert.equal(p.banners, 1);
  assert.equal(p.choice(), null, "un accord publicitaire ne vaut pas accord de mesure");
  assert.equal(p.scripts, 0);
});
test("un refus total vaut refus de la mesure, sans second bandeau", () => {
  const p = page(true);
  p.listener({ eventStatus: "useractioncomplete", purpose: { consents: { 1: false } } }, true);
  assert.equal(p.banners, 0);
  assert.equal(p.choice().analytics, false);
  assert.equal(p.scripts, 0);
});
test("bandeau publicitaire bloqué : le bandeau PM s'affiche après le délai", () => {
  const p = page(true);
  p.timers.forEach(fn => fn());
  assert.equal(p.banners, 1);
});
test("un choix PM déjà enregistré est conservé", () => {
  const p = page(true, { analytics: true, savedAt: Date.now() });
  assert.equal(p.banners, 0);
  assert.equal(p.choice().analytics, true);
  assert.ok(p.scripts > 0);
});
