/* Frontend Bankroll — Plateau 8x8 Plato, Grande Carte Chance, Échanges Visuels & Maisons */

const AppState = {
  config: null,
  roomCode: null,
  token: null,
  state: null,
  displayedState: null,
  pollTimer: null,
  soundEnabled: true,
  view3D: true,
  selectedAvatar: "crown",
  selectedColor: "emerald",
  hasInitialSync: false,
  lastLogSeen: 0,
  lastChatSeen: 0,
  lastModalKey: null,
  lastDrawerKey: null,
  drawerMinimized: false,
  drawerMode: null, // null | 'houses' | 'free_trade'
  freeTradeTarget: null,
  highlightOffers: [],
  highlightRequests: [],
  prevOwners: {},
  lastDiceSeq: 0,
  lastMoveSeq: 0,
  lastChanceSeq: 0,
  lastDeltaSeq: 0,
  animatingPlayerId: null,
  presenting: false,
  animRunId: 0,
  skipResolver: null,
  mobileTab: "board",
  displayedCash: {},
  particles: [],
  particleRaf: null,
};

const $ = (id) => document.getElementById(id);

/* ==================== BIBLIOTHÈQUE SVG MULTICOLORE ==================== */

const AVATAR_SVGS = {
  crown: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 18h18v2H3v-2zm0-2l2-9 4.5 4L12 5l2.5 6L19 7l2 9H3z"/></svg>`,
  rocket: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/></svg>`,
  diamond: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M6 3h12l4 6-10 12L2 9l4-6zm1.5 2L5 8.5h14L16.5 5h-9z"/></svg>`,
  fox: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M4 4l5 4h6l5-4v7l-2 5-6 4-6-4-2-5V4zm5.5 7.5a1.25 1.25 0 1 0 0 2.5 1.25 1.25 0 0 0 0-2.5zm5 0a1.25 1.25 0 1 0 0 2.5 1.25 1.25 0 0 0 0-2.5z"/></svg>`,
  bolt: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M13 2L4 14h7l-1 8 10-12h-7l0-8z"/></svg>`,
  star: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>`,
  anchor: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="3"/><line x1="12" y1="8" x2="12" y2="21"/><path d="M5 12H2a10 10 0 0 0 20 0h-3"/></svg>`,
  dragon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l4 4-2 2 5 3-3 7-4-2-4 2-3-7 5-3-2-2 4-4z"/></svg>`,
};

const SPACE_SVGS = {
  start: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="12" fill="#16A34A"/><path d="M19 14H9M13 10l-4 4 4 4" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  jail: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><rect x="4" y="4" width="20" height="20" rx="4" fill="#DC2626"/><path d="M9.5 6v16M14 6v16M18.5 6v16M6 14h16" stroke="#FEE2E2" stroke-width="2" stroke-linecap="round"/></svg>`,
  auction: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="12" fill="#D97706"/><path d="M15.5 7l5.5 5.5-7 7-5.5-5.5 7-7z" fill="#FEF3C7"/><path d="M11 17l-4.5 4.5M7 22h9" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/></svg>`,
  chance: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><rect x="4" y="3" width="20" height="22" rx="5" fill="#7C3AED"/><path d="M11 10.5a3 3 0 1 1 5 2.2c-1 .9-2 1.4-2 2.8" stroke="#FDE047" stroke-width="2.4" stroke-linecap="round"/><circle cx="14" cy="19.5" r="1.4" fill="#FDE047"/></svg>`,
  rail: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><rect x="6" y="4" width="16" height="15" rx="4" fill="#334155"/><rect x="8.5" y="7" width="11" height="5" rx="1.5" fill="#38BDF8"/><circle cx="10.5" cy="15.5" r="1.4" fill="#FDE047"/><circle cx="17.5" cy="15.5" r="1.4" fill="#FDE047"/><path d="M9 23l2.5-3.5M19 23l-2.5-3.5" stroke="#334155" stroke-width="2.2" stroke-linecap="round"/></svg>`,
  airport: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="12" fill="#0EA5E9"/><path d="M21 7L12 16M21 7l-5.5 14.5-3-6.5-6.5-3L21 7z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="1.2" stroke-linejoin="round"/></svg>`,
  port: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="12" fill="#0F766E"/><path d="M6 19c2 1.2 4 1.2 6 0s4-1.2 6 0 4 1.2 4 0M7 15l2-6h10l2 6M14 9V5h3.5" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  power: `<svg class="tile-svg-icon" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="12" fill="#EA580C"/><path d="M15.5 5L8 15.5h5.5L12.5 23 20 12.5h-5.5L15.5 5z" fill="#FEF08A"/></svg>`,
};

const SOUND_SVGS = {
  on: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>`,
  off: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>`,
};

const DIE_PIPS = {
  1: [[12, 12]],
  2: [[7, 7], [17, 17]],
  3: [[7, 7], [12, 12], [17, 17]],
  4: [[7, 7], [17, 7], [7, 17], [17, 17]],
  5: [[7, 7], [17, 7], [12, 12], [7, 17], [17, 17]],
  6: [[7, 6.5], [17, 6.5], [7, 12], [17, 12], [7, 17.5], [17, 17.5]],
};

const FACE_TARGET_ROT = {
  1: { rx: 0, ry: 0 },
  2: { rx: 0, ry: -90 },
  3: { rx: -90, ry: 0 },
  4: { rx: 90, ry: 0 },
  5: { rx: 0, ry: 90 },
  6: { rx: 0, ry: 180 },
};

function renderDieFaceSvg(val) {
  const pips = DIE_PIPS[val] || DIE_PIPS[1];
  const color = val === 1 ? "#dc2626" : val === 6 ? "#d97706" : "#0f172a";
  const r = val === 1 ? 3.1 : 2.15;
  const circles = pips.map(([cx, cy]) => `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${color}"/>`).join("");
  return `<svg viewBox="0 0 24 24">${circles}</svg>`;
}

function buildCube3DHtml(initialFace = 6, bonusGlow = false) {
  const rot = FACE_TARGET_ROT[initialFace] || FACE_TARGET_ROT[6];
  return `
    <div class="die-3d-wrap">
      <div class="die-shadow"></div>
      <div class="cube-3d ${bonusGlow ? "bonus-glow" : ""}" style="transform: rotateX(${rot.rx}deg) rotateY(${rot.ry}deg)">
        <div class="cube-face face-1">${renderDieFaceSvg(1)}</div>
        <div class="cube-face face-2">${renderDieFaceSvg(2)}</div>
        <div class="cube-face face-3">${renderDieFaceSvg(3)}</div>
        <div class="cube-face face-4">${renderDieFaceSvg(4)}</div>
        <div class="cube-face face-5">${renderDieFaceSvg(5)}</div>
        <div class="cube-face face-6">${renderDieFaceSvg(6)}</div>
      </div>
    </div>`;
}

function renderAvatarSvg(avatarId) {
  return AVATAR_SVGS[avatarId] || AVATAR_SVGS.star;
}

function spaceSvgIcon(sp) {
  if (sp.type === "public") {
    if (sp.index === 3) return SPACE_SVGS.rail;
    if (sp.index === 11) return SPACE_SVGS.airport;
    if (sp.index === 17) return SPACE_SVGS.port;
    return SPACE_SVGS.power;
  }
  return SPACE_SVGS[sp.type] || SPACE_SVGS.chance;
}

/* ==================== UTILITAIRES & SON ==================== */

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg, isError = false) {
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " error" : "");
  el.textContent = msg;
  $("toast-container").appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function playTone(freq = 520, duration = 0.08, type = "sine", vol = 0.05) {
  if (!AppState.soundEnabled) return;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    if (!AppState._audioCtx) AppState._audioCtx = new AudioCtx();
    const ctx = AppState._audioCtx;
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(vol, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + duration);
  } catch (_) {}
}

function playChanceSound(positive) {
  if (positive) {
    playTone(523, 0.12, "triangle", 0.06);
    setTimeout(() => playTone(659, 0.12, "triangle", 0.06), 100);
    setTimeout(() => playTone(784, 0.22, "triangle", 0.06), 200);
  } else {
    playTone(260, 0.18, "sawtooth", 0.045);
    setTimeout(() => playTone(196, 0.28, "sawtooth", 0.045), 140);
  }
}

function waitMs(ms, runId) {
  return new Promise((resolve) => {
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      resolve(runId === AppState.animRunId);
    };
    const t = setTimeout(finish, ms);
    const prevSkip = AppState.skipResolver;
    AppState.skipResolver = () => {
      clearTimeout(t);
      if (prevSkip) prevSkip();
      finish();
    };
  });
}

function triggerSkipPresentation() {
  if (AppState.presenting && AppState.skipResolver) {
    const fn = AppState.skipResolver;
    AppState.skipResolver = null;
    fn();
  }
}

async function apiFetch(url, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  if (AppState.token) headers["X-Player-Token"] = AppState.token;
  const resp = await fetch(url, Object.assign({}, options, { headers }));
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.error || `Erreur HTTP ${resp.status}`);
  }
  return data;
}

function saveSession(code, token) {
  AppState.roomCode = code;
  AppState.token = token;
  if (code && token) {
    localStorage.setItem(`bankroll_token_${code}`, token);
    window.history.replaceState({}, "", `/room/${code}`);
  }
}

function clearSession() {
  if (AppState.pollTimer) {
    clearTimeout(AppState.pollTimer);
    AppState.pollTimer = null;
  }
  AppState.animRunId += 1;
  AppState.presenting = false;
  AppState.animatingPlayerId = null;
  AppState.hasInitialSync = false;
  AppState.roomCode = null;
  AppState.token = null;
  AppState.state = null;
  AppState.displayedState = null;
  AppState.lastModalKey = null;
  AppState.lastDrawerKey = null;
  AppState.drawerMode = null;
  AppState.highlightOffers = [];
  AppState.highlightRequests = [];
  AppState.prevOwners = {};
  AppState.lastDiceSeq = 0;
  AppState.lastMoveSeq = 0;
  AppState.lastChanceSeq = 0;
  AppState.lastDeltaSeq = 0;
  AppState.displayedCash = {};
  window.history.replaceState({}, "", "/");
}

function colorHex(colorId) {
  const c = AppState.config?.player_colors?.find((x) => x.id === colorId);
  return c ? c.hex : "#30D158";
}

function activeViewState() {
  return AppState.displayedState || AppState.state;
}

function playerById(pid, st = activeViewState()) {
  return st?.players?.find((p) => p.id === pid) || null;
}

/**
 * Plateau 8x8 sens horaire (clockwise) — 28 cases :
 * - 0 (Départ) en bas à droite (8,8) -> vers la gauche jusqu'à 7 (Prison, 8,1)
 * - 8..14 (Enchères) vers le haut le long de col 1 (row 7 -> 1)
 * - 15..21 (Chance — unique case Chance en coin) vers la droite en haut (row 1, col 2 -> 8)
 * - 22..27 (New York) vers le bas le long de col 8 (row 2 -> 7)
 */
function spaceCoords(index) {
  if (index <= 7) return { row: 8, col: 8 - index };
  if (index <= 14) return { row: 8 - (index - 7), col: 1 };
  if (index <= 21) return { row: 1, col: 1 + (index - 14) };
  return { row: 1 + (index - 21), col: 8 };
}

/* ==================== PARTICULES CANVAS ==================== */

function spawnParticles(kind = "gold", origin = null, count = 30) {
  const canvas = $("fx-canvas");
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (!rect.width) return;
  canvas.width = rect.width;
  canvas.height = rect.height;

  const ox = origin ? origin.x : rect.width / 2;
  const oy = origin ? origin.y : rect.height / 2;
  const palettes = {
    gold: ["#ffd60a", "#ff9f0a", "#fde047", "#ffffff"],
    danger: ["#ff453a", "#fb7185", "#991b1b", "#fca5a5"],
    confetti: ["#30d158", "#0a84ff", "#ff9f0a", "#ff375f", "#bf5af2", "#ffd60a"],
  };
  const colors = palettes[kind] || palettes.gold;

  for (let i = 0; i < count; i += 1) {
    const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.4;
    const speed = 2.2 + Math.random() * 5.2;
    AppState.particles.push({
      x: ox,
      y: oy,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 2.4,
      size: 3 + Math.random() * 4.5,
      color: colors[i % colors.length],
      life: 1.0,
      decay: 0.016 + Math.random() * 0.014,
    });
  }
  if (!AppState.particleRaf) {
    AppState.particleRaf = requestAnimationFrame(stepParticles);
  }
}

