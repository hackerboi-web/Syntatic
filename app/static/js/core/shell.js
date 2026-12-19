/** Site chrome: drawer, accordions, command palette, reveal, copy buttons, prefetch, service worker. */
import { $, $$, h, esc, icon, readJSON, debounce } from "./dom.js";
import { copyText, flashLabel } from "./ui.js";

const DESKTOP = matchMedia("(min-width: 1024px)");

function initDrawer() {
  const side = $("#sidebar"), scrim = $("#scrim"), open = $("#menu-btn"), close = $("#side-close");
  if (!side) return;
  const set = (on) => {
    side.classList.toggle("open", on); scrim.classList.toggle("on", on);
    open.setAttribute("aria-expanded", String(on));
    document.documentElement.style.overflow = on ? "hidden" : "";
    if (on) close.focus(); else if (!DESKTOP.matches) open.focus({ preventScroll: true });
  };
  open.addEventListener("click", () => set(true));
  close.addEventListener("click", () => set(false));
  scrim.addEventListener("click", () => set(false));
  side.addEventListener("click", (e) => { if (e.target.closest("a[href]") && !DESKTOP.matches) set(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && side.classList.contains("open")) set(false); });
  DESKTOP.addEventListener("change", () => { side.classList.remove("open"); scrim.classList.remove("on"); document.documentElement.style.overflow = ""; });
  $("a[aria-current=page]", side)?.scrollIntoView({ block: "center" });

  $$(".nav-group > button", side).forEach((b) => b.addEventListener("click", () => {
    const g = b.parentElement, on = !g.classList.contains("open");
    g.classList.toggle("open", on); b.setAttribute("aria-expanded", String(on));
  }));
}

function initAccordions() {
  $$("[data-acc] .acc-item > button").forEach((b) => b.addEventListener("click", () => {
    const item = b.parentElement, on = !item.classList.contains("open");
    item.classList.toggle("open", on); b.setAttribute("aria-expanded", String(on));
  }));
}

function initPalette() {
  const nav = readJSON("data-nav", []);
  const items = [{ label: "Home", group: "Syntatic", url: "/", ic: "home" },
    ...nav.flatMap((g) => g.links.map(([label, url, ic]) => ({ label, group: g.label, url, ic })))];
  const apple = /Mac|iPhone|iPad/.test(navigator.platform);
  const kbd = $(".search-btn kbd"); if (kbd) kbd.textContent = apple ? "Cmd K" : "Ctrl K";
  let wrap = null;

  function open() {
    if (wrap) return;
    const previous = document.activeElement;
    const input = h("input", { type: "search", placeholder: "Search pages", "aria-label": "Search pages", autocomplete: "off", role: "combobox", "aria-expanded": "true", "aria-controls": "pal-list" });
    const list = h("ul", { id: "pal-list", role: "listbox" });
    wrap = h("div", { class: "modal-wrap palette-wrap", role: "presentation" }, h("div", { class: "palette", role: "dialog", "aria-modal": "true", "aria-label": "Search pages" }, input, list));
    let shown = [], sel = 0;
    const draw = () => {
      const q = input.value.trim().toLowerCase();
      shown = items.filter((it) => !q || `${it.label} ${it.group}`.toLowerCase().includes(q)).slice(0, 12);
      sel = Math.min(sel, Math.max(0, shown.length - 1));
      list.innerHTML = shown.length ? shown.map((it, i) => `<li role="presentation"><a role="option" id="pal-${i}" href="${esc(it.url)}" aria-selected="${i === sel}">${icon(it.ic)}${esc(it.label)}<small>${esc(it.group)}</small></a></li>`).join("") : `<li class="empty">Nothing matches "${esc(input.value)}"</li>`;
      input.setAttribute("aria-activedescendant", shown.length ? `pal-${sel}` : "");
      $("[aria-selected=true]", list)?.scrollIntoView({ block: "nearest" });
    };
    const close = () => { document.removeEventListener("keydown", onKey, true); wrap.classList.add("closing"); const w = wrap; wrap = null; setTimeout(() => w.remove(), 140); previous?.focus?.(); };
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(sel + 1, shown.length - 1); draw(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(sel - 1, 0); draw(); }
      else if (e.key === "Enter" && shown[sel]) { e.preventDefault(); location.href = shown[sel].url; }
    };
    input.addEventListener("input", () => { sel = 0; draw(); });
    wrap.addEventListener("pointerdown", (e) => { if (e.target === wrap) close(); });
    list.addEventListener("click", () => setTimeout(() => wrap && close(), 0));
    document.addEventListener("keydown", onKey, true);
    document.body.append(wrap); draw(); input.focus();
  }
  $("#palette-btn")?.addEventListener("click", open);
  document.addEventListener("keydown", (e) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if ((e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !typing)) { e.preventDefault(); open(); }
  });
}

function initReveal() {
  const els = $$("[data-reveal]");
  if (!els.length) return;
  if (!("IntersectionObserver" in window)) return els.forEach((e) => e.classList.add("in"));
  const io = new IntersectionObserver((entries) => entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
  els.forEach((e) => io.observe(e));
  setTimeout(() => els.forEach((e) => e.classList.add("in")), 2500); // never leave content hidden
}

function initClicks() {
  document.addEventListener("click", async (e) => {
    const code = e.target.closest("[data-copy-code]");
    const target = e.target.closest("[data-copy-target]");
    const reload = e.target.closest("[data-reload]");
    if (reload) location.reload();
    if (code || target) {
      const btn = code || target;
      const src = code ? btn.closest(".code")?.querySelector("pre") : document.getElementById(btn.dataset.copyTarget);
      if (src && await copyText(src.textContent)) flashLabel(btn);
    }
  });
}

/** Warm the next page on hover or touch for near-instant navigation. */
function initPrefetch() {
  const seen = new Set();
  const warm = (e) => {
    const a = e.target.closest?.("a[href^='/']"); if (!a || a.target || seen.has(a.pathname) || a.pathname === location.pathname) return;
    seen.add(a.pathname); document.head.append(h("link", { rel: "prefetch", href: a.pathname }));
  };
  document.addEventListener("pointerover", debounce(warm, 60), { passive: true });
  document.addEventListener("touchstart", warm, { passive: true });
}

function initServiceWorker() {
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
  }
}

export function initShell() { initDrawer(); initAccordions(); initPalette(); initReveal(); initClicks(); initPrefetch(); initServiceWorker(); }
