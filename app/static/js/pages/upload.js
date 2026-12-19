import { $, h, icon } from "../core/dom.js";
import { postJSON, ApiError } from "../core/api.js";
import { renderMarkdown } from "../core/md.js";
import { busy, toast } from "../core/ui.js";

const IMG_MAX = 4 * 1024 * 1024, TEXT_MAX = 60000;
const readAs = (file, how) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r[how](file); });

export default function init() {
  const input = $("#files"), drop = $("#drop"), thumbs = $("#thumbs"), go = $("#go"), out = $("#out");
  let images = [], textFile = null;

  function render() {
    thumbs.replaceChildren(...images.map((im, i) => thumb(im.name, im.url, () => { images.splice(i, 1); render(); })),
      ...(textFile ? [h("div", { class: "thumb" }, h("div", { style: "padding:var(--s-4);display:grid;place-items:center", html: icon("file", "i-lg") }), h("div", { class: "nm" }, textFile.name), rm(() => { textFile = null; render(); }))] : []));
    go.disabled = !(images.length || textFile);
  }
  const rm = (fn) => h("button", { class: "rm", type: "button", "aria-label": "Remove file", html: icon("x", "i-sm"), onclick: fn });
  const thumb = (name, url, fn) => h("div", { class: "thumb" }, h("img", { src: url, alt: name }), h("div", { class: "nm" }, name), rm(fn));

  async function add(files) {
    for (const f of files) {
      if (f.type.startsWith("image/")) {
        if (f.size > IMG_MAX) { toast(`${f.name} is over 4 MB.`, "err"); continue; }
        if (images.length >= 3) { toast("Up to 3 images at a time.", "err"); break; }
        images.push({ name: f.name, url: await readAs(f, "readAsDataURL") }); textFile = null;
      } else {
        if (f.size > 400 * 1024) { toast(`${f.name} is too large. Text files up to 400 KB.`, "err"); continue; }
        textFile = { name: f.name, text: (await readAs(f, "readAsText")).slice(0, TEXT_MAX) }; images = [];
      }
    }
    render();
  }
  input.addEventListener("change", () => { add([...input.files]); input.value = ""; });
  for (const ev of ["dragenter", "dragover"]) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); });
  for (const ev of ["dragleave", "drop"]) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); });
  drop.addEventListener("drop", (e) => add([...e.dataTransfer.files]));
  document.addEventListener("paste", (e) => { const f = [...(e.clipboardData?.files || [])]; if (f.length) add(f); });

  go.addEventListener("click", async () => {
    busy(go, true, "Analyzing"); out.className = "muted"; out.textContent = "Working on it...";
    try {
      const body = { prompt: $("#prompt").value.trim() || (images.length ? "Describe this image." : "Summarise this file.") };
      if (images.length) body.images = images.map((i) => i.url); else { body.text = textFile.text; body.filename = textFile.name; }
      const r = await (await postJSON("/api/analyze", body)).json();
      out.className = "md result"; out.innerHTML = renderMarkdown(r.reply); $("#out-by").textContent = `Answered by ${r.model}`;
    } catch (err) { out.className = "muted"; out.textContent = ""; toast(err instanceof ApiError ? err.message : "Could not analyze.", "err"); }
    finally { busy(go, false); }
  });
  render();
}
