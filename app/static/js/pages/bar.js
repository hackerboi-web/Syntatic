/** Shems Bar public page: rotating picks, menu, cart, ordering and live order tracking. */
import { $, $$, esc, icon, readJSON } from "../core/dom.js";
import { getJSON, postJSON, ApiError } from "../core/api.js";
import { toast, busy } from "../core/ui.js";

const money = (p) => `£${(p / 100).toFixed(2)}`;
const KEY = "shems-bar-order";
const MAX = 10;

export default function init() {
  let data = readJSON("data-bar");
  const cart = new Map();            // item id -> qty
  let tracking = localStorage.getItem(KEY);
  let order = null;                  // last fetched tracker state
  let placing = false;

  const el = { body: $("#bar-body"), veil: $("#veil"), picks: $("#picks"), row: $("#picks-row"), note: $("#picks-note"),
    menu: $("#menu"), cart: $("#cart"), fab: $("#cart-fab") };

  const item = (id) => data.items.find((i) => i.id === id);
  const cap = (i) => Math.min(MAX, i.left ?? MAX);
  const total = () => [...cart].reduce((s, [id, q]) => s + (item(id)?.price || 0) * q, 0);
  const count = () => [...cart.values()].reduce((a, b) => a + b, 0);

  /* ---------- rendering ---------- */
  function stepper(i) {
    const q = cart.get(i.id) || 0, out = i.state === "out";
    if (!q) return `<button class="btn btn-ghost btn-sm add" data-add="${i.id}" type="button" ${out || !data.open ? "disabled" : ""}>${out ? "Out" : `${icon("plus", "i-sm")}Add`}</button>`;
    return `<div class="step" role="group" aria-label="${esc(i.name)} quantity"><button type="button" data-dec="${i.id}" aria-label="Remove one ${esc(i.name)}" ${data.open ? "" : "disabled"}>${icon("minus", "i-sm")}</button><output aria-live="polite">${q}</output><button type="button" data-inc="${i.id}" aria-label="Add one ${esc(i.name)}" ${q >= cap(i) || !data.open ? "disabled" : ""}>${icon("plus", "i-sm")}</button></div>`;
  }
  const chip = (i) => i.state === "out" ? `<span class="chip bad">Out of stock</span>` : i.state === "low" ? `<span class="chip gold">Only ${i.left} left</span>` : "";

  function renderPicks() {
    const ids = data.picks.ids.filter((id) => item(id));
    el.picks.hidden = !ids.length;
    if (!ids.length) return;
    const at = new Date(data.picks.rotates_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    el.note.textContent = `Fresh picks at ${at}`;
    const key = ids.join(",");
    if (el.row.dataset.key === key) { $$("[data-pick]", el.row).forEach((c) => { c.querySelector(".pick-act").innerHTML = stepper(item(+c.dataset.pick)); }); return; }
    el.row.dataset.key = key;
    el.row.innerHTML = ids.map((id, n) => { const i = item(id); return `<article class="pick" data-pick="${id}" style="--i:${n}"><div><h3>${esc(i.name)}</h3><p>${esc(i.description)}</p></div><div class="pick-foot"><strong>${money(i.price)}</strong><span class="pick-act">${stepper(i)}</span></div></article>`; }).join("");
  }

  function renderMenu() {
    const groups = data.categories.map((c) => [c, data.items.filter((i) => i.category === c)]).filter(([, l]) => l.length);
    el.menu.innerHTML = groups.length ? groups.map(([c, list]) => `<section class="cat" aria-labelledby="c-${esc(c)}"><h2 id="c-${esc(c)}">${esc(c)}</h2>${list.map((i) => `<div class="drink${i.state === "out" ? " out" : ""}" data-row="${i.id}"><div class="drink-main"><h3>${esc(i.name)}</h3><p>${esc(i.description)}</p>${chip(i)}</div><div class="drink-side"><strong>${money(i.price)}</strong><span class="row-act">${stepper(i)}</span></div></div>`).join("")}</section>`).join("")
      : `<div class="empty">${icon("wine", "i-lg")}<p>The menu is empty right now.</p></div>`;
  }

  let sig = "";
  function renderCart() {
    const next = JSON.stringify([tracking && order, [...cart], data.open, data.pay_methods]);
    if (next === sig) return;            // nothing changed: leave the form (and typing) alone
    sig = next;
    const keep = Object.fromEntries($$("#order-form [name]").map((f) => [f.name, f.value]));
    if (tracking && order) return renderTracker();
    const lines = [...cart].map(([id, q]) => ({ i: item(id), q })).filter((l) => l.i);
    el.cart.innerHTML = `<h2 id="cart-title">Your order</h2>` + (lines.length ? `
      <ul class="cart-lines">${lines.map(({ i, q }) => `<li><span>${q} x ${esc(i.name)}</span><span>${money(i.price * q)}</span></li>`).join("")}</ul>
      <p class="cart-total"><span>Total</span><strong>${money(total())}</strong></p>
      <form id="order-form" class="stack">
        <div class="field"><label for="o-name">Your name</label><input id="o-name" name="name" required maxlength="40" autocomplete="given-name" value="${esc(localStorage.getItem("shems-bar-name") || "")}"></div>
        <div class="field"><label for="o-pay">How will you pay?</label><select id="o-pay" name="pay">${data.pay_methods.map((m) => `<option>${esc(m)}</option>`).join("")}</select></div>
        <div class="field"><label for="o-note">Note <span class="faint">(optional)</span></label><input id="o-note" name="note" maxlength="200" placeholder="Where you are sitting, no ice..."></div>
        <button class="btn btn-primary btn-lg" type="submit" ${data.open ? "" : "disabled"}>Place order</button>
      </form>` : `<p class="muted">Nothing added yet. Pick something from the menu.</p>`);
    for (const [k, v] of Object.entries(keep)) { const f = $(`#order-form [name=${k}]`); if (f && v) f.value = v; }
    const n = count();
    el.fab.hidden = !n || !data.open;
    el.fab.innerHTML = `${icon("cart")}View order · ${n} · ${money(total())}`;
  }

  const STEPS = [["new", "Received"], ["preparing", "Being made"], ["served", "Served"]];
  function renderTracker() {
    const o = order, idx = STEPS.findIndex(([k]) => k === o.status), cancelled = o.status === "cancelled";
    el.cart.innerHTML = `<h2 id="cart-title">Order #${o.id}</h2>
      <ol class="track${cancelled ? " off" : ""}">${STEPS.map(([k, l], n) => `<li class="${!cancelled && n <= idx ? "done" : ""}${!cancelled && n === idx ? " now" : ""}">${l}</li>`).join("")}</ol>
      ${cancelled ? `<p class="chip bad">Cancelled</p>` : ""}
      <ul class="cart-lines">${o.items.map((l) => `<li><span>${l.qty} x ${esc(l.name)}</span><span>${money(l.price * l.qty)}</span></li>`).join("")}</ul>
      <p class="cart-total"><span>Total</span><strong>${money(o.total)}</strong></p>
      <p class="muted">${o.paid ? `Paid. Thank you.` : `Payment: ${esc(o.pay_method)}.`} ${!o.paid && data.pay_note ? esc(data.pay_note) : ""}</p>
      <button class="btn btn-ghost" id="new-order" type="button" ${data.open ? "" : "disabled"}>Order something else</button>`;
    el.fab.hidden = true;
  }

  function renderOpen() {
    el.veil.classList.toggle("on", !data.open);
    el.body.toggleAttribute("inert", !data.open);
    el.body.setAttribute("aria-hidden", String(!data.open));
  }
  function renderAll() { renderOpen(); renderPicks(); renderMenu(); renderCart(); }

  /* ---------- cart actions ---------- */
  function change(id, delta) {
    const i = item(id); if (!i) return;
    const q = Math.max(0, Math.min(cap(i), (cart.get(id) || 0) + delta));
    q ? cart.set(id, q) : cart.delete(id);
    renderPicks(); renderMenu(); renderCart();
  }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("button"); if (!t || !el.body.contains(t)) return;
    if (t.dataset.add) change(+t.dataset.add, 1);
    else if (t.dataset.inc) change(+t.dataset.inc, 1);
    else if (t.dataset.dec) change(+t.dataset.dec, -1);
    else if (t.id === "cart-fab") el.cart.scrollIntoView({ behavior: "smooth", block: "start" });
    else if (t.id === "new-order") { localStorage.removeItem(KEY); tracking = null; order = null; renderCart(); }
  });

  el.cart.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (placing) return;
    const f = e.target, btn = f.querySelector("[type=submit]");
    placing = true; busy(btn, true, "Placing");
    try {
      localStorage.setItem("shems-bar-name", f.name.value);
      const res = await (await postJSON("/api/bar/order", { name: f.name.value, pay: f.pay.value, note: f.note.value, items: [...cart].map(([id, qty]) => ({ id, qty })) })).json();
      cart.clear(); tracking = res.token; localStorage.setItem(KEY, tracking);
      toast("Order placed. We are on it.", "ok");
      await refresh(); await track();
    } catch (err) {
      toast(err instanceof ApiError ? err.message : "Could not place the order.", "err");
      await refresh();
    } finally { placing = false; busy(btn, false); }
  });

  /* ---------- live data ---------- */
  async function refresh() {
    try {
      data = await getJSON("/api/bar/menu");
      for (const [id, q] of [...cart]) { const i = item(id); if (!i || i.state === "out") cart.delete(id); else if (q > cap(i)) cart.set(id, cap(i)); }
      if (!placing) renderAll();
    } catch { /* keep what we have */ }
  }
  async function track() {
    if (!tracking) return;
    try { order = await getJSON(`/api/bar/order/${tracking}`); renderCart(); }
    catch (err) { if (err.status === 404) { localStorage.removeItem(KEY); tracking = null; order = null; renderCart(); } }
  }
  const live = () => !["served", "cancelled"].includes(order?.status);
  setInterval(() => { if (document.hidden) return; refresh(); if (tracking && live()) track(); }, 12000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { refresh(); track(); } });

  renderAll();
  track();
}
