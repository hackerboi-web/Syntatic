/** Orbitix Advanced: playground with sampling controls and visible built-in instructions. */
import { $, readJSON } from "../core/dom.js";
import { createChat } from "../core/chat.js";
import { mountSelect } from "../core/select.js";
import { MODELS, modelOptions } from "../core/models.js";

export default function init() {
  const systems = readJSON("data-systems", {});
  const sliders = { temp: $("#temp"), topp: $("#topp"), maxt: $("#maxt") };
  const show = () => { for (const [k, el] of Object.entries(sliders)) $(`#${k}-v`).textContent = el.value; };
  Object.values(sliders).forEach((el) => el.addEventListener("input", show)); show();

  const info = $("#model-info"), pre = $("#built-in"), toggle = $("#show-sys");
  const describe = (slug) => {
    const m = MODELS[slug]; info.textContent = m ? `${m.tagline} ${m.limits}.` : "";
    pre.textContent = systems[slug] || "This model has no built-in instructions.";
  };
  const dd = mountSelect($("#model-dd"), { options: modelOptions("chat"), value: MODELS.core ? "core" : undefined, ariaLabel: "Model", onChange: describe });
  describe(dd.get());

  toggle.addEventListener("click", () => {
    const on = pre.hidden; pre.hidden = !on; toggle.setAttribute("aria-expanded", String(on));
    toggle.lastChild.textContent = on ? "Hide built-in instructions" : "Show built-in instructions";
  });

  const chat = createChat({
    getModel: () => dd.get(),
    getSuggestions: () => MODELS[dd.get()]?.examples || [],
    getExtras: () => ({
      options: { temperature: +sliders.temp.value, top_p: +sliders.topp.value, max_tokens: +sliders.maxt.value },
      system: $("#sys").value.trim(),
    }),
  });
  $("#new-chat").addEventListener("click", () => chat.clear());
}
