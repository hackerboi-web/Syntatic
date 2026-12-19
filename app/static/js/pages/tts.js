import { $ } from "../core/dom.js";
import { postJSON, ApiError } from "../core/api.js";
import { mountSelect } from "../core/select.js";
import { MODELS, modelOptions } from "../core/models.js";
import { createPlayer } from "../core/player.js";
import { busy, toast } from "../core/ui.js";

export default function init() {
  const text = $("#text"), out = $("#tts-out"), go = $("#tts-go");
  let player = null;
  const voices = (slug) => (MODELS[slug]?.voices || []).map((v) => ({ value: v, label: v[0].toUpperCase() + v.slice(1) }));
  const model = mountSelect($("#model-dd"), { options: modelOptions("tts"), ariaLabel: "Model", onChange: (s) => voice.setOptions(voices(s)) });
  const voice = mountSelect($("#voice-dd"), { options: voices(model.get()), ariaLabel: "Voice" });

  text.addEventListener("input", () => { $("#tts-count").textContent = text.value.length; });
  $("#tts-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const t = text.value.trim(); if (!t) return text.focus();
    busy(go, true, "Generating");
    try {
      const res = await postJSON("/api/tts", { text: t, model: model.get(), voice: voice.get() });
      player?.destroy(); player = createPlayer(await res.blob(), "orbitix-voice.wav");
      out.replaceChildren(player.el); player.play();
    } catch (err) { toast(err instanceof ApiError ? err.message : "Could not generate audio.", "err"); }
    finally { busy(go, false); }
  });
}
