/** Progressive forms: <form data-form="/api/x" data-success="Message"> posts JSON. Plain forms get a busy button. */
import { $$ } from "./dom.js";
import { postJSON, ApiError } from "./api.js";
import { toast, busy } from "./ui.js";

export function initForms() {
  $$("form[data-form]").forEach((form) => {
    const url = form.dataset.form;
    form.addEventListener("submit", async (e) => {
      const btn = form.querySelector("[type=submit]");
      if (!url.startsWith("/api/")) { busy(btn, true); return; } // normal POST (login); server redirects
      e.preventDefault();
      if (!form.reportValidity()) return;
      busy(btn, true, "Sending");
      try {
        await postJSON(url, formData(form));
        toast(form.dataset.success || "Done.", "ok"); form.reset();
      } catch (err) { toast(err instanceof ApiError ? err.message : "Something went wrong.", "err"); }
      finally { busy(btn, false); }
    });
  });
  // keep range inputs' filled track in sync
  const fill = (r) => r.style.setProperty("--fill", `${((r.value - r.min) / (r.max - r.min)) * 100}%`);
  $$("input[type=range]").forEach((r) => { fill(r); r.addEventListener("input", () => fill(r)); });
}

/** Like Object.fromEntries(FormData), but repeated names (checkbox groups) are joined with commas. */
function formData(form) {
  const out = {};
  for (const [k, v] of new FormData(form)) out[k] = k in out ? `${out[k]}, ${v}` : v;
  return out;
}
