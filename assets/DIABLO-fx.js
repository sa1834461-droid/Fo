/* DIABLO CODEX interaction effects — lightweight, no external dependencies */
(() => {
  "use strict";
  if (window.__diabloFxLoaded) return;
  window.__diabloFxLoaded = true;

  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const key = "diablo-sound-enabled";
  let soundOn = false;
  try { soundOn = localStorage.getItem(key) === "true"; } catch (_) {}

  let audioContext = null;
  function playTone(freq = 520, duration = 0.055, volume = 0.035) {
    if (!soundOn) return;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      audioContext = audioContext || new AudioCtx();
      if (audioContext.state === "suspended") audioContext.resume();
      const osc = audioContext.createOscillator();
      const gain = audioContext.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, audioContext.currentTime);
      gain.gain.setValueAtTime(volume, audioContext.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, audioContext.currentTime + duration);
      osc.connect(gain); gain.connect(audioContext.destination);
      osc.start(); osc.stop(audioContext.currentTime + duration);
    } catch (_) {}
  }

  function mountToggle() {
    if (!document.body || document.getElementById("diablo-sound-toggle")) return;
    const button = document.createElement("button");
    button.type = "button";
    button.id = "diablo-sound-toggle";
    button.className = "pv-sound-toggle";
    button.setAttribute("aria-pressed", String(soundOn));
    button.setAttribute("aria-label", soundOn ? "Turn interface sounds off" : "Turn interface sounds on");
    button.innerHTML = soundOn
      ? '<i class="fa-solid fa-volume-high" aria-hidden="true"></i><span>Sound on</span>'
      : '<i class="fa-solid fa-volume-xmark" aria-hidden="true"></i><span>Sound off</span>';
    button.addEventListener("click", () => {
      soundOn = !soundOn;
      try { localStorage.setItem(key, String(soundOn)); } catch (_) {}
      button.setAttribute("aria-pressed", String(soundOn));
      button.setAttribute("aria-label", soundOn ? "Turn interface sounds off" : "Turn interface sounds on");
      button.innerHTML = soundOn
        ? '<i class="fa-solid fa-volume-high" aria-hidden="true"></i><span>Sound on</span>'
        : '<i class="fa-solid fa-volume-xmark" aria-hidden="true"></i><span>Sound off</span>';
      if (soundOn) playTone(660, .09, .045);
    });
    document.body.appendChild(button);
  }

  document.addEventListener("DOMContentLoaded", mountToggle);
  if (document.readyState !== "loading") mountToggle();

  document.addEventListener("click", (event) => {
    const target = event.target.closest("button, .pv-btn, .pv-nav-btn, .filter-pill");
    if (!target || target.disabled || target.id === "diablo-sound-toggle") return;
    playTone(target.classList.contains("pv-btn-danger") ? 240 : 520, .045, .025);
    if (reducedMotion || !target.getBoundingClientRect) return;
    const rect = target.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height) * .55;
    const ripple = document.createElement("span");
    ripple.className = "pv-ripple";
    ripple.style.width = ripple.style.height = size + "px";
    ripple.style.left = (event.clientX - rect.left - size / 2) + "px";
    ripple.style.top = (event.clientY - rect.top - size / 2) + "px";
    if (getComputedStyle(target).position === "static") target.style.position = "relative";
    target.style.overflow = "hidden";
    target.appendChild(ripple);
    ripple.addEventListener("animationend", () => ripple.remove(), { once: true });
  }, true);
})();
