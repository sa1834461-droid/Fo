/* DIABLO GLORY — Lightweight Floating Background Particles & UI Helpers */
(function () {
  "use strict";

  function initParticles() {
    if (document.querySelector(".pv-bg-fx")) return;
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const grid = document.createElement("div");
    grid.className = "pv-grid-overlay";
    grid.setAttribute("aria-hidden", "true");

    const fx = document.createElement("div");
    fx.className = "pv-bg-fx";
    fx.setAttribute("aria-hidden", "true");

    fx.innerHTML =
      '<div class="pv-orb pv-orb-1"></div>' +
      '<div class="pv-orb pv-orb-2"></div>' +
      '<div class="pv-orb pv-orb-3"></div>';

    if (!reduced) {
      const count = window.innerWidth < 768 ? 10 : 18;
      for (let i = 0; i < count; i++) {
        const p = document.createElement("span");
        p.className = "pv-particle";
        const size = (3 + (i % 4)).toFixed(0) + "px";
        p.style.width = size;
        p.style.height = size;
        p.style.left = ((i * 5.7 + (i % 3) * 4) % 98).toFixed(1) + "%";
        p.style.setProperty("--dx", ((i % 2 === 0 ? 1 : -1) * (12 + (i * 7) % 42)) + "px");
        p.style.animationDuration = (11 + (i % 7) * 1.8).toFixed(1) + "s";
        p.style.animationDelay = ((i * 1.3) % 10).toFixed(1) + "s";
        fx.appendChild(p);
      }
    }

    document.body.prepend(fx);
    document.body.prepend(grid);
  }

  function ensureToastStack() {
    let stack = document.getElementById("pv-toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "pv-toast-stack";
      stack.className = "pv-toast-stack";
      document.body.appendChild(stack);
    }
    return stack;
  }

  window.pvToast = function (msg, type) {
    const stack = ensureToastStack();
    const el = document.createElement("div");
    el.className = "pv-toast " + (type || "");
    const icon =
      type === "err" ? "fa-circle-exclamation" :
      type === "warn" ? "fa-triangle-exclamation" : "fa-circle-check";
    const iEl = document.createElement("i");
    iEl.className = "fa-solid " + icon;
    const span = document.createElement("span");
    span.textContent = String(msg || "");
    el.appendChild(iEl);
    el.appendChild(span);
    stack.appendChild(el);
    setTimeout(function () {
      el.style.opacity = "0";
      el.style.transform = "translateY(6px)";
      el.style.transition = "all 0.2s ease";
      setTimeout(function () { el.remove(); }, 220);
    }, 3400);
  };

  window.pvEscape = function (s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initParticles);
  } else {
    initParticles();
  }
})();

/* DIABLO GLORY interaction sound: short synthesized UI ticks, enabled after user gesture. */
(function () {
  "use strict";
  var audioCtx = null;
  function playTick() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      audioCtx = audioCtx || new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(660, audioCtx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(420, audioCtx.currentTime + 0.055);
      gain.gain.setValueAtTime(0.045, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.07);
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(); osc.stop(audioCtx.currentTime + 0.075);
    } catch (_) {}
  }
  document.addEventListener("click", function (e) {
    if (e.target && e.target.closest && e.target.closest("button, .pv-btn, [role='button']")) playTick();
  }, true);
})();
