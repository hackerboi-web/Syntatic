import { $, esc } from "../core/dom.js";
import { getJSON } from "../core/api.js";

export default function init() {
  const list = $("#status-list"), btn = $("#refresh");
  const row = (ok, name, note) => `<div class="status-row"><span class="dot ${ok ? "ok" : "bad"}"></span><div class="grow"><strong>${esc(name)}</strong><br><small>${esc(note)}</small></div><span class="chip ${ok ? "ok" : ""}">${ok ? "Operational" : "Unavailable"}</span></div>`;
  async function check() {
    btn.disabled = true;
    try {
      const s = await getJSON("/api/status");
      const providers = Object.entries(s.providers || {});
      list.innerHTML = row(true, "Website", "Serving pages normally")
        + row(s.orbitix, "Orbitix AI", s.configured ? (s.orbitix ? "Models are responding" : "Providers are not responding") : "No AI provider is configured yet")
        + providers.map(([k, ok]) => row(ok, `Provider: ${k}`, ok ? "Reachable" : "Not reachable or no key set")).join("");
    } catch { list.innerHTML = row(false, "Status check", "Could not reach the server"); }
    $("#checked").textContent = `Checked at ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    btn.disabled = false;
  }
  btn.addEventListener("click", check); check();
}
