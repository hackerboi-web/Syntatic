/** Custom audio player: play/pause, scrubbable bars, time and download. */
import { h, icon, formatTime } from "./dom.js";

export function createPlayer(blob, filename = "orbitix.wav") {
  const url = URL.createObjectURL(blob), audio = new Audio(url);
  const N = 36, bars = Array.from({ length: N }, (_, i) => h("i", { style: `height:${28 + Math.abs(Math.sin(i * 1.7) * 60 + Math.cos(i * .6) * 12)}%;--k:${i}` }));
  const wave = h("div", { class: "bars", role: "slider", tabindex: "0", "aria-label": "Seek", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": "0" }, ...bars);
  const time = h("div", { class: "time nums" }, "0:00 / 0:00");
  const play = h("button", { class: "play", type: "button", "aria-label": "Play", html: icon("play") });
  const dl = h("a", { class: "icon-btn sm", href: url, download: filename, "aria-label": "Download audio", html: icon("download", "i-sm") });
  const el = h("div", { class: "player" }, play, wave, h("div", { class: "actions" }, dl), time);

  const paint = () => {
    const p = audio.duration ? audio.currentTime / audio.duration : 0;
    bars.forEach((b, i) => b.classList.toggle("done", i / N < p));
    wave.setAttribute("aria-valuenow", String(Math.round(p * 100)));
    time.textContent = `${formatTime(audio.currentTime)} / ${formatTime(audio.duration)}`;
  };
  const toggle = () => (audio.paused ? audio.play() : audio.pause());
  play.addEventListener("click", toggle);
  audio.addEventListener("play", () => { el.classList.add("playing"); play.innerHTML = icon("pause"); play.setAttribute("aria-label", "Pause"); });
  const stopped = () => { el.classList.remove("playing"); play.innerHTML = icon("play"); play.setAttribute("aria-label", "Play"); };
  audio.addEventListener("pause", stopped); audio.addEventListener("ended", () => { stopped(); paint(); });
  audio.addEventListener("timeupdate", paint); audio.addEventListener("loadedmetadata", paint);
  const seek = (x) => { const r = wave.getBoundingClientRect(); if (audio.duration) audio.currentTime = Math.min(1, Math.max(0, (x - r.left) / r.width)) * audio.duration; };
  wave.addEventListener("pointerdown", (e) => { seek(e.clientX); });
  wave.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") audio.currentTime += 5; else if (e.key === "ArrowLeft") audio.currentTime -= 5; else if (e.key === " ") { e.preventDefault(); toggle(); }
  });
  return { el, play: () => audio.play().catch(() => {}), destroy() { audio.pause(); URL.revokeObjectURL(url); } };
}