function stepParticles() {
  const canvas = $("fx-canvas");
  const ctx = canvas?.getContext("2d");
  if (!canvas || !ctx) {
    AppState.particleRaf = null;
    return;
  }
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  AppState.particles = AppState.particles.filter((p) => {
    p.x += p.vx;
    p.y += p.vy;
    p.vy += 0.14;
    p.life -= p.decay;
    if (p.life <= 0) return false;
    ctx.globalAlpha = Math.max(0, p.life);
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fill();
    return true;
  });
  ctx.globalAlpha = 1;
  if (AppState.particles.length) {
    AppState.particleRaf = requestAnimationFrame(stepParticles);
  } else {
    AppState.particleRaf = null;
  }
}

/* ==================== INITIALISATION ==================== */

async function initApp() {
  AppState.config = await apiFetch("/api/config");
  const savedName = localStorage.getItem("bankroll_name");
  if (savedName) $("input-player-name").value = savedName;

  renderHomePickers();
  bindGlobalEvents();

  const initialCode = document.body.dataset.initialRoom;
  if (initialCode) {
    $("input-room-code").value = initialCode;
    const savedToken = localStorage.getItem(`bankroll_token_${initialCode}`);
    if (savedToken) {
      AppState.roomCode = initialCode;
      AppState.token = savedToken;
      await fetchRoomState(true);
      schedulePoll();
      return;
    }
  }
  await loadPublicRooms();
}

function renderHomePickers() {
  const avBox = $("home-avatar-picker");
  avBox.innerHTML = AppState.config.avatars
    .map(
      (a) =>
        `<button type="button" class="pick-chip ${a.id === AppState.selectedAvatar ? "selected" : ""}" data-av="${a.id}" title="${escapeHtml(a.label)}">${renderAvatarSvg(a.id)}</button>`
    )
    .join("");
  avBox.querySelectorAll("[data-av]").forEach((btn) =>
    btn.addEventListener("click", () => {
      AppState.selectedAvatar = btn.dataset.av;
      renderHomePickers();
    })
  );

  const colBox = $("home-color-picker");
  colBox.innerHTML = AppState.config.player_colors
    .map(
      (c) =>
        `<button type="button" class="pick-chip ${c.id === AppState.selectedColor ? "selected" : ""}" data-col="${c.id}" title="${escapeHtml(c.name)}"><span class="color-dot" style="background:${c.hex}"></span></button>`
    )
    .join("");
  colBox.querySelectorAll("[data-col]").forEach((btn) =>
    btn.addEventListener("click", () => {
      AppState.selectedColor = btn.dataset.col;
      renderHomePickers();
    })
  );

  const modeSel = $("select-home-mode");
  if (!modeSel.options.length) {
    Object.values(AppState.config.game_modes).forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = `${m.icon} ${m.name} — ${m.tagline}`;
      modeSel.appendChild(opt);
    });
  }
}

