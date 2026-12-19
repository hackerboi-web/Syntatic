/** Network layer: CSRF, JSON, streaming and friendly errors. */
const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

export class ApiError extends Error {
  constructor(message, status = 0) { super(message); this.status = status; }
}

async function send(url, init) {
  let res;
  try { res = await fetch(url, { credentials: "same-origin", ...init }); }
  catch (e) {
    if (e.name === "AbortError") throw e;
    throw new ApiError(navigator.onLine ? "Could not reach the server. Try again." : "You are offline.", 0);
  }
  if (!res.ok) {
    let msg = "";
    try { msg = (await res.json()).error; } catch { /* not json */ }
    throw new ApiError(msg || `Something went wrong (${res.status}).`, res.status);
  }
  return res;
}

export const getJSON = (url, opts = {}) => send(url, opts).then((r) => r.json());
export const postJSON = (url, body, opts = {}) =>
  send(url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() }, body: JSON.stringify(body), ...opts });
export const postForm = (url, fd, opts = {}) =>
  send(url, { method: "POST", headers: { "X-CSRF-Token": csrf() }, body: fd, ...opts });

/** Async-iterate decoded text chunks from a streaming response. */
export async function* streamText(res) {
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      yield dec.decode(value, { stream: true });
    }
  } finally { reader.releaseLock?.(); }
}
