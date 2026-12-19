/** Streaming chat engine shared by Chat and Advanced. Knows nothing about storage. */
import { $, h, icon, isFinePointer } from "./dom.js";
import { postJSON, streamText, ApiError } from "./api.js";
import { renderMarkdown } from "./md.js";
import { MODELS } from "./models.js";
import { copyText, flashLabel, toast } from "./ui.js";

export function createChat({ getModel, getExtras = () => ({}), onChange = () => {}, getSuggestions = () => [] }) {
  const scroller = $("#msgs"), inner = $("#msgs-in"), input = $("#input"), sendBtn = $("#send"), stopBtn = $("#stop"), toBottom = $("#to-bottom");
  let history = [], controller = null, streaming = false;

  const near = () => scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 140;
  const toEnd = (smooth = false) => scroller.scrollTo({ top: scroller.scrollHeight, behavior: smooth ? "smooth" : "instant" });
  scroller.addEventListener("scroll", () => toBottom.classList.toggle("on", !near()), { passive: true });
  toBottom.addEventListener("click", () => toEnd(true));

  function setStreaming(on) {
    streaming = on; sendBtn.hidden = on; stopBtn.hidden = !on; input.disabled = false;
    inner.setAttribute("aria-busy", String(on)); refreshSend();
  }
  const refreshSend = () => { sendBtn.disabled = !input.value.trim(); };
  function autosize() { input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight, 168)}px`; refreshSend(); }
  input.addEventListener("input", autosize);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && isFinePointer()) { e.preventDefault(); submit(); }
  });
  sendBtn.addEventListener("click", submit);
  stopBtn.addEventListener("click", () => controller?.abort());

  function userNode(text) {
    return h("div", { class: "msg user" }, h("div", { class: "body" }, text));
  }
  function botNode(name) {
    const body = h("div", { class: "body md" });
    const copy = h("button", { class: "icon-btn sm", type: "button", "aria-label": "Copy reply", html: icon("copy", "i-sm") });
    const regen = h("button", { class: "icon-btn sm regen", type: "button", "aria-label": "Regenerate reply", html: icon("refresh", "i-sm") });
    copy.addEventListener("click", async () => { if (await copyText(body.textContent)) { copy.innerHTML = icon("check", "i-sm"); setTimeout(() => (copy.innerHTML = icon("copy", "i-sm")), 1200); } });
    regen.addEventListener("click", regenerate);
    const el = h("div", { class: "msg bot" }, h("div", { class: "who-l", html: `${icon("bot", "i-sm")}<span></span>` }), body, h("div", { class: "tools" }, copy, regen));
    el.querySelector(".who-l span").textContent = name || "Orbitix";
    return { el, body };
  }
  function markLast() {
    inner.querySelectorAll(".msg.bot").forEach((n) => n.classList.remove("last"));
    const bots = inner.querySelectorAll(".msg.bot:not(.err)"); bots[bots.length - 1]?.classList.add("last");
  }
  function drawEmpty() {
    inner.querySelector(".empty-chat")?.remove();
    if (history.length || inner.querySelector(".msg")) return;
    const s = getSuggestions().slice(0, 3);
    const box = h("div", { class: "empty-chat" }, h("h2", {}, "How can I help?"),
      h("p", { class: "muted" }, "Pick a model below and ask anything. Your chats stay in this browser."),
      h("div", { class: "suggest" }, s.map((t) => h("button", { type: "button", onclick: () => { input.value = t; autosize(); submit(); } }, t))));
    inner.append(box);
  }

  function load(messages = []) {
    controller?.abort(); history = messages.map((m) => ({ ...m })); inner.replaceChildren();
    for (const m of history) {
      if (m.role === "user") inner.append(userNode(m.content));
      else { const n = botNode(m.model); n.body.innerHTML = renderMarkdown(m.content); inner.append(n.el); }
    }
    markLast(); drawEmpty(); requestAnimationFrame(() => toEnd());
  }

  async function run() {
    const slug = getModel(), spec = MODELS[slug];
    const node = botNode(spec?.name); node.body.innerHTML = '<span class="typing" aria-label="Thinking"><i></i><i></i><i></i></span>';
    inner.querySelector(".empty-chat")?.remove(); inner.append(node.el); markLast(); toEnd(true);
    controller = new AbortController(); setStreaming(true);
    let text = "", error = "", raf = 0;
    const paint = () => { raf = 0; const stick = near(); node.body.innerHTML = renderMarkdown(text); if (stick) toEnd(); };
    try {
      const res = await postJSON("/api/chat", { model: slug, messages: history.slice(-30).map(({ role, content }) => ({ role, content })), ...getExtras() }, { signal: controller.signal });
      for await (const chunk of streamText(res)) { text += chunk; if (!raf) raf = requestAnimationFrame(paint); }
    } catch (e) {
      if (e.name !== "AbortError") error = e instanceof ApiError ? e.message : "Something went wrong.";
    } finally {
      cancelAnimationFrame(raf); controller = null; setStreaming(false);
    }
    if (text) { node.body.innerHTML = renderMarkdown(text); history.push({ role: "assistant", content: text, model: spec?.name }); }
    if (error) {
      if (!text) {
        node.el.classList.add("err"); node.body.textContent = error;
        node.el.querySelector(".tools").replaceChildren(h("button", { class: "btn btn-ghost btn-sm", type: "button", onclick: () => { node.el.remove(); run(); } }, "Try again"));
      } else toast(error, "err");
    } else if (!text) node.el.remove();
    markLast(); onChange(history); input.focus({ preventScroll: true });
  }

  function submit() {
    const text = input.value.trim();
    if (!text || streaming) return;
    input.value = ""; autosize();
    history.push({ role: "user", content: text });
    inner.querySelector(".empty-chat")?.remove(); inner.append(userNode(text));
    onChange(history, { first: history.length === 1 }); run();
  }
  function regenerate() {
    if (streaming) return;
    const last = history[history.length - 1];
    if (last?.role === "assistant") { history.pop(); inner.querySelector(".msg.bot.last")?.remove(); }
    run();
  }

  autosize(); drawEmpty();
  return {
    load, regenerate, get messages() { return history; }, focus: () => input.focus(),
    send(text) { input.value = text; autosize(); submit(); },
    refreshEmpty: drawEmpty,
    clear() { load([]); onChange([]); },
  };
}
