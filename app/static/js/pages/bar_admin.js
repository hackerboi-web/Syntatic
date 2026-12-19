/** Shems Bar admin: open switch, live orders and menu/stock editing. */
import { $, $$, esc, icon, readJSON } from "../core/dom.js";
import { getJSON, postJSON, ApiError } from "../core/api.js";
import { toast, busy, confirmDialog } from "../core/ui.js";

const money = (p) => `£${(p / 100).toFixed(2)}`;
const time = (t) => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const fail = (err) => toast(err instanceof ApiError ? err.message : "Something went wrong.", "err");

export default function init() {
  const login = $("#login-form");
  if (login) {
    login.addEventListener("submit", async (e) => {
      e.preventDefault(); const btn = login.querySelector("[type=submit]"); busy(btn, true, "Signing in");
      try { await postJSON("/api/bar/admin/login", { password: login.password.value }); location.reload(); }
      catch (err) { fail(err); busy(btn, false); login.password.select(); }
    });
    return;
  }
  const { categories } = readJSON("data-admin");
  let state = null, tab = "orders";
  const sw = $("#open-switch");

  async function load() {
    try { state = await getJSON("/api/bar/admin/state"); render(); }
    catch (err) { if (err.status === 401) location.reload(); }
  }

  const NEXT = { new: ["preparing", "Start making"], preparing: ["served", "Mark served"] };
  function orderCard(o) {
    const live = o.status === "new" || o.status === "preparing";
    return `<article class="panel order ${o.status}" data-order="${o.id}">
      <header><h3>#${o.id} · ${esc(o.name)}</h3><span class="chip ${o.status === "new" ? "gold" : o.status === "cancelled" ? "bad" : o.status === "served" ? "ok" : ""}">${o.status}</span></header>
      <p class="muted">${time(o.created)} · ${esc(o.pay_method)} · ${money(o.total)}</p>
      <ul class="cart-lines">${o.items.map((l) => `<li><span>${l.qty} x ${esc(l.name)}</span></li>`).join("")}</ul>
      ${o.note ? `<p class="note">${esc(o.note)}</p>` : ""}
      <div class="cluster">
        ${NEXT[o.status] ? `<button class="btn btn-primary btn-sm" data-act="status" data-to="${NEXT[o.status][0]}" type="button">${NEXT[o.status][1]}</button>` : ""}
        ${o.status !== "cancelled" ? `<label class="switch"><input type="checkbox" data-act="paid" ${o.paid ? "checked" : ""}> Paid</label>` : ""}
        ${live ? `<button class="btn btn-ghost btn-sm" data-act="status" data-to="cancelled" type="button">Cancel</button>` : ""}
      </div></article>`;
  }

  function itemForm(i) {
    const n = i || { id: "", name: "", category: categories[0], description: "", price: 0, stock: null, active: 1, pinned: 0 };
    return `<form class="panel item-form${i ? "" : " new"}" data-id="${n.id}">
      <div class="row"><div class="field"><label>Name</label><input name="name" required maxlength="60" value="${esc(n.name)}"></div>
      <div class="field"><label>Category</label><select name="category">${categories.map((c) => `<option ${c === n.category ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div></div>
      <div class="field"><label>Description</label><input name="description" maxlength="140" value="${esc(n.description)}"></div>
      <div class="row"><div class="field"><label>Price (£)</label><input name="price" type="number" step="0.01" min="0" required inputmode="decimal" value="${(n.price / 100).toFixed(2)}"></div>
      <div class="field"><label>In stock <span class="faint">(empty = unlimited)</span></label><input name="stock" type="number" min="0" inputmode="numeric" value="${n.stock ?? ""}"></div></div>
      <div class="cluster"><label class="switch"><input type="checkbox" name="active" ${n.active ? "checked" : ""}> On the menu</label>
      <label class="switch"><input type="checkbox" name="pinned" ${n.pinned ? "checked" : ""}> Always recommend</label></div>
      <div class="cluster"><button class="btn btn-primary btn-sm" type="submit">${i ? "Save" : `${icon("plus", "i-sm")}Add item`}</button>
      ${i ? `<button class="btn btn-ghost btn-sm" data-act="delete" type="button">${icon("trash", "i-sm")}Delete</button>` : ""}</div></form>`;
  }

  let sig = "";
  function render() {
    sw.checked = state.open; $("#open-label").textContent = state.open ? "Open" : "Closed";
    const names = state.picks.ids.map((id) => state.items.find((i) => i.id === id)?.name).filter(Boolean);
    $("#picks-now").textContent = names.length ? `Picks now: ${names.join(", ")}. Next change at ${time(state.picks.rotates_at)}.` : "No picks yet. Add items with stock.";
    const active = state.orders.filter((o) => o.status === "new" || o.status === "preparing");
    $("#orders-count").textContent = active.length;
    const next = JSON.stringify([state.orders, tab === "menu" ? 0 : 1]);
    if (tab === "orders" && next !== sig) {
      sig = next;
      const sorted = [...active.reverse(), ...state.orders.filter((o) => !active.includes(o))];
      $("#orders").innerHTML = sorted.length ? sorted.map(orderCard).join("") : `<div class="empty">${icon("clock", "i-lg")}<p>No orders yet. They appear here as they come in.</p></div>`;
    }
  }
  function renderMenu() {
    $("#menu-admin").innerHTML = itemForm(null) + state.items.map(itemForm).join("");
  }

  function setTab(t) {
    tab = t; sig = "";
    for (const k of ["orders", "menu"]) { $(`#pane-${k}`).hidden = k !== t; const b = $(`#tab-${k}`); b.classList.toggle("on", k === t); b.setAttribute("aria-selected", String(k === t)); }
    if (t === "menu") renderMenu(); else render();
  }
  $("#tab-orders").addEventListener("click", () => setTab("orders"));
  $("#tab-menu").addEventListener("click", () => { load().then(() => setTab("menu")); });

  sw.addEventListener("change", async () => {
    try { await postJSON("/api/bar/admin/open", { open: sw.checked }); toast(sw.checked ? "The bar is open." : "The bar is closed.", "ok"); await load(); }
    catch (err) { sw.checked = !sw.checked; fail(err); }
  });
  $("#logout").addEventListener("click", async () => { await postJSON("/api/bar/admin/logout", {}); location.reload(); });

  $("#orders").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-act=status]"); if (!b) return;
    const id = +b.closest("[data-order]").dataset.order;
    if (b.dataset.to === "cancelled" && !(await confirmDialog({ title: "Cancel this order?", body: "The stock goes back on the shelf.", confirm: "Cancel order", danger: true }))) return;
    try { await postJSON("/api/bar/admin/order", { id, status: b.dataset.to }); await load(); } catch (err) { fail(err); }
  });
  $("#orders").addEventListener("change", async (e) => {
    if (e.target.dataset.act !== "paid") return;
    try { await postJSON("/api/bar/admin/order", { id: +e.target.closest("[data-order]").dataset.order, paid: e.target.checked }); await load(); } catch (err) { fail(err); }
  });

  $("#menu-admin").addEventListener("submit", async (e) => {
    e.preventDefault(); const f = e.target, btn = f.querySelector("[type=submit]"); busy(btn, true, "Saving");
    try {
      await postJSON("/api/bar/admin/item", { id: f.dataset.id || null, name: f.name.value, category: f.category.value, description: f.description.value,
        price: f.price.value, stock: f.stock.value, active: f.active.checked, pinned: f.pinned.checked });
      toast(f.dataset.id ? "Saved." : "Item added.", "ok"); await load(); renderMenu();
    } catch (err) { fail(err); busy(btn, false); }
  });
  $("#menu-admin").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-act=delete]"); if (!b) return;
    const f = b.closest("form");
    if (!(await confirmDialog({ title: `Delete ${f.name.value}?`, body: "Past orders keep their record. To hide it for now, switch off On the menu instead.", confirm: "Delete", danger: true }))) return;
    try { await postJSON("/api/bar/admin/item/delete", { id: +f.dataset.id }); await load(); renderMenu(); } catch (err) { fail(err); }
  });

  setInterval(() => { if (!document.hidden && tab === "orders") load(); }, 6000);
  load();
}
