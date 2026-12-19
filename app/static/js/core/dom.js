/** Tiny DOM helpers shared by every module. */
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ESC[c]);

const SPRITE = document.querySelector('meta[name="icons"]')?.content || "/static/img/icons.svg";
/** Inline SVG icon markup from the sprite. */
export const icon = (name, cls = "") => `<svg class="i ${cls}" aria-hidden="true" focusable="false"><use href="${SPRITE}#${name}"/></svg>`;

export function readJSON(id, fallback = null) {
  try { return JSON.parse(document.getElementById(id)?.textContent ?? ""); } catch { return fallback; }
}

export function debounce(fn, ms = 150) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

export const wait = (ms) => new Promise((r) => setTimeout(r, ms));
export const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export const isFinePointer = () => matchMedia("(hover: hover) and (pointer: fine)").matches;

/** Build an element: h("button", {class: "btn", onclick: fn}, "Label"). */
export function h(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
    else if (k === "html") node.innerHTML = v;
    else if (k === "class") node.className = v;
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null) node.append(kid.nodeType ? kid : document.createTextNode(kid));
  return node;
}

export function formatTime(s) {
  if (!isFinite(s)) return "0:00";
  return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
}
