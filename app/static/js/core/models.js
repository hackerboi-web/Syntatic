/** Orbitix model catalogue as published by the server (no provider details). */
import { readJSON } from "./dom.js";

export const MODELS = readJSON("data-models", {});
export const USER = readJSON("data-user", { in: false, plan: "guest" });

export const byKind = (...kinds) => Object.values(MODELS).filter((m) => kinds.includes(m.kind));

/** Options for mountSelect, with access hints. */
export function modelOptions(kind) {
  return byKind(kind).map((m) => ({
    value: m.slug, label: m.name,
    sub: !m.available ? "Not configured yet" : m.access === "account" && !USER.in ? "Free account required" : m.tagline,
    disabled: !m.available,
  }));
}
