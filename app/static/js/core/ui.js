/** Toasts, confirm dialog, clipboard and button busy-state. */
import { $, h, icon } from "./dom.js";

export function toast(message, type = "info", ms = 4200) {
  const host = $("#toasts");
  if (!host) return;
  const name = type === "err" ? "alert" : type === "ok" ? "check-circle" : "info";
  const t = h("div", { class: `toast ${type}`, role: type === "err" ? "alert" : "status", html: `${icon(name)}<span></span>` });
  t.lastElementChild.textContent = message;
  host.append(t);
  const close = () => { t.classList.add("out"); t.addEventListener("animationend", () => t.remove(), { once: true }); };
  const timer = setTimeout(close, ms);
  t.addEventListener("click", () => { clearTimeout(timer); close(); });
  while (host.children.length > 3) host.firstElementChild.remove();
}

export function confirmDialog({ title = "Are you sure?", body = "", confirm = "Confirm", danger = false } = {}) {
  return new Promise((resolve) => {
    const previous = document.activeElement;
    const ok = h("button", { class: `btn ${danger ? "btn-danger" : "btn-primary"}`, type: "button" }, confirm);
    const no = h("button", { class: "btn btn-ghost", type: "button" }, "Cancel");
    const wrap = h("div", { class: "modal-wrap", role: "presentation" },
      h("div", { class: "modal", role: "alertdialog", "aria-modal": "true", "aria-labelledby": "dlg-t" },
        h("h2", { id: "dlg-t" }, title), h("p", { class: "muted" }, body), h("div", { class: "actions" }, no, ok)));
    const done = (v) => {
      document.removeEventListener("keydown", onKey, true);
      wrap.classList.add("closing");
      setTimeout(() => { wrap.remove(); previous?.focus?.(); }, 140);
      resolve(v);
    };
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); done(false); }
      if (e.key === "Tab") { const f = [no, ok]; const i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? -1 : 1) + 2) % 2].focus(); }
    };
    ok.onclick = () => done(true); no.onclick = () => done(false);
    wrap.addEventListener("pointerdown", (e) => { if (e.target === wrap) done(false); });
    document.addEventListener("keydown", onKey, true);
    document.body.append(wrap);
    (danger ? no : ok).focus();
  });
}

export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch {
    const ta = h("textarea", { style: "position:fixed;opacity:0" }); ta.value = text; document.body.append(ta); ta.select();
    let ok = false; try { ok = document.execCommand("copy"); } catch { /* ignore */ }
    ta.remove(); return ok;
  }
}

/** Toggle a button's loading state without changing its size. */
export function busy(btn, on, label) {
  if (!btn) return;
  if (on) {
    btn.dataset.html = btn.innerHTML; btn.style.minWidth = `${btn.offsetWidth}px`;
    btn.setAttribute("aria-busy", "true"); btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span>${label ? `<span>${label}</span>` : ""}`;
  } else {
    btn.removeAttribute("aria-busy"); btn.disabled = false;
    if (btn.dataset.html != null) btn.innerHTML = btn.dataset.html;
    btn.style.minWidth = "";
  }
}

/** Briefly swap a button's label to confirm an action. */
export function flashLabel(btn, text = "Copied") {
  const html = btn.innerHTML; btn.innerHTML = `${icon("check", "i-sm")}${text}`;
  setTimeout(() => { btn.innerHTML = html; }, 1400);
}