function bindGlobalEvents() {
  $("btn-sound").addEventListener("click", () => {
    AppState.soundEnabled = !AppState.soundEnabled;
    $("btn-sound").innerHTML = AppState.soundEnabled ? SOUND_SVGS.on : SOUND_SVGS.off;
  });

  $("btn-view-3d").addEventListener("click", () => {
    AppState.view3D = !AppState.view3D;
    $("board-grid").classList.toggle("view-3d", AppState.view3D);
    $("btn-view-3d").textContent = AppState.view3D ? "Vue 3D" : "Vue 2D";
  });

  $("dice-arena").addEventListener("click", () => {
    if (AppState.presenting) {
      triggerSkipPresentation();
      return;
    }
    const st = activeViewState();
    if (
      st &&
      st.status === "playing" &&
      st.phase === "roll" &&
      st.viewer_id === st.current_player_id &&
      playerById(st.viewer_id, st)?.jail_turns === 0
    ) {
      sendAction("roll");
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.code !== "Space") return;
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
    if (!$("modal-backdrop").classList.contains("hidden")) return;
    const st = activeViewState();
    if (!st || st.status !== "playing" || st.viewer_id !== st.current_player_id) return;
    e.preventDefault();
    if (AppState.presenting) {
      triggerSkipPresentation();
      return;
    }
    if (st.phase === "roll" && playerById(st.viewer_id, st)?.jail_turns === 0) sendAction("roll");
    else if (st.phase === "end_turn") sendAction("end_turn");
  });

  $("btn-create-room").addEventListener("click", handleCreateRoom);
  $("btn-join-room").addEventListener("click", () => handleJoinRoom($("input-room-code").value));
  $("btn-refresh-rooms").addEventListener("click", loadPublicRooms);
  $("btn-copy-invite").addEventListener("click", () => {
    navigator.clipboard?.writeText(window.location.href);
    showToast("Lien d'invitation copié !");
  });
  $("btn-add-bot").addEventListener("click", () => manageBots("add"));
  $("btn-start-game").addEventListener("click", handleStartGame);
  $("btn-leave-room").addEventListener("click", handleLeaveRoom);
  $("btn-rules-modal").addEventListener("click", showRulesModal);
  $("btn-history-modal").addEventListener("click", showHistoryModal);
  $("btn-open-trade").addEventListener("click", () => openFreeTradeDrawer());
  $("modal-close").addEventListener("click", closeModal);
  $("modal-backdrop").addEventListener("click", (e) => {
    if (e.target === $("modal-backdrop")) closeModal();
  });

  document.querySelectorAll(".mobile-tab").forEach((btn) =>
    btn.addEventListener("click", () => setMobileTab(btn.dataset.tab))
  );

  $("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const txt = $("input-chat").value.trim();
    if (!txt || !AppState.roomCode) return;
    $("input-chat").value = "";
    try {
      const res = await apiFetch(`/api/rooms/${AppState.roomCode}/chat`, {
        method: "POST",
        body: JSON.stringify({ text: txt }),
      });
      if (res.state) applyState(res.state);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.querySelectorAll(".emoji-btn").forEach((btn) =>
    btn.addEventListener("click", async () => {
      if (!AppState.roomCode) return;
      try {
        const res = await apiFetch(`/api/rooms/${AppState.roomCode}/chat`, {
          method: "POST",
          body: JSON.stringify({ text: btn.dataset.emoji }),
        });
        if (res.state) applyState(res.state);
      } catch (err) {
        showToast(err.message, true);
      }
    })
  );
}

function setMobileTab(tab) {
  AppState.mobileTab = tab;
  document.querySelectorAll(".mobile-tab").forEach((el) => el.classList.toggle("active", el.dataset.tab === tab));
  document.querySelectorAll(".mobile-tab-panel").forEach((panel) =>
    panel.classList.toggle("mobile-active", panel.dataset.mobilePanel === tab)
  );
  if (tab === "chat") $("chat-unread-badge").classList.add("hidden");
}

/* ==================== ACCUEIL & SALLES ==================== */

async function loadPublicRooms() {
  try {
    const data = await apiFetch("/api/rooms");
    const box = $("public-rooms-list");
    if (!data.rooms.length) {
      box.innerHTML = `<div class="muted">Aucune salle ouverte actuellement. Créez-en une !</div>`;
      return;
    }
    box.innerHTML = data.rooms
      .map((r) => {
        const m = AppState.config.game_modes[r.mode] || { icon: "🎲", name: r.mode };
        return `
        <div class="public-room-item">
          <div>
            <strong>${escapeHtml(r.code)}</strong> · ${m.icon} ${escapeHtml(m.name)}
            <div class="muted">Hôte : ${escapeHtml(r.host_name)} (${r.player_count}/${r.max_players})</div>
          </div>
          <button class="btn-secondary btn-sm" type="button" data-join-code="${escapeHtml(r.code)}">Rejoindre</button>
        </div>`;
      })
      .join("");
    box.querySelectorAll("[data-join-code]").forEach((btn) =>
      btn.addEventListener("click", () => handleJoinRoom(btn.dataset.joinCode))
    );
  } catch (err) {
    $("public-rooms-list").innerHTML = `<div class="muted">${escapeHtml(err.message)}</div>`;
  }
}

async function handleCreateRoom() {
  const name = $("input-player-name").value.trim() || "Hôte";
  localStorage.setItem("bankroll_name", name);
  try {
    const res = await apiFetch("/api/rooms", {
      method: "POST",
      body: JSON.stringify({
        name,
        avatar: AppState.selectedAvatar,
        color: AppState.selectedColor,
        mode: $("select-home-mode").value,
      }),
    });
    saveSession(res.code, res.token);
    applyState(res.state);
    schedulePoll();
    playTone(620, 0.1);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleJoinRoom(rawCode) {
  const code = (rawCode || "").trim().toUpperCase();
  if (!code) {
    showToast("Entrez un code de salle.", true);
    return;
  }
  const name = $("input-player-name").value.trim() || "Joueur";
  localStorage.setItem("bankroll_name", name);
  const savedToken = localStorage.getItem(`bankroll_token_${code}`);
  try {
    const res = await apiFetch(`/api/rooms/${code}/join`, {
      method: "POST",
      body: JSON.stringify({
        name,
        avatar: AppState.selectedAvatar,
        color: AppState.selectedColor,
        token: savedToken,
      }),
    });
    saveSession(res.code, res.token);
    applyState(res.state);
    schedulePoll();
    playTone(540, 0.1);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleLeaveRoom() {
  if (!AppState.roomCode) return;
  try {
    await apiFetch(`/api/rooms/${AppState.roomCode}/action`, {
      method: "POST",
      body: JSON.stringify({ action: "leave" }),
    });
  } catch (_) {}
  localStorage.removeItem(`bankroll_token_${AppState.roomCode}`);
  clearSession();
  switchScreen("home");
  loadPublicRooms();
}

/* ==================== POLLING & CHORÉGRAPHIE ==================== */

async function fetchRoomState(forceFull = false) {
  if (!AppState.roomCode) return;
  const sinceParam = !forceFull && AppState.state ? `&since=${AppState.state.version}` : "";
  try {
    const res = await apiFetch(
      `/api/rooms/${AppState.roomCode}/state?token=${encodeURIComponent(AppState.token || "")}${sinceParam}`
    );
    if (!res.unchanged && res.state) {
      applyState(res.state);
    }
  } catch (err) {
    if (err.message.includes("introuvable")) {
      showToast("La salle n'existe plus.", true);
      clearSession();
      switchScreen("home");
    }
  }
}

function schedulePoll() {
  if (AppState.pollTimer) clearTimeout(AppState.pollTimer);
  if (!AppState.roomCode) return;
  const delay = document.hidden ? 3500 : 1000;
  AppState.pollTimer = setTimeout(async () => {
    await fetchRoomState(false);
    schedulePoll();
  }, delay);
}

function switchScreen(name) {
  $("screen-home").classList.toggle("hidden", name !== "home");
  $("screen-lobby").classList.toggle("hidden", name !== "lobby");
  $("screen-game").classList.toggle("hidden", name !== "game");
  $("room-badge").classList.toggle("hidden", name === "home");
  $("btn-leave-room").classList.toggle("hidden", name === "home");
  $("btn-rules-modal").classList.toggle("hidden", name !== "game");
  $("btn-view-3d").classList.toggle("hidden", name !== "game");
}

function applyState(nextState) {
  const prevState = AppState.displayedState || AppState.state;
  AppState.state = nextState;
  $("room-badge").textContent = `Salle ${nextState.code}`;

  if (nextState.status === "lobby") {
    AppState.animRunId += 1;
    AppState.presenting = false;
    AppState.displayedState = nextState;
    AppState.hasInitialSync = true;
    AppState.lastDiceSeq = 0;
    AppState.lastMoveSeq = 0;
    AppState.lastChanceSeq = 0;
    AppState.lastDeltaSeq = 0;
    AppState.animatingPlayerId = null;
    AppState.prevOwners = {};
    closeTradeDrawer();
    hideChanceSpotlight();
    switchScreen("lobby");
    renderLobby();
    closeModal();
    return;
  }

  switchScreen("game");
  $("board-grid").classList.toggle("view-3d", AppState.view3D);

  if (!AppState.hasInitialSync) {
    AppState.hasInitialSync = true;
    AppState.lastDiceSeq = nextState.last_dice?.seq || 0;
    AppState.lastMoveSeq = nextState.last_move?.seq || 0;
    AppState.lastChanceSeq = nextState.last_chance?.seq || 0;
    const deltas = nextState.recent_deltas || [];
    if (deltas.length) AppState.lastDeltaSeq = deltas[deltas.length - 1].seq;
    Object.entries(nextState.properties || {}).forEach(([k, pr]) => {
      AppState.prevOwners[k] = pr.owner;
    });
    AppState.displayedState = nextState;
    renderFullGameView(nextState);
    handleAutoOverlays();
    return;
  }

  const newMoves = (nextState.recent_moves || []).filter((m) => m.seq > AppState.lastMoveSeq);
  const hasNewDice = nextState.last_dice?.seq && nextState.last_dice.seq > AppState.lastDiceSeq;
  const hasNewChance = nextState.last_chance?.seq && nextState.last_chance.seq > AppState.lastChanceSeq;

  if (hasNewDice || newMoves.length || hasNewChance) {
    if (hasNewDice) AppState.lastDiceSeq = nextState.last_dice.seq;
    if (newMoves.length) AppState.lastMoveSeq = newMoves[newMoves.length - 1].seq;
    if (hasNewChance) AppState.lastChanceSeq = nextState.last_chance.seq;
    runTurnPresentation(prevState, nextState, hasNewDice, newMoves, hasNewChance ? nextState.last_chance : null);
  } else if (!AppState.presenting) {
    AppState.displayedState = nextState;
    renderFullGameView(nextState);
    flushRecentDeltas(nextState.recent_deltas || []);
    handleAutoOverlays();
  }
}

async function runTurnPresentation(prevState, nextState, hasNewDice, newMoves, newChance) {
  const runId = ++AppState.animRunId;
  AppState.presenting = true;
  closeTradeDrawer(true);
  hideChanceSpotlight();

  if (prevState && prevState.status === "playing") {
    AppState.displayedState = prevState;
    renderFullGameView(prevState, { hideActionControls: true });
  } else {
    renderFullGameView(nextState, { hideActionControls: true });
  }

  if (hasNewDice) {
    $("dice-status-pill").textContent = "Le dé roule… (cliquer pour passer)";
    $("dice-status-pill").classList.remove("bonus");
    $("action-card-slot").innerHTML = "";
    $("action-bar").innerHTML = `<span class="muted">Lancer en cours…</span>`;
    await playDice3DSuspense(nextState.last_dice, runId);
    if (runId !== AppState.animRunId) return;

    if (nextState.last_dice.bonus) {
      $("dice-status-pill").textContent = "✨ LANCER BONUS !";
      $("dice-status-pill").classList.add("bonus");
      const arenaRect = $("dice-arena").getBoundingClientRect();
      const boardRect = $("board-grid").getBoundingClientRect();
      spawnParticles("gold", {
        x: arenaRect.left - boardRect.left + arenaRect.width / 2,
        y: arenaRect.top - boardRect.top + arenaRect.height / 2,
      });
    } else {
      $("dice-status-pill").textContent = `Résultat : ${nextState.last_dice.total}`;
    }
    if (!(await waitMs(250, runId))) return;
  }

  // Séparer le déplacement principal du déplacement déclenché par la Carte Chance
  let chanceShown = false;
  for (let idx = 0; idx < newMoves.length; idx += 1) {
    const mv = newMoves[idx];
    if (mv.trigger === "chance" && newChance && !chanceShown) {
      chanceShown = true;
      await showChanceSpotlight(newChance, runId);
      if (runId !== AppState.animRunId) return;
    }
    $("dice-status-pill").textContent = mv.teleport ? "Téléportation…" : "Déplacement du pion…";
    await playPawnWalk3D(mv, runId);
    if (runId !== AppState.animRunId) return;
    if (mv.passed_start) {
      const startPos = getTileCenterInBoard(0);
      if (startPos) spawnParticles("gold", startPos, 24);
    }
  }

  if (newChance && !chanceShown) {
    await showChanceSpotlight(newChance, runId);
    if (runId !== AppState.animRunId) return;
  }

  AppState.presenting = false;
  AppState.skipResolver = null;
  const finalState = AppState.state || nextState;
  AppState.displayedState = finalState;
  renderFullGameView(finalState);
  if (newMoves.length) spawnLandingRipple(newMoves[newMoves.length - 1].to);
  flushRecentDeltas(finalState.recent_deltas || []);
  handleAutoOverlays();

  if (finalState.status === "finished") {
    spawnParticles("confetti", null, 60);
    playTone(880, 0.3, "triangle", 0.06);
  }
}

function showChanceSpotlight(chanceObj, runId) {
  return new Promise((resolve) => {
    const spot = $("chance-spotlight");
    const card = chanceObj.card;
    const isGood = Boolean(chanceObj.positive);
    playChanceSound(isGood);

    const boardRect = $("board-grid")?.getBoundingClientRect();
    if (boardRect) {
      spawnParticles(
        isGood ? "gold" : "danger",
        { x: boardRect.width / 2, y: boardRect.height / 2 },
        isGood ? 36 : 22
      );
    }

    spot.innerHTML = `
      <div class="chance-card-big ${isGood ? "good" : "bad"}">
        <div class="chance-kicker">${isGood ? "✨ BONNE CARTE CHANCE" : "⚠️ MAUVAISE CARTE CHANCE"}</div>
        <div class="chance-title">${escapeHtml(card.title)}</div>
        <div class="chance-desc">${escapeHtml(card.text)}</div>
        ${card.badge ? `<div class="chance-impact-badge">${escapeHtml(card.badge)}</div>` : ""}
        <button class="btn-secondary btn-sm" type="button" id="chance-continue-btn" style="background:rgba(0,0,0,0.35);color:#fff">Continuer</button>
      </div>`;
    spot.classList.remove("hidden");

    let done = false;
    const closeSpot = () => {
      if (done) return;
      done = true;
      hideChanceSpotlight();
      resolve();
    };
    const timer = setTimeout(closeSpot, 2500);
    $("chance-continue-btn").addEventListener("click", () => {
      clearTimeout(timer);
      closeSpot();
    });
    const prevSkip = AppState.skipResolver;
    AppState.skipResolver = () => {
      clearTimeout(timer);
      if (prevSkip) prevSkip();
      closeSpot();
    };
    if (runId !== AppState.animRunId) {
      clearTimeout(timer);
      closeSpot();
    }
  });
}

function hideChanceSpotlight() {
  const spot = $("chance-spotlight");
  if (spot) {
    spot.classList.add("hidden");
    spot.innerHTML = "";
  }
}

function playDice3DSuspense(diceInfo, runId) {
  return new Promise((resolve) => {
    const box = $("dice-display");
    const values = diceInfo.values || [1];
    const bonus = Boolean(diceInfo.bonus);

    box.innerHTML = values.map(() => buildCube3DHtml(1, false)).join("");
    const wraps = [...box.querySelectorAll(".die-3d-wrap")];
    const cubes = [...box.querySelectorAll(".cube-3d")];

    const starts = values.map(() => ({
      rx: Math.random() * 120,
      ry: Math.random() * 120,
    }));
    const targets = values.map((v, idx) => {
      const base = FACE_TARGET_ROT[v] || FACE_TARGET_ROT[1];
      return { rx: base.rx + (3 + idx) * 360, ry: base.ry + (2 + idx) * 360 };
    });

    [80, 420, 820, 1250, 1620].forEach((ms, i) => {
      setTimeout(() => {
        if (runId === AppState.animRunId && AppState.presenting) {
          playTone(230 + i * 35, 0.045, "triangle", 0.045);
        }
      }, ms);
    });

    const duration = 1800;
    const t0 = performance.now();
    let finished = false;

    const finish = () => {
      if (finished) return;
      finished = true;
      wraps.forEach((w) => w.classList.remove("bouncing"));
      cubes.forEach((c, idx) => {
        const base = FACE_TARGET_ROT[values[idx]] || FACE_TARGET_ROT[1];
        c.style.transform = `rotateX(${base.rx}deg) rotateY(${base.ry}deg)`;
        if (bonus) c.classList.add("bonus-glow");
      });
      if (bonus) playTone(784, 0.16, "sine", 0.06);
      resolve();
    };

    const prevSkip = AppState.skipResolver;
    AppState.skipResolver = () => {
      if (prevSkip) prevSkip();
      finish();
    };

    const frame = (now) => {
      if (finished) return;
      if (runId !== AppState.animRunId) {
        finished = true;
        resolve();
        return;
      }
      const t = Math.min(1, (now - t0) / duration);
      const ease = 1 - Math.pow(1 - t, 4.2);
      const bounce = Math.abs(Math.sin(t * Math.PI * 3.5)) * Math.pow(1 - t, 1.4) * 26;

      cubes.forEach((c, idx) => {
        const rx = starts[idx].rx + (targets[idx].rx - starts[idx].rx) * ease;
        const ry = starts[idx].ry + (targets[idx].ry - starts[idx].ry) * ease;
        c.style.transform = `translateY(${-bounce.toFixed(1)}px) rotateX(${rx.toFixed(1)}deg) rotateY(${ry.toFixed(1)}deg)`;
      });
      wraps.forEach((w) => w.classList.toggle("bouncing", bounce > 5));

      if (t < 1) requestAnimationFrame(frame);
      else finish();
    };
    requestAnimationFrame(frame);
  });
}

function getTileCenterInBoard(spaceIndex) {
  const grid = $("board-grid");
  const tile = grid?.querySelector(`.tile[data-space-index="${spaceIndex}"]`);
  if (!grid || !tile) return null;
  const gRect = grid.getBoundingClientRect();
  const tRect = tile.getBoundingClientRect();
  if (!gRect.width || !tRect.width) return null;
  return {
    x: tRect.left - gRect.left + tRect.width / 2,
    y: tRect.top - gRect.top + tRect.height / 2,
    tile,
  };
}

async function playPawnWalk3D(move, runId) {
  const fxLayer = $("board-fx-layer");
  const st = AppState.state || activeViewState();
  const p = playerById(move.player_id, st);
  if (!fxLayer || !p) return;

  const boardSize = AppState.config.board_size || 28;
  AppState.animatingPlayerId = p.id;
  renderBoard(activeViewState());

  fxLayer.querySelectorAll(".flying-pawn").forEach((n) => n.remove());
  const startCenter = getTileCenterInBoard(move.from);
  if (!startCenter) {
    AppState.animatingPlayerId = null;
    return;
  }

  const flyer = document.createElement("div");
  flyer.className = "flying-pawn" + (move.teleport ? " teleport" : "");
  flyer.style.background = colorHex(p.color);
  flyer.style.left = `${startCenter.x}px`;
  flyer.style.top = `${startCenter.y}px`;
  flyer.innerHTML = `<div class="flying-pawn-inner">${renderAvatarSvg(p.avatar)}</div>`;
  fxLayer.appendChild(flyer);

  const path = [];
  if (move.teleport || move.steps <= 0) {
    path.push(move.to);
  } else {
    for (let s = 1; s <= move.steps; s += 1) {
      path.push((move.from + s) % boardSize);
    }
  }

  const stepDelay = move.teleport ? 560 : 175;
  for (let i = 0; i < path.length; i += 1) {
    if (runId !== AppState.animRunId) break;
    const targetIdx = path[i];
    const center = getTileCenterInBoard(targetIdx);
    if (center) {
      if (!move.teleport) {
        flyer.classList.remove("hop");
        void flyer.offsetWidth;
        flyer.classList.add("hop");
        center.tile.classList.add("step-trail");
        setTimeout(() => center.tile.classList.remove("step-trail"), 260);
        playTone(420 + i * 38, 0.055, "sine", 0.04);
      } else {
        playTone(580, 0.14, "triangle", 0.05);
      }
      flyer.style.left = `${center.x}px`;
      flyer.style.top = `${center.y}px`;
    }
    if (!(await waitMs(stepDelay, runId))) break;
  }

  flyer.remove();
  AppState.animatingPlayerId = null;
}

function spawnLandingRipple(spaceIndex) {
  const fxLayer = $("board-fx-layer");
  const pos = getTileCenterInBoard(spaceIndex);
  if (!fxLayer || !pos) return;
  const ripple = document.createElement("div");
  ripple.className = "landing-ripple";
  ripple.style.left = `${pos.x}px`;
  ripple.style.top = `${pos.y}px`;
  fxLayer.appendChild(ripple);
  setTimeout(() => ripple.remove(), 750);
}

function flushRecentDeltas(deltas) {
  const fxLayer = $("board-fx-layer");
  if (!fxLayer || !deltas.length) return;
  let delayOffset = 0;
  deltas.forEach((d) => {
    if (d.seq <= AppState.lastDeltaSeq) return;
    AppState.lastDeltaSeq = d.seq;
    const pos = getTileCenterInBoard(d.space_index);
    if (!pos) return;
    setTimeout(() => {
      const badge = document.createElement("div");
      badge.className = "floating-delta " + (d.amount >= 0 ? "pos" : "neg");
      badge.style.left = `${pos.x}px`;
      badge.style.top = `${Math.max(18, pos.y - 12)}px`;
      badge.textContent = (d.amount >= 0 ? "+$" : "-$") + Math.abs(d.amount).toLocaleString("fr-FR");
      fxLayer.appendChild(badge);
      setTimeout(() => badge.remove(), 1400);
    }, delayOffset);
    delayOffset += 190;
  });
}

/* ==================== LOBBY & CONFIGURATION ==================== */

function renderLobby() {
  const st = AppState.state;
  const isHost = st.viewer_id === st.host_id;
  $("lobby-code").textContent = st.code;
  $("lobby-player-count").textContent = `${st.players.length} / ${st.rules.max_players} joueurs (3 à 6 recommandés)`;

  $("lobby-players-list").innerHTML = st.players
    .map((p) => {
      const hostTag = p.id === st.host_id ? `<span class="pill pill-gold">Hôte</span>` : "";
      const botTag = p.is_bot ? `<span class="pill">IA</span>` : "";
      const kickBtn =
        isHost && p.id !== st.host_id
          ? `<button class="btn-danger btn-xs" type="button" data-remove-player="${p.id}" data-is-bot="${p.is_bot}">Retirer</button>`
          : "";
      return `
      <div class="lobby-player-row">
        <div class="lobby-player-left">
          <span class="pawn-3d" style="background:${colorHex(p.color)}">${renderAvatarSvg(p.avatar)}</span>
          <strong>${escapeHtml(p.name)}</strong>
          ${hostTag} ${botTag}
        </div>
        ${kickBtn}
      </div>`;
    })
    .join("");

  $("lobby-players-list").querySelectorAll("[data-remove-player]").forEach((btn) =>
    btn.addEventListener("click", () =>
      manageBots(btn.dataset.isBot === "true" ? "remove" : "kick", btn.dataset.removePlayer)
    )
  );

  $("host-bot-controls").classList.toggle("hidden", !isHost);
  $("guest-wait-banner").classList.toggle("hidden", isHost);
  $("btn-add-bot").disabled = st.players.length >= st.rules.max_players;
  $("btn-start-game").disabled = st.players.length < st.rules.min_players_to_start;

  const modesBox = $("lobby-modes-grid");
  modesBox.innerHTML = Object.values(AppState.config.game_modes)
    .map(
      (m) => `
      <button type="button" class="mode-card ${st.rules.mode === m.id ? "active" : ""}" data-mode-id="${m.id}" ${
        isHost ? "" : "disabled"
      }>
        <div class="mode-card-title">${m.icon} ${escapeHtml(m.name)}</div>
        <div class="mode-card-desc">${escapeHtml(m.description)}</div>
      </button>`
    )
    .join("");

  if (isHost) {
    modesBox.querySelectorAll("[data-mode-id]").forEach((btn) =>
      btn.addEventListener("click", () => updateSettings({ mode: btn.dataset.modeId, apply_preset: true }))
    );
  }

  $("rules-lock-badge").textContent = isHost ? "Modifiable par vous" : "Lecture seule (Hôte)";
  renderLobbyRulesForm(isHost);
}

function renderLobbyRulesForm(isHost) {
  const r = AppState.state.rules;
  const dis = isHost ? "" : "disabled";
  const sel = (key, opts) => `
    <select data-rule-key="${key}" data-rule-type="int" ${dis}>
      ${opts.map(([v, label]) => `<option value="${v}" ${Number(r[key]) === v ? "selected" : ""}>${label}</option>`).join("")}
    </select>`;
  const selStr = (key, opts) => `
    <select data-rule-key="${key}" data-rule-type="str" ${dis}>
      ${opts.map(([v, label]) => `<option value="${v}" ${r[key] === v ? "selected" : ""}>${label}</option>`).join("")}
    </select>`;
  const chk = (key) =>
    `<input class="ios-switch" type="checkbox" data-rule-key="${key}" data-rule-type="bool" ${r[key] ? "checked" : ""} ${dis} />`;

  $("lobby-rules-form").innerHTML = `
    <div class="rule-item"><span>Joueurs max</span>${sel("max_players", [[3,"3"],[4,"4"],[5,"5"],[6,"6"]])}</div>
    <div class="rule-item"><span>Minimum pour lancer</span>${sel("min_players_to_start", [[2,"2 (Test)"],[3,"3 (Standard)"]])}</div>
    <div class="rule-item"><span>Objectif Valeur Nette</span>${sel("win_goal", [[0,"Dernier survivant"],[3000,"$3,000 (Rapide)"],[5000,"$5,000 (Plato)"],[7000,"$7,000 (Long)"],[10000,"$10,000"]])}</div>
    <div class="rule-item"><span>Limite de tours</span>${sel("max_rounds", [[0,"Illimité"],[20,"20 tours"],[25,"25 tours"],[30,"30 tours"],[40,"40 tours"],[50,"50 tours"]])}</div>
    <div class="rule-item"><span>Système de dés</span>${selStr("dice_mode", [["one_die","1 Dé Plato (6 = rejoue)"],["two_dice","2 Dés (double = rejoue)"]])}</div>
    <div class="rule-item"><span>Capital de départ</span>${sel("starting_cash", [[800,"$800"],[1000,"$1,000 (Plato)"],[1100,"$1,100"],[1200,"$1,200"],[1500,"$1,500"],[1800,"$1,800"],[2000,"$2,000"]])}</div>
    <div class="rule-item"><span>Salaire Départ</span>${sel("salary", [[150,"$150"],[200,"$200 (Plato)"],[250,"$250"],[300,"$300"],[400,"$400"]])}</div>
    <div class="rule-item"><span>Découvert avant faillite</span>${sel("debt_limit", [[0,"$0 (Strict)"],[-300,"-$300"],[-500,"-$500 (Plato)"],[-1000,"-$1,000"]])}</div>
    <div class="rule-item"><span>Chrono par tour</span>${sel("turn_timer_seconds", [[0,"Sans limite"],[30,"30 sec"],[45,"45 sec"],[60,"60 sec"]])}</div>
    <div class="rule-item"><span>Biens au départ</span>${sel("starter_properties", [[0,"Aucun"],[1,"1 terrain"],[2,"2 terrains"]])}</div>
    <div class="rule-item"><span>Bonus d'ordre (+$100/rang)</span>${chk("turn_order_bonus")}</div>
    <div class="rule-item"><span>Loyers actifs en Prison</span>${chk("jail_rent_collection")}</div>
    <div class="rule-item"><span>Cagnotte sur Départ</span>${chk("tax_jackpot")}</div>
    <div class="rule-item"><span>Enchères si refus d'achat</span>${chk("auction_on_decline")}</div>
    <div class="rule-item"><span>Échanges libres</span>${chk("free_trading")}</div>
    <div class="rule-item"><span>Construire sans monopole</span>${chk("build_without_monopoly")}</div>
    <div class="rule-item"><span>Double salaire Départ exact</span>${chk("exact_start_double")}</div>
    <div class="rule-item"><span>3 bonus consécutifs = Prison</span>${chk("triple_six_jail")}</div>
    <div class="rule-item"><span>Option Bourse Dynamique</span>${chk("dynamic_market")}</div>
    <div class="rule-item"><span>Option OPA Hostile</span>${chk("hostile_takeover")}</div>
    <div class="rule-item"><span>Option Cartes Pouvoir</span>${chk("chaos_powers")}</div>
    <div class="rule-item"><span>Option Inflation Turbo</span>${chk("turbo_inflation")}</div>
  `;

  if (isHost) {
    $("lobby-rules-form").querySelectorAll("[data-rule-key]").forEach((el) =>
      el.addEventListener("change", () => {
        const key = el.dataset.ruleKey;
        const t = el.dataset.ruleType;
        const val = t === "bool" ? el.checked : t === "int" ? Number(el.value) : el.value;
        updateSettings({ mode: r.mode, rules: { [key]: val }, apply_preset: false });
      })
    );
  }
}

async function updateSettings(payload) {
  try {
    const res = await apiFetch(`/api/rooms/${AppState.roomCode}/settings`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    if (res.state) applyState(res.state);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function manageBots(op, playerId = null) {
  try {
    const res = await apiFetch(`/api/rooms/${AppState.roomCode}/bots`, {
      method: "POST",
      body: JSON.stringify({ op, player_id: playerId }),
    });
    if (res.state) applyState(res.state);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleStartGame() {
  try {
    const res = await apiFetch(`/api/rooms/${AppState.roomCode}/start`, { method: "POST", body: "{}" });
    if (res.state) applyState(res.state);
    playTone(700, 0.14);
  } catch (err) {
    showToast(err.message, true);
  }
}

/* ==================== PLATEAU 8x8, POSSESSION & HUD ==================== */

async function sendAction(action, payload = {}) {
  try {
    const res = await apiFetch(`/api/rooms/${AppState.roomCode}/action`, {
      method: "POST",
      body: JSON.stringify({ action, payload }),
    });
    if (res.state) applyState(res.state);
  } catch (err) {
    showToast(err.message, true);
  }
}

function renderFullGameView(st, opts = {}) {
  renderBoard(st);
  renderCenterHud(st, opts);
  renderSidebar(st);
  renderChat(st);
}

function renderBoard(st = activeViewState()) {
  const grid = $("board-grid");
  if (!st || !grid) return;
  grid.querySelectorAll(".tile").forEach((el) => el.remove());

  AppState.config.board.forEach((sp) => {
    const { row, col } = spaceCoords(sp.index);
    const tile = document.createElement("div");
    const isCorner = ["start", "jail", "auction", "chance"].includes(sp.type);
    const pState = st.properties[String(sp.index)];
    const owner = pState?.owner ? playerById(pState.owner, st) : null;
    const ownerHex = owner ? colorHex(owner.color) : null;

    let cls = "tile" + (isCorner ? ` tile-corner tile-corner-${sp.type}` : "");
    if (owner) cls += " tile-owned";
    if (AppState.prevOwners[String(sp.index)] !== undefined && AppState.prevOwners[String(sp.index)] !== (owner?.id || null) && owner) {
      cls += " tile-just-claimed";
    }
    AppState.prevOwners[String(sp.index)] = owner?.id || null;

    if (AppState.highlightOffers.includes(sp.index)) cls += " tile-trade-offer";
    if (AppState.highlightRequests.includes(sp.index)) cls += " tile-trade-request";

    tile.className = cls;
    tile.dataset.spaceIndex = String(sp.index);
    tile.style.gridRow = row;
    tile.style.gridColumn = col;
    if (ownerHex) {
      tile.style.borderColor = ownerHex;
      tile.style.background = `linear-gradient(180deg, #ffffff 62%, ${ownerHex}28 100%)`;
    }

    let topHtml = "";
    if (sp.type === "city") {
      const grp = AppState.config.color_groups[sp.group];
      const bHtml =
        pState?.buildings > 0
          ? `<div class="buildings-3d-row">${Array.from({ length: pState.buildings }, () => `<span class="building-3d"></span>`).join("")}</div>`
          : "";
      topHtml = `<div class="tile-band" style="background:${grp.hex};color:${grp.text}">${bHtml}</div>`;
    } else {
      topHtml = spaceSvgIcon(sp);
    }

    let priceHtml = "";
    if (sp.type === "city" || sp.type === "public") {
      if (owner && pState.current_rent > 0) {
        priceHtml = `<div class="tile-price tile-price-rent">Loyer $${pState.current_rent}</div>`;
      } else {
        priceHtml = `<div class="tile-price">$${sp.price}</div>`;
      }
    } else if (sp.type === "start" && st.rules.tax_jackpot && st.jackpot > 0) {
      priceHtml = `<div class="tile-price" style="color:#b45309">Cagnotte $${st.jackpot}</div>`;
    } else {
      priceHtml = `<div class="tile-price">${escapeHtml(sp.subtitle || "")}</div>`;
    }

    const badges = `${pState?.shield ? "🛡️" : ""}${pState?.boost_turns > 0 ? "⚡" : ""}`;
    const ownerPill = owner
      ? `<div class="tile-owner-pill" style="background:${ownerHex}">${renderAvatarSvg(owner.avatar)}<span>${escapeHtml(owner.name)}</span></div>`
      : "";

    const playersHere = st.players.filter((p) => !p.bankrupt && p.position === sp.index);
    const tokensHtml = playersHere
      .map((p) => {
        const isCur = p.id === st.current_player_id;
        const hideAnim = p.id === AppState.animatingPlayerId ? " token-hidden-anim" : "";
        return `<span class="pawn-3d ${isCur ? "active-turn" : ""}${hideAnim}" style="background:${colorHex(p.color)}" title="${escapeHtml(p.name)}">${renderAvatarSvg(p.avatar)}</span>`;
      })
      .join("");

    tile.innerHTML = `
      ${topHtml}
      <div class="tile-name">${escapeHtml(sp.name)}</div>
      ${priceHtml}
      ${badges ? `<div class="tile-badges">${badges}</div>` : ""}
      ${ownerPill}
      <div class="tile-tokens">${tokensHtml}</div>
    `;
    tile.addEventListener("click", () => showSpaceModal(sp.index));
    grid.appendChild(tile);
  });
}

function renderCenterHud(st = activeViewState(), opts = {}) {
  const mode = AppState.config.game_modes[st.rules.mode] || { icon: "🎲", name: st.rules.mode };
  $("hud-mode-badge").textContent = `${mode.icon} ${mode.name}`;
  $("hud-round-badge").textContent =
    st.rules.max_rounds > 0 ? `Tour ${st.round} / ${st.rules.max_rounds}` : `Tour ${st.round}`;
  $("hud-goal-badge").textContent =
    st.rules.win_goal > 0 ? `Objectif $${st.rules.win_goal.toLocaleString("fr-FR")}` : "Dernier survivant";

  const spec = $("hud-special-banner");
  const lines = [];
  if (st.market_event) lines.push(`📈 ${st.market_event.title} : ${st.market_event.description}`);
  if (st.inflation_multiplier > 1) lines.push(`🔥 Inflation : ×${st.inflation_multiplier}`);
  if (st.rules.tax_jackpot) lines.push(`🎰 Cagnotte Départ : $${st.jackpot}`);
  if (lines.length) {
    spec.textContent = lines.join(" · ");
    spec.classList.remove("hidden");
  } else {
    spec.classList.add("hidden");
  }

  const cur = playerById(st.current_player_id, st);
  const isMyTurn = st.viewer_id && st.viewer_id === st.current_player_id;
  $("turn-indicator").innerHTML = cur
    ? `<span>Tour de</span> <span class="pawn-3d" style="width:19px;height:19px;background:${colorHex(cur.color)}">${renderAvatarSvg(cur.avatar)}</span> <span style="color:${colorHex(cur.color)}">${escapeHtml(cur.name)}</span>${
        isMyTurn ? " <strong>(À vous)</strong>" : ""
      }`
    : "Partie terminée";

  const timerPill = $("turn-timer-pill");
  if (st.turn_deadline && st.status === "playing") {
    const left = Math.max(0, Math.ceil(st.turn_deadline - st.server_time));
    timerPill.textContent = `${left}s`;
    timerPill.classList.remove("hidden");
  } else {
    timerPill.classList.add("hidden");
  }

  const lastLog = st.logs?.[st.logs.length - 1];
  $("ticker-text").textContent = lastLog ? lastLog.text : "La partie démarre !";

  if (opts.hideActionControls) return;

  const diceBox = $("dice-display");
  const canRollNow = isMyTurn && st.phase === "roll" && cur && cur.jail_turns === 0;
  $("dice-arena").classList.toggle("can-roll", Boolean(canRollNow));

  if (st.last_dice?.values?.length) {
    const bonus = Boolean(st.last_dice.bonus);
    diceBox.innerHTML = st.last_dice.values.map((v) => buildCube3DHtml(v, bonus)).join("");
    $("dice-status-pill").textContent = canRollNow
      ? "Cliquer sur le dé ou [Espace]"
      : bonus
      ? "✨ LANCER BONUS !"
      : `Résultat : ${st.last_dice.total}`;
    $("dice-status-pill").classList.toggle("bonus", bonus && !canRollNow);
  } else {
    diceBox.innerHTML = buildCube3DHtml(6, false);
    $("dice-status-pill").textContent = canRollNow ? "Cliquer sur le dé ou [Espace]" : "Prêt à lancer";
    $("dice-status-pill").classList.remove("bonus");
  }

  renderActionCardSlot(st, isMyTurn, cur);
  renderActionBar(st, isMyTurn, cur);
  renderPowersBar(st, isMyTurn, cur);
}

function getBuildableCities(st, playerId) {
  const out = [];
  for (const sp of AppState.config.board) {
    if (sp.type !== "city") continue;
    const pr = st.properties[String(sp.index)];
    if (!pr || pr.owner !== playerId || pr.buildings >= 3) continue;
    const groupIdx = AppState.config.group_members[sp.group] || [];
    const hasMono = st.rules.build_without_monopoly || groupIdx.every((i) => st.properties[String(i)]?.owner === playerId);
    if (hasMono) out.push({ sp, pr });
  }
  return out;
}

function ownsAnyCity(st, playerId) {
  return AppState.config.board.some((sp) => sp.type === "city" && st.properties[String(sp.index)]?.owner === playerId);
}

function renderActionCardSlot(st, isMyTurn, cur) {
  const slot = $("action-card-slot");
  const pa = st.pending_action;

  if (st.phase === "buy_decision" && pa && isMyTurn) {
    const sp = AppState.config.board[pa.space_index];
    if (sp.type === "city") {
      const grp = AppState.config.color_groups[sp.group];
      const members = AppState.config.group_members[sp.group] || [];
      const ownedCount = members.filter((i) => st.properties[String(i)]?.owner === cur.id).length;
      slot.innerHTML = `
        <div class="deed-card">
          <div class="deed-card-head" style="background:${grp.hex};color:${grp.text}">
            <span>${sp.flag || ""} ${escapeHtml(sp.name)}</span>
            <span>$${sp.price}</span>
          </div>
          <div class="deed-card-body">
            <div class="deed-card-row"><span>Famille possédée</span><strong>${ownedCount} / ${members.length}</strong></div>
            <div class="deed-card-row"><span>Loyer base → Monopole</span><strong>$${sp.rents[0]} → $${sp.rents[1]}</strong></div>
          </div>
        </div>`;
      return;
    }
    slot.innerHTML = `
      <div class="deed-card">
        <div class="deed-card-head" style="background:#334155;color:#fff">
          <span>${escapeHtml(sp.name)}</span>
          <span>$${sp.price}</span>
        </div>
        <div class="deed-card-body">
          <div class="deed-card-row"><span>Service Public</span><strong>$50 × nb détenus</strong></div>
        </div>
      </div>`;
    return;
  }

  slot.innerHTML = "";
}

function renderActionBar(st, isMyTurn, cur) {
  const bar = $("action-bar");

  if (st.status === "finished") {
    bar.innerHTML = `<button class="btn-gold btn-sm" type="button" id="btn-show-podium">🏆 Classement final</button>`;
    $("btn-show-podium").addEventListener("click", showVictoryModal);
    return;
  }

  if (!isMyTurn || !cur) {
    bar.innerHTML = `<span class="muted">En attente de ${escapeHtml(cur?.name || "...")}...</span>`;
    return;
  }

  const pa = st.pending_action;
  const buildables = getBuildableCities(st, cur.id);
  const canOpenHouses = ["roll", "end_turn"].includes(st.phase) && ownsAnyCity(st, cur.id);
  const housesBtnHtml = canOpenHouses
    ? `<button class="btn-secondary btn-sm" type="button" id="act-open-houses">🏠 Maisons${
        buildables.length ? ` <span class="pill pill-emerald" style="padding:1px 6px">${buildables.length}</span>` : ""
      }</button>`
    : "";

  if (st.phase === "roll") {
    if (cur.jail_turns > 0) {
      bar.innerHTML = `
        <button class="btn-gold btn-sm" type="button" id="act-pay-jail">Payer caution ($150)</button>
        <button class="btn-secondary btn-sm" type="button" id="act-wait-jail">Attendre (${cur.jail_turns})</button>
        ${housesBtnHtml}
      `;
      $("act-pay-jail").addEventListener("click", () => sendAction("pay_jail"));
      $("act-wait-jail").addEventListener("click", () => sendAction("wait_jail"));
      $("act-open-houses")?.addEventListener("click", openHousesDrawer);
      return;
    }
    const diceTxt = st.rules.dice_mode === "one_die" ? "Lancer le dé" : "Lancer les 2 dés";
    bar.innerHTML = `
      <button class="btn-primary" type="button" id="act-roll">🎲 ${diceTxt}</button>
      ${housesBtnHtml}
    `;
    $("act-roll").addEventListener("click", () => sendAction("roll"));
    $("act-open-houses")?.addEventListener("click", openHousesDrawer);
    return;
  }

  if (st.phase === "buy_decision" && pa) {
    const sp = AppState.config.board[pa.space_index];
    bar.innerHTML = `
      <button class="btn-primary btn-sm" type="button" id="act-buy">Acheter ${escapeHtml(sp.name)} ($${pa.price})</button>
      <button class="btn-secondary btn-sm" type="button" id="act-decline">Passer</button>
    `;
    $("act-buy").addEventListener("click", () => sendAction("buy"));
    $("act-decline").addEventListener("click", () => sendAction("decline"));
    return;
  }

  if (st.phase === "takeover_decision" && pa) {
    const sp = AppState.config.board[pa.space_index];
    bar.innerHTML = `
      <button class="btn-gold btn-sm" type="button" id="act-takeover">OPA ${escapeHtml(sp.name)} ($${pa.cost})</button>
      <button class="btn-secondary btn-sm" type="button" id="act-skip-takeover">Ignorer</button>
    `;
    $("act-takeover").addEventListener("click", () => sendAction("takeover"));
    $("act-skip-takeover").addEventListener("click", () => sendAction("skip_takeover"));
    return;
  }

  if (st.phase === "debt_recovery") {
    bar.innerHTML = `
      <span class="pill" style="color:#ff958e">Cliquez sur une de vos cases pour vendre (80%)</span>
      <button class="btn-danger btn-sm" type="button" id="act-bankrupt">Faillite</button>
    `;
    $("act-bankrupt").addEventListener("click", () => sendAction("declare_bankruptcy"));
    return;
  }

  if (st.phase === "end_turn") {
    bar.innerHTML = `
      ${housesBtnHtml}
      <button class="btn-gold btn-sm" type="button" id="act-end-turn">Terminer le tour [Espace]</button>
    `;
    $("act-open-houses")?.addEventListener("click", openHousesDrawer);
    $("act-end-turn").addEventListener("click", () => sendAction("end_turn"));
    return;
  }

  if (st.phase === "swap_auction" || st.phase === "cash_auction") {
    bar.innerHTML = `<button class="btn-gold btn-sm" type="button" id="act-open-auction">Afficher l'enchère</button>`;
    $("act-open-auction").addEventListener("click", () => {
      AppState.drawerMinimized = false;
      AppState.lastDrawerKey = null;
      handleAutoOverlays();
    });
    return;
  }

  bar.innerHTML = "";
}

function renderPowersBar(st, isMyTurn, cur) {
  const me = playerById(st.viewer_id, st);
  const bar = $("chaos-powers-bar");
  if (!st.rules.chaos_powers || !me || !me.powers?.length || st.status !== "playing") {
    bar.classList.add("hidden");
    return;
  }
  bar.classList.remove("hidden");
  const canPlay = isMyTurn && st.phase === "roll" && cur?.id === me.id;
  bar.innerHTML = me.powers
    .map((pid, idx) => {
      const card = AppState.config.power_cards[pid];
      return `<button class="power-chip" type="button" data-power-id="${pid}" data-power-idx="${idx}" ${
        canPlay ? "" : "disabled"
      } title="${escapeHtml(card.description)}">${card.icon} ${escapeHtml(card.name)}</button>`;
    })
    .join("");

  bar.querySelectorAll("[data-power-id]").forEach((btn) =>
    btn.addEventListener("click", () => handlePowerClick(btn.dataset.powerId))
  );
}

function animateCashValue(el, pid, targetVal) {
  const startVal = AppState.displayedCash[pid] ?? targetVal;
  if (startVal === targetVal) {
    el.textContent = `$${targetVal.toLocaleString("fr-FR")}`;
    return;
  }
  AppState.displayedCash[pid] = targetVal;
  const t0 = performance.now();
  const dur = 420;
  const step = (now) => {
    const t = Math.min(1, (now - t0) / dur);
    const val = Math.round(startVal + (targetVal - startVal) * (1 - Math.pow(1 - t, 3)));
    el.textContent = `$${val.toLocaleString("fr-FR")}`;
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function renderSidebar(st = activeViewState()) {
  const goal = st.rules.win_goal || 5000;
  const me = playerById(st.viewer_id, st);
  const canTradeNow =
    st.status === "playing" &&
    st.rules.free_trading &&
    me &&
    !me.bankrupt &&
    me.id === st.current_player_id &&
    ["roll", "end_turn"].includes(st.phase);

  $("btn-open-trade").classList.toggle("hidden", !canTradeNow);

  $("players-sidebar").innerHTML = st.players
    .map((p) => {
      const isCur = p.id === st.current_player_id;
      const pct = Math.max(0, Math.min(100, Math.round((p.net_worth / goal) * 100)));

      const ownedSet = new Set(
        Object.entries(st.properties)
          .filter(([, pr]) => pr.owner === p.id)
          .map(([idx]) => Number(idx))
      );
      const groupPills = Object.entries(AppState.config.group_members)
        .map(([gid, members]) => {
          const count = members.filter((i) => ownedSet.has(i)).length;
          if (!count) return "";
          const isMono = count === members.length;
          const hex = AppState.config.color_groups[gid].hex;
          return `<span class="group-pill ${isMono ? "monopoly" : ""}"><span class="group-pill-dot" style="background:${hex}"></span>${count}/${members.length}${isMono ? "★" : ""}</span>`;
        })
        .join("");
      const pubCount = AppState.config.public_indices.filter((i) => ownedSet.has(i)).length;
      const pubPill = pubCount
        ? `<span class="group-pill"><span class="group-pill-dot" style="background:#94a3b8"></span>Pub ${pubCount}</span>`
        : "";

      const tradeBtn =
        canTradeNow && p.id !== me.id && !p.bankrupt
          ? `<button class="btn-secondary btn-xs" type="button" data-trade-target="${p.id}" title="Échanger avec ${escapeHtml(p.name)}">🤝</button>`
          : "";

      const tags = [
        p.is_bot ? "IA" : "",
        p.jail_turns > 0 ? `🔒${p.jail_turns}` : "",
        p.rent_shield ? "🛡️" : "",
        p.bankrupt ? "💀" : "",
      ]
        .filter(Boolean)
        .join(" ");

      return `
      <div class="player-card ${isCur ? "active" : ""} ${p.bankrupt ? "bankrupt" : ""}">
        <div class="player-card-top">
          <div class="player-card-name">
            <span class="pawn-3d" style="background:${colorHex(p.color)}">${renderAvatarSvg(p.avatar)}</span>
            <span>${escapeHtml(p.name)} <span class="muted">${tags}</span></span>
          </div>
          <div style="display:flex;align-items:center;gap:6px">
            ${tradeBtn}
            <div class="player-money">
              <div class="cash-white" data-cash-pid="${p.id}">$${p.cash.toLocaleString("fr-FR")}</div>
              <div class="nw-green">Val: $${p.net_worth.toLocaleString("fr-FR")}</div>
            </div>
          </div>
        </div>
        ${st.rules.win_goal > 0 ? `<div class="nw-bar"><div class="nw-bar-fill" style="width:${pct}%"></div></div>` : ""}
        ${groupPills || pubPill ? `<div class="player-groups-row">${groupPills}${pubPill}</div>` : ""}
      </div>`;
    })
    .join("");

  st.players.forEach((p) => {
    const el = $("players-sidebar").querySelector(`[data-cash-pid="${p.id}"]`);
    if (el) animateCashValue(el, p.id, p.cash);
  });

  $("players-sidebar").querySelectorAll("[data-trade-target]").forEach((btn) =>
    btn.addEventListener("click", () => openFreeTradeDrawer(btn.dataset.tradeTarget))
  );
}

function renderChat(st = activeViewState()) {
  const box = $("chat-messages");
  const chats = st.chat || [];
  if (chats.length) {
    const latestId = chats[chats.length - 1].id;
    if (latestId > AppState.lastChatSeen) {
      if (AppState.lastChatSeen > 0 && AppState.mobileTab !== "chat") {
        $("chat-unread-badge").classList.remove("hidden");
      }
      AppState.lastChatSeen = latestId;
    }
  }
  box.innerHTML = chats
    .map(
      (m) =>
        `<div><strong style="color:${colorHex(m.color)}">${escapeHtml(m.name)}:</strong> ${escapeHtml(m.text)}</div>`
    )
    .join("");
  box.scrollTop = box.scrollHeight;
}

/* ==================== CARTES VISUELLES & TIROIR SANS MASQUER LE PLATEAU ==================== */

function wouldCompleteGroup(st, playerId, spaceIndex) {
  const sp = AppState.config.board[spaceIndex];
  if (!sp || sp.type !== "city") return false;
  const members = AppState.config.group_members[sp.group] || [];
  const otherMembers = members.filter((i) => i !== spaceIndex);
  return otherMembers.length > 0 && otherMembers.every((i) => st.properties[String(i)]?.owner === playerId);
}

function renderVisualPropCard(spaceIndex, opts = {}) {
  const st = activeViewState();
  const sp = AppState.config.board[spaceIndex];
  const pState = st.properties[String(spaceIndex)] || {};
  const isCity = sp.type === "city";
  const grp = isCity ? AppState.config.color_groups[sp.group] : { name: "Public", hex: "#475569", text: "#ffffff" };
  const completes = opts.checkMonopolyFor ? wouldCompleteGroup(st, opts.checkMonopolyFor, spaceIndex) : false;
  const bCount = pState.buildings || 0;
  const tag = opts.interactive ? `button type="button"` : `div`;
  const endTag = opts.interactive ? `button` : `div`;
  const dataAttr = opts.dataAttr || "";

  return `
    <${tag} class="vprop-card ${opts.selected ? "selected" : ""}" ${dataAttr}>
      <div class="vprop-head" style="background:${grp.hex};color:${grp.text}">
        <span>${sp.flag ? sp.flag + " " : ""}${escapeHtml(sp.name)}</span>
        <span>$${sp.price}</span>
      </div>
      <div class="vprop-body">
        <div>${escapeHtml(grp.name)}</div>
        <div>Loyer : <strong>$${pState.current_rent || (isCity ? sp.rents[0] : sp.base_rent)}</strong>${
    bCount ? ` · ${"🏠".repeat(bCount)}` : ""
  }</div>
        ${completes ? `<span class="vprop-mono-tag">★ Complète votre couleur !</span>` : ""}
      </div>
    </${endTag}>`;
}

function openTradeDrawer(title, bodyHtml, { offers = [], requests = [], closable = false } = {}) {
  const drawer = $("trade-drawer");
  AppState.highlightOffers = offers;
  AppState.highlightRequests = requests;
  renderBoard(activeViewState());

  drawer.classList.toggle("minimized", AppState.drawerMinimized);
  drawer.innerHTML = `
    <div class="trade-drawer-head">
      <h4>${escapeHtml(title)}</h4>
      <div style="display:flex;gap:6px">
        <button class="btn-secondary btn-xs" type="button" id="td-toggle-min">${AppState.drawerMinimized ? "Agrandir" : "👁️ Voir plateau"}</button>
        ${closable ? `<button class="btn-icon" style="width:28px;height:28px" type="button" id="td-close">✕</button>` : ""}
      </div>
    </div>
    ${AppState.drawerMinimized ? "" : `<div id="td-body">${bodyHtml}</div>`}
  `;
  drawer.classList.remove("hidden");

  $("td-toggle-min").addEventListener("click", () => {
    AppState.drawerMinimized = !AppState.drawerMinimized;
    openTradeDrawer(title, bodyHtml, { offers, requests, closable });
  });
  $("td-close")?.addEventListener("click", () => closeTradeDrawer());
}

function closeTradeDrawer(silent = false) {
  const drawer = $("trade-drawer");
  if (drawer) {
    drawer.classList.add("hidden");
    drawer.innerHTML = "";
  }
  AppState.drawerMode = null;
  AppState.drawerMinimized = false;
  AppState.lastDrawerKey = null;
  if (AppState.highlightOffers.length || AppState.highlightRequests.length) {
    AppState.highlightOffers = [];
    AppState.highlightRequests = [];
    if (!silent && activeViewState() && activeViewState().status !== "lobby") {
      renderBoard(activeViewState());
    }
  }
}

function handleAutoOverlays() {
  const st = activeViewState();
  const meId = st.viewer_id;

  if (st.status === "finished") {
    closeTradeDrawer();
    const key = `finished_${st.version}`;
    if (AppState.lastModalKey !== key) {
      AppState.lastModalKey = key;
      showVictoryModal();
    }
    return;
  }

  if (st.pending_trade && st.pending_trade.to_id === meId) {
    const pt = st.pending_trade;
    const key = `trade_${pt.from_id}_${pt.offer_cash}_${pt.request_cash}_${pt.offer_props.join(",")}`;
    if (AppState.lastDrawerKey !== key) {
      AppState.lastDrawerKey = key;
      AppState.drawerMinimized = false;
      showIncomingTradeDrawer(pt);
    }
    return;
  }

  const pa = st.pending_action;
  if (st.phase === "cash_auction" && pa) {
    const key = `cash_auc_${pa.space_index}_${pa.highest_bid}_${pa.highest_bidder}_${pa.passed.length}`;
    if (AppState.lastDrawerKey !== key) {
      AppState.lastDrawerKey = key;
      showCashAuctionDrawer(pa);
    }
    return;
  }

  if (st.phase === "swap_auction" && pa) {
    const key = `swap_${pa.stage}_${pa.offered_space}_${pa.responded.length}`;
    if (AppState.lastDrawerKey !== key) {
      AppState.lastDrawerKey = key;
      showSwapAuctionDrawer(pa);
    }
    return;
  }

  if (AppState.drawerMode === "houses") {
    openHousesDrawer();
    return;
  }

  if (!AppState.drawerMode) {
    closeTradeDrawer();
  }
}

function showSwapAuctionDrawer(pa) {
  const st = activeViewState();
  const meId = st.viewer_id;
  const initPlayer = playerById(pa.initiator_id, st);

  if (pa.stage === "choose_property") {
    if (meId !== pa.initiator_id) {
      openTradeDrawer("🔨 Enchères d'échange", `<p class="muted">${escapeHtml(initPlayer.name)} choisit une carte à mettre en jeu…</p>`);
      return;
    }
    const myProps = Object.entries(st.properties)
      .filter(([, pr]) => pr.owner === meId)
      .map(([idx]) => Number(idx));
    openTradeDrawer(
      "🔨 Enchères Plato (+$100 chacun)",
      `<p class="muted" style="margin:0">Choisissez votre carte à proposer en échange :</p>
       <div class="vprop-grid">
         ${myProps.map((idx) => renderVisualPropCard(idx, { interactive: true, dataAttr: `data-swap-pick="${idx}"` })).join("")}
       </div>
       <div class="modal-actions"><button class="btn-secondary btn-sm" type="button" id="swap-cancel-btn">Annuler</button></div>`,
      { offers: myProps }
    );
    $("td-body")?.querySelectorAll("[data-swap-pick]").forEach((btn) =>
      btn.addEventListener("click", () => sendAction("swap_select", { space_index: Number(btn.dataset.swapPick) }))
    );
    $("swap-cancel-btn")?.addEventListener("click", () => sendAction("swap_cancel"));
    return;
  }

  const offeredIdx = Number(pa.offered_space);
  if (pa.stage === "collect_offers") {
    const canOffer = pa.eligible_bidders.includes(meId) && !pa.responded.includes(meId);
    if (!canOffer) {
      openTradeDrawer(
        "🔨 Enchères d'échange",
        `<div style="max-width:210px">${renderVisualPropCard(offeredIdx)}</div>
         <p class="muted" style="margin:0">${escapeHtml(initPlayer.name)} propose cette carte · Offres reçues (${pa.responded.length}/${pa.eligible_bidders.length})…</p>`,
        { offers: [offeredIdx] }
      );
      return;
    }
    const myProps = Object.entries(st.properties)
      .filter(([, pr]) => pr.owner === meId)
      .map(([idx]) => Number(idx));
    openTradeDrawer(
      "🔨 Proposer une carte en échange (+$100)",
      `<p class="muted" style="margin:0">${escapeHtml(initPlayer.name)} offre cette carte :</p>
       <div style="max-width:210px">${renderVisualPropCard(offeredIdx, { checkMonopolyFor: meId })}</div>
       <p class="muted" style="margin:4px 0 0">Choisissez la vôtre à échanger :</p>
       <div class="vprop-grid">
         ${myProps.map((idx) => renderVisualPropCard(idx, { interactive: true, dataAttr: `data-swap-off="${idx}"` })).join("")}
       </div>
       <div class="modal-actions"><button class="btn-secondary btn-sm" type="button" id="swap-pass-btn">Passer</button></div>`,
      { offers: [offeredIdx], requests: myProps }
    );
    $("td-body")?.querySelectorAll("[data-swap-off]").forEach((btn) =>
      btn.addEventListener("click", () => sendAction("swap_offer", { space_index: Number(btn.dataset.swapOff) }))
    );
    $("swap-pass-btn")?.addEventListener("click", () => sendAction("swap_offer", { pass: true }));
    return;
  }

  if (pa.stage === "choose_offer") {
    const offerIndices = Object.values(pa.offers).map(Number);
    if (meId !== pa.initiator_id) {
      openTradeDrawer(
        "🔨 Choix final",
        `<p class="muted">${escapeHtml(initPlayer.name)} compare les cartes proposées…</p>`,
        { offers: [offeredIdx], requests: offerIndices }
      );
      return;
    }
    const cardsHtml = Object.entries(pa.offers)
      .map(([pid, sIdx]) => {
        const p = playerById(pid, st);
        const idx = Number(sIdx);
        return `
          <div style="display:flex;flex-direction:column;gap:4px">
            ${renderVisualPropCard(idx, { checkMonopolyFor: meId })}
            <button class="btn-primary btn-xs" type="button" data-swap-acc="${pid}">Échanger avec ${escapeHtml(p.name)} (+$100)</button>
          </div>`;
      })
      .join("");
    openTradeDrawer(
      "🔨 Choisissez l'échange (+$100 chacun)",
      `<div class="swap-compare-row">
         <div>
           <div class="muted" style="margin-bottom:4px">Votre carte :</div>
           ${renderVisualPropCard(offeredIdx)}
         </div>
         <div style="font-size:1.3rem;font-weight:900">⇄</div>
         <div class="vprop-grid">${cardsHtml}</div>
       </div>
       <div class="modal-actions"><button class="btn-secondary btn-sm" type="button" id="swap-cancel-btn">Refuser tout</button></div>`,
      { offers: [offeredIdx], requests: offerIndices }
    );
    $("td-body")?.querySelectorAll("[data-swap-acc]").forEach((btn) =>
      btn.addEventListener("click", () => sendAction("swap_accept", { player_id: btn.dataset.swapAcc }))
    );
    $("swap-cancel-btn")?.addEventListener("click", () => sendAction("swap_cancel"));
  }
}

function showCashAuctionDrawer(pa) {
  const st = activeViewState();
  const meId = st.viewer_id;
  const idx = Number(pa.space_index);
  const sp = AppState.config.board[idx];
  const leader = pa.highest_bidder ? playerById(pa.highest_bidder, st) : null;
  const minNext = pa.highest_bidder ? pa.highest_bid + 10 : pa.min_opening_bid;
  const isEligible = pa.eligible.includes(meId) && !pa.passed.includes(meId) && pa.highest_bidder !== meId;

  openTradeDrawer(
    `🔨 Enchère Cash — ${sp.name}`,
    `<div style="max-width:220px">${renderVisualPropCard(idx, { checkMonopolyFor: meId })}</div>
     <p style="margin:0">Meilleure offre : <strong>${
       leader ? `$${pa.highest_bid} (${escapeHtml(leader.name)})` : `Ouverture $${pa.min_opening_bid}`
     }</strong></p>
     <div class="modal-actions">
       ${
         isEligible
           ? `<button class="btn-primary btn-sm" type="button" data-bid="${minNext}">Enchérir $${minNext}</button>
              <button class="btn-gold btn-sm" type="button" data-bid="${minNext + 20}">Enchérir $${minNext + 20}</button>
              <button class="btn-secondary btn-sm" type="button" id="bid-pass-btn">Passer</button>`
           : `<span class="muted">${pa.highest_bidder === meId ? "Vous êtes en tête !" : "En attente des autres…"}</span>`
       }
     </div>`,
    { offers: [idx] }
  );

  $("td-body")?.querySelectorAll("[data-bid]").forEach((btn) =>
    btn.addEventListener("click", () => sendAction("bid", { amount: Number(btn.dataset.bid) }))
  );
  $("bid-pass-btn")?.addEventListener("click", () => sendAction("pass_bid"));
}

function openFreeTradeDrawer(preselectedId = null) {
  const st = activeViewState();
  const me = playerById(st.viewer_id, st);
  const others = st.players.filter((p) => p.id !== me.id && !p.bankrupt);
  if (!others.length) return;

  AppState.drawerMode = "free_trade";
  AppState.drawerMinimized = false;
  let targetId = preselectedId || AppState.freeTradeTarget || others[0].id;
  if (!others.some((o) => o.id === targetId)) targetId = others[0].id;
  let selectedOffer = [];
  let selectedRequest = [];

  const renderDrawer = () => {
    AppState.freeTradeTarget = targetId;
    const myProps = Object.entries(st.properties)
      .filter(([, pr]) => pr.owner === me.id)
      .map(([i]) => Number(i));
    const theirProps = Object.entries(st.properties)
      .filter(([, pr]) => pr.owner === targetId)
      .map(([i]) => Number(i));

    openTradeDrawer(
      "🤝 Échange libre (plateau visible)",
      `<div style="display:flex;align-items:center;gap:8px">
         <span class="muted">Avec :</span>
         <select id="tr-target" class="input input-sm" style="max-width:220px">
           ${others.map((o) => `<option value="${o.id}" ${o.id === targetId ? "selected" : ""}>${escapeHtml(o.name)} ($${o.cash})</option>`).join("")}
         </select>
       </div>
       <div class="trade-cols">
         <div>
           <strong style="font-size:0.8rem">Vous donnez :</strong>
           <input id="tr-offer-cash" class="input input-sm" type="number" min="0" value="0" placeholder="Cash $" style="margin:4px 0 6px" />
           <div class="vprop-grid">
             ${
               myProps
                 .map((i) =>
                   renderVisualPropCard(i, {
                     interactive: true,
                     selected: selectedOffer.includes(i),
                     dataAttr: `data-tr-off="${i}"`,
                   })
                 )
                 .join("") || `<span class="muted">Aucun terrain</span>`
             }
           </div>
         </div>
         <div>
           <strong style="font-size:0.8rem">Vous demandez :</strong>
           <input id="tr-req-cash" class="input input-sm" type="number" min="0" value="0" placeholder="Cash $" style="margin:4px 0 6px" />
           <div class="vprop-grid">
             ${
               theirProps
                 .map((i) =>
                   renderVisualPropCard(i, {
                     interactive: true,
                     selected: selectedRequest.includes(i),
                     checkMonopolyFor: me.id,
                     dataAttr: `data-tr-req="${i}"`,
                   })
                 )
                 .join("") || `<span class="muted">Aucun terrain</span>`
             }
           </div>
         </div>
       </div>
       <div class="modal-actions">
         <button class="btn-primary btn-sm" type="button" id="tr-send">Envoyer l'offre</button>
       </div>`,
      { offers: selectedOffer, requests: selectedRequest, closable: true }
    );

    $("tr-target")?.addEventListener("change", (e) => {
      targetId = e.target.value;
      selectedRequest = [];
      renderDrawer();
    });
    $("td-body")?.querySelectorAll("[data-tr-off]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.trOff);
        selectedOffer = selectedOffer.includes(idx) ? selectedOffer.filter((x) => x !== idx) : [...selectedOffer, idx];
        renderDrawer();
      })
    );
    $("td-body")?.querySelectorAll("[data-tr-req]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.trReq);
        selectedRequest = selectedRequest.includes(idx) ? selectedRequest.filter((x) => x !== idx) : [...selectedRequest, idx];
        renderDrawer();
      })
    );
    $("tr-send")?.addEventListener("click", async () => {
      await sendAction("propose_trade", {
        to_id: targetId,
        offer_cash: Number($("tr-offer-cash")?.value || 0),
        request_cash: Number($("tr-req-cash")?.value || 0),
        offer_props: selectedOffer,
        request_props: selectedRequest,
      });
      closeTradeDrawer();
    });
  };

  renderDrawer();
}

function showIncomingTradeDrawer(pt) {
  const st = activeViewState();
  const from = playerById(pt.from_id, st);
  const offCards = pt.offer_props.map((i) => renderVisualPropCard(i, { checkMonopolyFor: st.viewer_id })).join("");
  const reqCards = pt.request_props.map((i) => renderVisualPropCard(i)).join("");

  openTradeDrawer(
    `🤝 Offre d'échange de ${from.name}`,
    `<div class="trade-cols">
       <div>
         <strong>Vous recevez (+$${pt.offer_cash}) :</strong>
         <div class="vprop-grid" style="margin-top:6px">${offCards || `<span class="muted">Aucun terrain</span>`}</div>
       </div>
       <div>
         <strong>Vous donnez (-$${pt.request_cash}) :</strong>
         <div class="vprop-grid" style="margin-top:6px">${reqCards || `<span class="muted">Aucun terrain</span>`}</div>
       </div>
     </div>
     <div class="modal-actions">
       <button class="btn-primary btn-sm" type="button" id="tr-acc">✅ Accepter</button>
       <button class="btn-danger btn-sm" type="button" id="tr-dec">❌ Refuser</button>
     </div>`,
    { offers: pt.request_props, requests: pt.offer_props }
  );

  $("tr-acc")?.addEventListener("click", async () => {
    await sendAction("respond_trade", { accept: true });
    closeTradeDrawer();
  });
  $("tr-dec")?.addEventListener("click", async () => {
    await sendAction("respond_trade", { accept: false });
    closeTradeDrawer();
  });
}

function openHousesDrawer() {
  const st = activeViewState();
  const me = playerById(st.viewer_id, st);
  if (!me) return;
  AppState.drawerMode = "houses";
  AppState.drawerMinimized = false;

  const isMyTurn = st.viewer_id === st.current_player_id && ["roll", "end_turn"].includes(st.phase);
  const myCityIds = AppState.config.board
    .filter((sp) => sp.type === "city" && st.properties[String(sp.index)]?.owner === me.id)
    .map((sp) => sp.index);

  const blocksHtml = Object.entries(AppState.config.group_members)
    .map(([gid, members]) => {
      const ownedHere = members.filter((i) => st.properties[String(i)]?.owner === me.id);
      if (!ownedHere.length) return "";
      const grp = AppState.config.color_groups[gid];
      const missing = members.filter((i) => st.properties[String(i)]?.owner !== me.id);
      const hasMono = st.rules.build_without_monopoly || missing.length === 0;

      const citiesRows = ownedHere
        .map((idx) => {
          const sp = AppState.config.board[idx];
          const pr = st.properties[String(idx)];
          const b = pr.buildings || 0;
          const nextRent = b < 3 ? sp.rents[b + 2] : sp.rents[4];
          let actionBtn = "";
          if (b >= 3) {
            actionBtn = `<span class="pill pill-gold">3/3 Max</span>`;
          } else if (!hasMono) {
            actionBtn = `<span class="muted">Famille incomplète</span>`;
          } else if (!isMyTurn) {
            actionBtn = `<span class="muted">Attendre votre tour</span>`;
          } else {
            const disabled = me.cash < pr.build_cost ? "disabled" : "";
            actionBtn = `<button class="btn-primary btn-xs" type="button" data-build-city="${idx}" ${disabled}>+1 Maison ($${pr.build_cost}) → $${nextRent}</button>`;
          }
          return `
            <div class="house-city-row">
              <span>${sp.flag || ""} <strong>${escapeHtml(sp.name)}</strong> (${"🏠".repeat(b) || "0/3"})</span>
              ${actionBtn}
            </div>`;
        })
        .join("");

      const statusTxt = hasMono
        ? `<span style="color:#30d158">✅ Famille complète (${ownedHere.length}/${members.length})</span>`
        : `<span style="color:#ffd60a">Il manque : ${missing.map((i) => AppState.config.board[i].name).join(", ")}</span>`;

      return `
        <div class="house-family-box">
          <div class="house-family-head">
            <span style="display:flex;align-items:center;gap:6px"><span class="group-pill-dot" style="background:${grp.hex};width:12px;height:12px"></span>${escapeHtml(grp.name)}</span>
            ${statusTxt}
          </div>
          ${citiesRows}
        </div>`;
    })
    .join("");

  openTradeDrawer(
    "🏠 Construire des maisons",
    blocksHtml || `<p class="muted">Vous ne possédez aucune ville pour le moment.</p>`,
    { offers: myCityIds, closable: true }
  );

  $("td-body")?.querySelectorAll("[data-build-city]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      await sendAction("build", { space_index: Number(btn.dataset.buildCity) });
      playTone(640, 0.1);
    })
  );
}

/* ==================== MODALES SECONDAIRES (FICHE TERRAIN, POUVOIRS, RÈGLES, VICTOIRE) ==================== */

function openModal(title, html) {
  $("modal-title").textContent = title;
  $("modal-body").innerHTML = html;
  $("modal-backdrop").classList.remove("hidden");
}

function closeModal() {
  $("modal-backdrop").classList.add("hidden");
}

function showHistoryModal() {
  const st = activeViewState();
  const logsHtml = (st.logs || [])
    .slice()
    .reverse()
    .map((l) => `<div class="log-line log-${l.kind}">[T${l.round}] ${escapeHtml(l.text)}</div>`)
    .join("");
  openModal("📜 Historique de la partie", `<div class="history-list">${logsHtml || "<span class='muted'>Aucun événement.</span>"}</div>`);
}

function showSpaceModal(spaceIndex) {
  const st = activeViewState();
  const sp = AppState.config.board[spaceIndex];
  const pState = st.properties[String(spaceIndex)];
  const owner = pState?.owner ? playerById(pState.owner, st) : null;
  const me = playerById(st.viewer_id, st);
  const isMine = owner && owner.id === st.viewer_id;
  const isMyTurn = st.viewer_id === st.current_player_id;

  if (sp.type !== "city" && sp.type !== "public") {
    openModal(
      sp.name,
      `<p>${escapeHtml(sp.subtitle || "Case spéciale du plateau.")}</p>
       ${sp.type === "start" && st.rules.tax_jackpot ? `<p>Cagnotte actuelle : <strong>$${st.jackpot}</strong></p>` : ""}`
    );
    return;
  }

  let rentRows = "";
  let missingNotice = "";
  let canBuildNow = false;

  if (sp.type === "city") {
    const labels = ["Base", "Monopole (toute la couleur)", "1 maison 🏠", "2 maisons 🏠🏠", "3 maisons 🏠🏠🏠"];
    const lvl = pState.buildings > 0 ? pState.buildings + 1 : 0;
    rentRows = sp.rents
      .map(
        (r, i) =>
          `<tr class="${owner && lvl === i ? "highlight" : ""}"><td>${labels[i]}</td><td style="text-align:right">$${r}</td></tr>`
      )
      .join("");
    rentRows += `<tr><td>Coût par maison</td><td style="text-align:right">$${pState.build_cost}</td></tr>`;

    if (isMine) {
      const members = AppState.config.group_members[sp.group] || [];
      const missing = members.filter((i) => st.properties[String(i)]?.owner !== me.id);
      const hasMono = st.rules.build_without_monopoly || missing.length === 0;
      if (pState.buildings >= 3) {
        missingNotice = "Maximum de 3 maisons atteint sur cette ville.";
      } else if (!hasMono) {
        missingNotice = `Pour construire : possédez toute la couleur (il manque ${missing.map((i) => AppState.config.board[i].name).join(", ")}).`;
      } else if (!isMyTurn || !["roll", "end_turn"].includes(st.phase) || AppState.presenting) {
        missingNotice = "Vous pourrez construire pendant votre tour (avant ou après avoir lancé).";
      } else if (me.cash < pState.build_cost) {
        missingNotice = `Fonds insuffisants ($${pState.build_cost} requis).`;
      } else {
        canBuildNow = true;
      }
    }
  } else {
    rentRows = [1, 2, 3, 4]
      .map((n) => `<tr><td>${n} propriété(s) publique(s)</td><td style="text-align:right">$${sp.base_rent * n}</td></tr>`)
      .join("");
  }

  const sellVal = Math.round((sp.price + (pState.buildings || 0) * (sp.build_cost || 0)) * 0.8);
  const shieldCost = Math.round(sp.price * 0.3);

  let btns = "";
  if (isMine) {
    if (canBuildNow) {
      btns += `<button class="btn-primary" type="button" id="mod-build">🏠 Construire 1 maison ($${pState.build_cost})</button>`;
    }
    if (isMyTurn && !AppState.presenting) {
      if (st.rules.hostile_takeover && sp.type === "city" && !pState.shield && ["roll", "end_turn"].includes(st.phase)) {
        btns += `<button class="btn-gold" type="button" id="mod-shield">🛡️ Bouclier Anti-OPA ($${shieldCost})</button>`;
      }
      if (["roll", "end_turn", "debt_recovery"].includes(st.phase)) {
        btns += `<button class="btn-danger" type="button" id="mod-sell">Vendre à 80% (+$${sellVal})</button>`;
      }
    }
  }

  openModal(
    `${sp.flag ? sp.flag + " " : ""}${sp.name}`,
    `<p>Prix : <strong>$${sp.price}</strong> · Propriétaire : <strong style="color:${
      owner ? colorHex(owner.color) : "#94a3b8"
    }">${owner ? escapeHtml(owner.name) : "Libre (Banque)"}</strong></p>
     ${owner && pState.current_rent ? `<p>Loyer effectif : <strong class="nw-green">$${pState.current_rent}</strong></p>` : ""}
     <table class="rent-table">${rentRows}</table>
     ${missingNotice ? `<p class="muted" style="margin-top:8px">${escapeHtml(missingNotice)}</p>` : ""}
     <div class="modal-actions">${btns}</div>`
  );

  $("mod-build")?.addEventListener("click", async () => {
    await sendAction("build", { space_index: spaceIndex });
    closeModal();
  });
  $("mod-shield")?.addEventListener("click", async () => {
    await sendAction("buy_shield", { space_index: spaceIndex });
    closeModal();
  });
  $("mod-sell")?.addEventListener("click", async () => {
    await sendAction("sell", { space_index: spaceIndex });
    closeModal();
  });
}

function handlePowerClick(powerId) {
  const st = activeViewState();
  const card = AppState.config.power_cards[powerId];
  if (!card.needs_target) {
    sendAction("use_power", { power_id: powerId });
    return;
  }
  if (card.needs_target === "number") {
    openModal(
      `${card.icon} ${card.name}`,
      `<p>${escapeHtml(card.description)}</p>
       <div class="modal-actions">${[1, 2, 3, 4, 5, 6]
         .map((n) => `<button class="btn-primary btn-sm" type="button" data-dice-val="${n}">Dé = ${n}</button>`)
         .join("")}</div>`
    );
    $("modal-body").querySelectorAll("[data-dice-val]").forEach((b) =>
      b.addEventListener("click", async () => {
        await sendAction("use_power", { power_id: powerId, value: Number(b.dataset.diceVal) });
        closeModal();
      })
    );
    return;
  }

  let targets = [];
  if (card.needs_target === "enemy_built_city") {
    targets = AppState.config.board.filter((sp) => {
      const pr = st.properties[String(sp.index)];
      return sp.type === "city" && pr?.owner && pr.owner !== st.viewer_id && pr.buildings > 0;
    });
  } else if (card.needs_target === "own_city") {
    targets = AppState.config.board.filter((sp) => {
      const pr = st.properties[String(sp.index)];
      return sp.type === "city" && pr?.owner === st.viewer_id;
    });
  } else if (card.needs_target === "flight_space") {
    targets = AppState.config.board.filter((sp) => {
      const pr = st.properties[String(sp.index)];
      return sp.type === "auction" || ((sp.type === "city" || sp.type === "public") && !pr?.owner);
    });
  }

  if (!targets.length) {
    showToast("Aucune cible valide disponible actuellement.", true);
    return;
  }
  openModal(
    `${card.icon} ${card.name}`,
    `<p>${escapeHtml(card.description)}</p>
     <div class="modal-actions">${targets
       .map((sp) => `<button class="btn-gold btn-sm" type="button" data-pow-target="${sp.index}">${escapeHtml(sp.name)}</button>`)
       .join("")}</div>`
  );
  $("modal-body").querySelectorAll("[data-pow-target]").forEach((b) =>
    b.addEventListener("click", async () => {
      await sendAction("use_power", { power_id: powerId, space_index: Number(b.dataset.powTarget) });
      closeModal();
    })
  );
}

function showRulesModal() {
  const st = activeViewState();
  const r = st.rules;
  const m = AppState.config.game_modes[r.mode];
  openModal(
    `Règles — ${m.icon} ${m.name}`,
    `<p>${escapeHtml(m.description)}</p>
     <table class="rent-table">
       <tr><td>Plateau</td><td><strong>8×8 (28 cases · sens horaire · 1 Chance)</strong></td></tr>
       <tr><td>Objectif Valeur Nette</td><td><strong>${r.win_goal > 0 ? "$" + r.win_goal : "Dernier survivant"}</strong></td></tr>
       <tr><td>Limite de tours</td><td><strong>${r.max_rounds > 0 ? r.max_rounds : "Illimitée"}</strong></td></tr>
       <tr><td>Dés</td><td><strong>${r.dice_mode === "one_die" ? "1 Dé (6 = rejouer)" : "2 Dés (double = rejouer)"}</strong></td></tr>
       <tr><td>Salaire Départ</td><td><strong>$${r.salary}</strong></td></tr>
       <tr><td>Limite de découvert</td><td><strong>$${r.debt_limit}</strong></td></tr>
       <tr><td>Revente à la banque</td><td><strong>80% de la valeur investie</strong></td></tr>
       <tr><td>Loyers en Prison</td><td><strong>${r.jail_rent_collection ? "Actifs (Plato)" : "Suspendus"}</strong></td></tr>
     </table>`
  );
}

function showVictoryModal() {
  const st = activeViewState();
  const ranked = [...st.players].sort((a, b) => {
    if (a.bankrupt !== b.bankrupt) return a.bankrupt ? 1 : -1;
    return b.net_worth - a.net_worth;
  });
  const winner = playerById(st.winner_id, st);
  const isHost = st.viewer_id === st.host_id;
  openModal(
    "🏆 Partie Terminée !",
    `<p><strong>${escapeHtml(winner?.name || "")}</strong> remporte la victoire !</p>
     <p class="muted">${escapeHtml(st.win_reason || "")}</p>
     <table class="rent-table">
       ${ranked
         .map(
           (p, i) =>
             `<tr class="${i === 0 ? "highlight" : ""}"><td>#${i + 1} ${escapeHtml(p.name)}</td><td style="text-align:right">${
               p.bankrupt ? "💀 Faillite" : `$${p.net_worth.toLocaleString("fr-FR")}`
             }</td></tr>`
         )
         .join("")}
     </table>
     ${isHost ? `<div class="modal-actions"><button class="btn-primary" type="button" id="btn-replay-lobby">Rejouer (retour au salon)</button></div>` : ""}`
  );
  $("btn-replay-lobby")?.addEventListener("click", async () => {
    const res = await apiFetch(`/api/rooms/${AppState.roomCode}/restart`, { method: "POST", body: "{}" });
    if (res.state) applyState(res.state);
  });
}

document.addEventListener("DOMContentLoaded", initApp);
