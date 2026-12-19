/** Entry point: boots the shell, forms, then loads the module for the current page. */
import { initShell } from "./core/shell.js";
import { initForms } from "./core/forms.js";

initShell();
initForms();

const page = document.body.dataset.page;
const PAGE_MODULES = new Set(["chat", "advanced", "tts", "stt", "upload", "status", "bar", "bar_admin"]);
if (PAGE_MODULES.has(page)) {
  import(`./pages/${page}.js`).then((m) => m.default?.()).catch((err) => console.error(`Failed to start ${page}`, err));
}
