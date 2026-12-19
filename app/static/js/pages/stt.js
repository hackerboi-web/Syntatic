import { $, h, icon } from "../core/dom.js";
import { postForm, ApiError } from "../core/api.js";
import { mountSelect } from "../core/select.js";
import { modelOptions } from "../core/models.js";
import { busy, toast, copyText, flashLabel } from "../core/ui.js";

const MAX = 25 * 1024 * 1024;

export default function init() {
  const model = mountSelect($("#model-dd"), { options: modelOptions("stt"), ariaLabel: "Model" });
  const go = $("#go"), rec = $("#rec"), drop = $("#drop"), file = $("#file"), info = $("#file-info"), out = $("#out");
  let blob = null, recorder = null, stream = null, chunks = [];

  function setBlob(b, name) {
    if (b.size > MAX) return toast("That file is over 25 MB.", "err");
    blob = b; info.hidden = false; info.innerHTML = `${icon("file", "i-sm")}<span></span>`; info.lastElementChild.textContent = `${name} (${(b.size / 1048576).toFixed(1)} MB)`; go.disabled = false;
  }
  file.addEventListener("change", () => { if (file.files[0]) setBlob(file.files[0], file.files[0].name); });
  for (const ev of ["dragenter", "dragover"]) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); });
  for (const ev of ["dragleave", "drop"]) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); });
  drop.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) setBlob(f, f.name); });

  async function toggleRec() {
    if (recorder?.state === "recording") return recorder.stop();
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") return toast("Recording is not supported in this browser. Upload a file instead.", "err");
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream); chunks = [];
      recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        rec.innerHTML = `${icon("mic")}<span>Record again</span>`; $("#rec-hint").textContent = "Recording ready.";
        const type = recorder.mimeType || "audio/webm"; setBlob(new Blob(chunks, { type }), `recording.${type.includes("mp4") ? "m4a" : "webm"}`);
      };
      recorder.start(); rec.innerHTML = `<span class="rec-dot"></span><span>Stop recording</span>`; $("#rec-hint").textContent = "Recording... tap to stop.";
    } catch (e) { toast(e.name === "NotAllowedError" ? "Microphone access was blocked. Allow it in your browser settings." : "No microphone found.", "err"); }
  }
  rec.addEventListener("click", toggleRec);

  go.addEventListener("click", async () => {
    if (!blob) return;
    const fd = new FormData(); fd.append("file", blob, blob.name || "audio.webm"); fd.append("model", model.get()); fd.append("language", $("#lang").value.trim());
    busy(go, true, "Transcribing");
    try {
      const { text } = await (await postForm("/api/stt", fd)).json();
      out.className = "result"; out.textContent = text || "No speech was detected."; $("#out-actions").hidden = !text; out.dataset.text = text;
    } catch (err) { toast(err instanceof ApiError ? err.message : "Could not transcribe.", "err"); }
    finally { busy(go, false); }
  });
  $("#copy").addEventListener("click", async (e) => { if (await copyText(out.dataset.text)) flashLabel(e.currentTarget); });
  $("#save-txt").addEventListener("click", () => {
    const a = h("a", { href: URL.createObjectURL(new Blob([out.dataset.text], { type: "text/plain" })), download: "transcript.txt" }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
}
