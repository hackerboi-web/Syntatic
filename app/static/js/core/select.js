/** Accessible custom select. On touch phones the menu becomes a bottom sheet (see shell.css). */
import { h, esc, icon } from "./dom.js";

let uid = 0;

/**
 * mountSelect(host, { options: [{value,label,sub?,disabled?}], value, onChange, ariaLabel, up })
 * Returns { get, set, setOptions }.
 */
export function mountSelect(host, { options = [], value, onChange, ariaLabel = "Choose", up = false } = {}) {
  const id = `dd${++uid}`;
  let opts = options, current = value ?? opts.find((o) => !o.disabled)?.value, active = -1;
  host.classList.add("dd"); host.classList.toggle("up", up || host.hasAttribute("data-up"));
  host.innerHTML = `<button type="button" class="dd-btn" aria-haspopup="listbox" aria-expanded="false" aria-controls="${id}" aria-label="${esc(ariaLabel)}"><span class="val"></span>${icon("chevron-down", "chev")}</button><div class="dd-menu" id="${id}" role="listbox" tabindex="-1"></div>`;
  const btn = host.firstElementChild, menu = host.lastElementChild;

  function render() {
    menu.innerHTML = "";
    opts.forEach((o, i) => {
      const el = h("div", { class: "dd-opt", role: "option", id: `${id}-${i}`, "aria-selected": String(o.value === current), "aria-disabled": o.disabled ? "true" : null, "data-i": i },
        h("div", { html: `<span>${esc(o.label)}</span>${o.sub ? `<small>${esc(o.sub)}</small>` : ""}` }));
      if (o.value === current) el.append(h("span", { style: "margin-left:auto", html: icon("check", "i-sm") }));
      menu.append(el);
    });
    btn.querySelector(".val").textContent = opts.find((o) => o.value === current)?.label ?? "Select";
  }
  const open = () => {
    if (host.classList.contains("open")) return;
    if (!host.hasAttribute("data-up") && !up) { const r = btn.getBoundingClientRect(); host.classList.toggle("up", innerHeight - r.bottom < 280 && r.top > innerHeight - r.bottom); }
    host.classList.add("open"); btn.setAttribute("aria-expanded", "true");
    active = Math.max(0, opts.findIndex((o) => o.value === current)); mark();
    document.addEventListener("pointerdown", outside, true);
  };
  const close = (focus = false) => {
    host.classList.remove("open"); btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", outside, true); if (focus) btn.focus();
  };
  const outside = (e) => { if (!host.contains(e.target)) close(); };
  function mark() {
    [...menu.children].forEach((c, i) => c.classList.toggle("active", i === active));
    menu.children[active]?.scrollIntoView({ block: "nearest" });
    btn.setAttribute("aria-activedescendant", menu.children[active]?.id || "");
  }
  function pick(i) {
    const o = opts[i]; if (!o || o.disabled) return;
    const changed = o.value !== current; current = o.value; render(); close(true);
    if (changed) onChange?.(current, o);
  }
  function step(d) { let i = active; do { i = (i + d + opts.length) % opts.length; } while (opts[i]?.disabled && i !== active); active = i; mark(); }

  btn.addEventListener("click", () => (host.classList.contains("open") ? close() : open()));
  menu.addEventListener("click", (e) => { const o = e.target.closest(".dd-opt"); if (o) pick(+o.dataset.i); });
  host.addEventListener("keydown", (e) => {
    const isOpen = host.classList.contains("open");
    if (["ArrowDown", "ArrowUp"].includes(e.key)) { e.preventDefault(); if (!isOpen) open(); else step(e.key === "ArrowDown" ? 1 : -1); }
    else if (e.key === "Home" && isOpen) { e.preventDefault(); active = 0; mark(); }
    else if (e.key === "End" && isOpen) { e.preventDefault(); active = opts.length - 1; mark(); }
    else if ((e.key === "Enter" || e.key === " ") && isOpen) { e.preventDefault(); pick(active); }
    else if (e.key === "Escape" && isOpen) { e.preventDefault(); e.stopPropagation(); close(true); }
    else if (e.key === "Tab" && isOpen) close();
  });
  render();
  return {
    get: () => current,
    set(v) { current = v; render(); },
    setOptions(next, v) { opts = next; if (v !== undefined) current = v; if (!opts.some((o) => o.value === current)) current = opts.find((o) => !o.disabled)?.value; render(); },
  };
}
