/** Orbitix Chat: multiple conversations kept in localStorage. */
import { $, $$, h, esc, icon } from "../core/dom.js";
import { createChat } from "../core/chat.js";
import { mountSelect } from "../core/select.js";
import { MODELS, modelOptions } from "../core/models.js";
import { confirmDialog, toast } from "../core/ui.js";

const KEY = "orbitix:v2", MAX = 40;
const uid = () => Math.random().toString(36).slice(2, 10);

function load() {
  try { const s = JSON.parse(localStorage.getItem(KEY)); if (s?.convs) return s; } catch { /* fresh */ }
  return { convs: [], active: null, model: "core" };
}
function save(state) {
  try { localStorage.setItem(KEY, JSON.stringify(state)); }
  catch { toast("Browser storage is full. Delete old chats to keep saving.", "err"); }
}

export default function init() {
  const state = load();
  const params = new URLSearchParams(location.search);
  const wantModel = params.get("model"), q = params.get("q");
  if (wantModel && MODELS[wantModel]?.kind === "chat") state.model = wantModel;
  if (!MODELS[state.model]) state.model = Object.values(MODELS).find((m) => m.kind === "chat")?.slug;

  const conv = () => state.convs.find((c) => c.id === state.active);
  const newConv = () => { const c = { id: uid(), title: "New chat", model: state.model, messages: [], updated: Date.now() }; state.convs.unshift(c); state.convs = state.convs.slice(0, MAX); state.active = c.id; return c; };

  const dd = mountSelect($("#model-dd"), {
    options: modelOptions("chat"), value: state.model, ariaLabel: "Model", up: true,
    onChange: (v) => { state.model = v; if (conv()) conv().model = v; save(state); chat.refreshEmpty(); },
  });

  const chat = createChat({
    getModel: () => dd.get(),
    getSuggestions: () => MODELS[dd.get()]?.examples || [],
    onChange(messages, { first } = {}) {
      const c = conv(); if (!c) return;
      c.messages = messages; c.updated = Date.now();
      if (first) c.title = messages[0].content.replace(/\s+/g, " ").slice(0, 44);
      save(state); renderList();
    },
  });

  function renderList() {
    const items = [...state.convs].sort((a, b) => b.updated - a.updated).filter((c) => c.messages.length || c.id === state.active);
    for (const host of [$("#conv-list"), $("#conv-list-m")]) {
      host.replaceChildren(...items.map((c) => {
        const row = h("div", { class: `conv-item${c.id === state.active ? " on" : ""}`, role: "button", tabindex: "0" },
          h("span", {}, c.title),
          h("button", { type: "button", "aria-label": `Delete chat: ${c.title}`, html: icon("trash", "i-sm") }));
        row.addEventListener("click", (e) => { if (e.target.closest("button")) return; select(c.id); closeSheet(); });
        row.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target === row) { e.preventDefault(); select(c.id); closeSheet(); } });
        row.querySelector("button").addEventListener("click", () => remove(c));
        return row;
      }));
    }
    $("#chat-title").textContent = conv()?.title || "New chat";
  }
  function select(id) {
    state.active = id; const c = conv(); dd.set(MODELS[c.model] ? c.model : state.model); state.model = dd.get();
    chat.load(c.messages); save(state); renderList();
  }
  async function remove(c) {
    if (c.messages.length && !(await confirmDialog({ title: "Delete this chat?", body: "It will be removed from this browser.", confirm: "Delete", danger: true }))) return;
    state.convs = state.convs.filter((x) => x.id !== c.id);
    if (state.active === c.id) { state.convs.length ? select(state.convs[0].id) : start(); } else { save(state); renderList(); }
  }
  function start() {
    const cur = conv();
    if (cur && !cur.messages.length) { chat.focus(); return; }
    newConv(); chat.load([]); save(state); renderList(); chat.focus();
  }

  // history sheet (small screens)
  const sheet = $("#conv-sheet"), hscrim = $("#hist-scrim");
  const openSheet = () => { sheet.classList.add("open"); hscrim.classList.add("on"); };
  function closeSheet() { sheet.classList.remove("open"); hscrim.classList.remove("on"); }
  $("#hist-btn")?.addEventListener("click", openSheet);
  $("#hist-close")?.addEventListener("click", closeSheet);
  hscrim.addEventListener("click", closeSheet);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheet(); });

  $$("[data-new-chat]").forEach((b) => b.addEventListener("click", () => { start(); closeSheet(); }));
  $("#new-chat").addEventListener("click", start);

  if (!conv()) state.convs.length ? (state.active = state.convs[0].id) : newConv();
  chat.load(conv().messages); dd.set(MODELS[conv().model] ? conv().model : state.model); renderList();

  if (q) {
    history.replaceState(null, "", location.pathname);
    if (conv().messages.length) newConv(), chat.load([]);
    if (wantModel) dd.set(state.model);
    renderList(); chat.send(q);
  } else if (wantModel) { dd.set(state.model); history.replaceState(null, "", location.pathname); }
}
