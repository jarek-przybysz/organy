/* Klient gry Bardzo Ostry Dyżur (Organ ATTACK! Online) */
"use strict";

const $app = document.getElementById("app");
let S = null;               // ostatni widok stanu z serwera
let session = null;         // {room, pid, token}
let polling = false;
let clockOffset = 0;        // czas serwera - czas lokalny
let sel = { card: null, cure: [], discard: [], discardMode: false, audit: {}, research: null };
let lastAnimEventV = 0;     // ostatni animowany event
let hadPending = false;     // czy przed chwilą karta była już na stole
let info = { lan: [], port: location.port };
let catalogCache = null;    // pełny katalog kart z /api/catalog

const CAT_STYLE = {
  affliction: { label: "SCHORZENIE", icon: "🦠" },
  wild: { label: "DZIKA", icon: "Ⓦ" },
  instant: { label: "NATYCHMIASTOWA", icon: "🔥" },
  cure: { label: "LECZENIE", icon: "💧" },
  resistance: { label: "ODPORNOŚĆ", icon: "🛡️" },
  tactical: { label: "TAKTYCZNA", icon: "♟️" },
  bureaucracy: { label: "BIUROKRACJA", icon: "📋" },
  poison: { label: "ZATRUCIE", icon: "☠️" },
};

const MODE_LABEL = {
  normal: "NORMALNA",
  advanced: "ZAAWANSOWANA",
  custom: "WŁASNA",
};

// ------------------------------------------------------------------ pomocnicze
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const OI = k => (S && S.organ_info && S.organ_info[k]) || { name: k, en: k, emoji: "?", color: "#555", img: "/cards/back_organ.jpg" };
const me = () => S && S.players.find(p => p.id === S.you);
const playerById = id => S && S.players.find(p => p.id === id);

function resetSel() {
  sel = { card: null, cure: [], discard: [], discardMode: false, audit: {}, research: null };
}

function toast(msg, bad) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = "show" + (bad ? " bad" : "");
  clearTimeout(t._h);
  t._h = setTimeout(() => t.className = "", 3000);
}

function roomFromUrl() {
  const q = new URLSearchParams(location.search).get("room");
  if (q) return q.toUpperCase();
  const m = location.pathname.match(/^\/r\/([A-Za-z]{4})/);
  return m ? m[1].toUpperCase() : "";
}
function saveSession() { localStorage.setItem("oa_session_" + session.room, JSON.stringify(session)); localStorage.setItem("oa_last", session.room); }
function loadSession(room) { try { return JSON.parse(localStorage.getItem("oa_session_" + room)); } catch { return null; } }
function shareLink(base) { return (base || location.origin) + "/r/" + session.room; }
function secondsLeft(deadline) { return Math.max(0, Math.ceil(deadline - (Date.now() / 1000 + clockOffset))); }

const NGROK_HDR = { "ngrok-skip-browser-warning": "1" };

async function api(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json", ...NGROK_HDR }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: "Błąd serwera" }));
  if (!r.ok) throw new Error(j.error || "Żądanie nie powiodło się");
  return j;
}
async function act(action, data = {}) {
  try {
    await api("/api/action", { ...session, action, data });
    resetSel();
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ long polling
async function poll() {
  if (polling) return;
  polling = true;
  let since = -1;
  while (session) {
    try {
      const q = new URLSearchParams({ room: session.room, pid: session.pid, token: session.token, since });
      const r = await fetch("/api/state?" + q, { headers: NGROK_HDR });
      const j = await r.json();
      if (!r.ok) {
        toast(j.error, true);
        if (/nie należysz|nie znaleziono|not in this room|not found/i.test(j.error)) {
          localStorage.removeItem("oa_session_" + session.room);
          session = null; S = null; renderHome(); break;
        }
        await new Promise(res => setTimeout(res, 2000)); continue;
      }
      clockOffset = j.now - Date.now() / 1000;
      const changed = !S || S.version !== j.version;
      const prevPending = !!(S && S.pending);
      S = j;
      if (j.catalog) catalogCache = j.catalog;
      since = j.version;
      if (changed) {
        hadPending = prevPending;
        validateSelection();
        render();
        checkFlightAnimation();
      }
    } catch (e) {
      await new Promise(res => setTimeout(res, 1500));
    }
  }
  polling = false;
}

setInterval(() => {
  if (S && (S.pending || S.prompt || S.poison || S.audit || S.research)) {
    document.querySelectorAll("[data-deadline]").forEach(el => el.textContent = secondsLeft(+el.dataset.deadline) + "s");
  }
}, 300);

function isTableFree() {
  return S && S.phase === "play" && !S.pending && !S.prompt && !S.audit && !S.research && !S.poison;
}
function isMyTurnFree() {
  return isTableFree() && S.turn === S.you && !S.turn_over;
}
function canActWithSelected() {
  if (!isTableFree()) return false;
  const c = selectedCard();
  return !!(c && c.playable && (S.turn === S.you && !S.turn_over || c.instant));
}

function validateSelection() {
  if (!S || !S.hand) return;
  const uids = new Set(S.hand.map(c => c.uid));
  if (sel.card && !uids.has(sel.card)) sel.card = null;
  if (sel.card) {
    const c = S.hand.find(x => x.uid === sel.card);
    if (!c || !c.playable) sel.card = null;
  }
  sel.discard = sel.discard.filter(u => uids.has(u));
  if (!S.audit || S.audit.actor !== S.you) sel.audit = {};
  if (!S.research || S.research.actor !== S.you) sel.research = null;
  if (!isMyTurnFree()) { sel.cure = []; sel.discardMode = false; }
}

function clockwiseOpponents() {
  const ps = S.players;
  const idx = ps.findIndex(p => p.id === S.you);
  if (idx < 0) return ps;
  return [...ps.slice(idx + 1), ...ps.slice(0, idx)];
}

// ------------------------------------------------------------------ ekran główny
function renderHome(errMsg) {
  const room = roomFromUrl();
  const name = localStorage.getItem("oa_name") || "";
  $app.innerHTML = `
  <div class="home">
    <div class="logo">
      <div class="l1">Bardzo Ostry</div>
      <div class="l2">DYŻUR!</div>
      <div class="l3">Organ ATTACK! — oryginalne karty, rodzinna gra w usuwanie organów</div>
    </div>
    <div class="hero-cards">
      <img src="/cards/organ_heart.jpg" alt="Serce">
      <img src="/cards/organ_brain.jpg" alt="Mózg">
      <img src="/cards/love.jpg" alt="Miłość!">
      <img src="/cards/immunity_boost.jpg" alt="Wzmocnienie Odporności!">
      <img src="/cards/organ_wild.jpg" alt="Dziki Organ">
    </div>
    <div class="panel home-panel">
      <label>Twoje imię / nick<input id="name" maxlength="16" placeholder="np. Dr Jarek" value="${esc(name)}"></label>
      ${room ? `
        <h3>Dołącz do pokoju <span class="code">${esc(room)}</span></h3>
        <button class="big" onclick="joinRoom('${esc(room)}')">Dołącz do gry</button>
        <p class="muted center">albo <a href="/">utwórz własny pokój</a></p>
      ` : `
        <h3>Utwórz pokój</h3>
        <div class="modes">
          <button class="mode-btn" onclick="createRoom('normal')">
            <b>🩺 Gra Normalna</b>
            <span>24 organy, 102 oryginalne karty, 2 schorzenia usuwają organ, dobierasz do 5 kart, wszystkie karty Dzikie i Natychmiastowe 🔥.</span>
          </button>
          <button class="mode-btn adv" onclick="createRoom('advanced')">
            <b>☠️ Gra Zaawansowana</b>
            <span>3 schorzenia usuwają organ, bez kart Dzikich, zagrywasz WSZYSTKIE możliwe karty tury, dobierasz dopiero po opróżnieniu ręki.</span>
          </button>
        </div>
        <h3>Dołącz przez kod pokoju</h3>
        <div class="row">
          <input id="code" maxlength="4" placeholder="ABCD" style="text-transform:uppercase" onkeydown="if(event.key==='Enter')joinRoom(this.value)">
          <button onclick="joinRoom(document.getElementById('code').value)">Dołącz</button>
        </div>
      `}
      ${errMsg ? `<p class="err">${esc(errMsg)}</p>` : ""}
      <p class="center"><a href="#" onclick="showRules('rules');return false">📖 Zasady gry</a> · <a href="#" onclick="showRules('gallery');return false">🃏 Galeria wszystkich kart (108)</a></p>
    </div>
  </div>`;
}

function getName() {
  const n = (document.getElementById("name").value || "").trim();
  if (!n) { toast("Wpisz najpierw swoje imię", true); return null; }
  localStorage.setItem("oa_name", n); return n;
}
async function createRoom(mode) {
  const name = getName(); if (!name) return;
  try {
    const r = await api("/api/create", { name, mode });
    session = r; saveSession(); history.replaceState(null, "", "/r/" + r.room); poll();
  } catch (e) { toast(e.message, true); }
}
async function joinRoom(code) {
  code = (code || "").trim().toUpperCase();
  if (code.length !== 4) return toast("Kod pokoju ma 4 litery", true);
  const name = getName(); if (!name) return;
  try {
    const r = await api("/api/join", { room: code, name });
    session = r; saveSession(); history.replaceState(null, "", "/r/" + r.room); poll();
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ główny render
function render() {
  if (!S) return renderHome();
  if (S.phase === "lobby") renderLobby(); else renderGame();
}

// ------------------------------------------------------------------ poczekalnia
function renderLobby() {
  const isHost = S.host === S.you, o = S.options;
  const links = [];
  const local = /^(localhost|127\.)/.test(location.hostname);
  if (!local) links.push({ label: "Link do pokoju (WWW / sieć)", url: shareLink() });
  (info.lan || []).forEach(ip => links.push({ label: "Sieć lokalna (Wi-Fi / LAN)", url: `http://${ip}:${info.port || location.port || 80}/r/${S.room}` }));
  if (info.public_url) links.unshift({ label: "Internet (WWW)", url: info.public_url.replace(/\/$/, "") + "/r/" + S.room });
  const seen = new Set();
  const uniq = links.filter(l => !seen.has(l.url) && seen.add(l.url));
  if (!uniq.length) uniq.push({ label: "Link lokalny", url: shareLink() });

  const tog = (k, label, desc) => `<label class="tog ${isHost ? "" : "ro"}"><input type="checkbox" ${o[k] ? "checked" : ""} ${isHost ? "" : "disabled"} onchange="setOpt('${k}', this.checked)"><span><b>${label}</b><br><small>${desc}</small></span></label>`;

  $app.innerHTML = `
  <div class="lobby">
    <div class="logo small"><div class="l1">Bardzo Ostry</div><div class="l2">DYŻUR!</div></div>
    <div class="panel">
      <h2>Pokój <span class="code">${S.room}</span></h2>
      <p>Wyślij ten link znajomym, żeby dołączyli:</p>
      ${uniq.map(l => `
        <div class="linkblock">
          <small class="muted">${esc(l.label)}</small>
          <div class="linkrow"><input readonly value="${esc(l.url)}" onclick="this.select()"><button onclick="copy('${esc(l.url)}')">Kopiuj</button></div>
        </div>`).join("")}
      ${local ? `<p class="hint">Otworzyłeś grę na <b>localhost</b>. Znajomi w tej samej sieci Wi-Fi niech użyją linku LAN powyżej. Aby grać przez Internet (WWW), uruchom <code>share_online.bat</code> (Windows) lub <code>./share_online.sh</code> (macOS).</p>` : ""}
    </div>
    <div class="cols">
      <div class="panel">
        <h3>Gracze (${S.players.length}/6)</h3>
        <ul class="plist">${S.players.map(p => `<li>${p.host ? "👑 " : ""}${esc(p.name)}${p.id === S.you ? " <i>(Ty)</i>" : ""} ${p.online ? "" : "<span class='muted'>(offline)</span>"}
          ${isHost && p.id !== S.you ? `<button class="tiny" onclick="act('kick',{target_pid:'${p.id}'})">wyrzuć</button>` : ""}</li>`).join("")}</ul>
        <p class="muted">2–6 graczy · 24 organy · 102 oryginalne karty z grafikami.</p>
        ${isHost ? `<button class="big" ${S.players.length < 2 ? "disabled" : ""} onclick="act('start')">▶ Rozpocznij grę</button>` : `<p class="waiting">Oczekiwanie na start gry przez gospodarza…</p>`}
        <button class="ghost" onclick="leave()">Opuść pokój</button>
      </div>
      <div class="panel">
        <h3>Tryb gry</h3>
        <div class="modes small">
          <button class="mode-btn ${o.mode === "normal" ? "on" : ""}" ${isHost ? "" : "disabled"} onclick="preset('normal')"><b>🩺 Normalna</b></button>
          <button class="mode-btn adv ${o.mode === "advanced" ? "on" : ""}" ${isHost ? "" : "disabled"} onclick="preset('advanced')"><b>☠️ Zaawansowana</b></button>
          ${o.mode === "custom" ? `<button class="mode-btn on" disabled><b>🛠 Własna</b></button>` : ""}
        </div>
        <div class="opts">
          <label class="num">Schorzenia do usunięcia organu <input type="number" min="1" max="5" value="${o.need}" ${isHost ? "" : "disabled"} onchange="setOpt('need', this.value)"></label>
          <label class="num">Schorzenia do usunięcia Dzikiego Organu <input type="number" min="1" max="8" value="${o.wild_need}" ${isHost ? "" : "disabled"} onchange="setOpt('wild_need', this.value)"></label>
          ${tog("use_wilds", "Karty Dzikie w talii", "9 Dzikich Chorób, Epidemia, Martwica, Przerzuty, Zaraźliwy")}
          ${tog("play_all", "Zagrywaj WSZYSTKIE możliwe karty", "Kontynuujesz turę, dopóki masz grywalną kartę tury")}
          ${tog("redraw_empty", "Dobieraj dopiero z pustą ręką", "Zamiast uzupełniać do 5 kart po każdej turze")}
        </div>
        <p><a href="#" onclick="showRules('rules');return false">📖 Zasady</a> · <a href="#" onclick="showRules('gallery');return false">🃏 Galeria kart</a></p>
      </div>
    </div>
  </div>`;
}
function preset(mode) { act("options", { mode, apply_preset: true }); }
function setOpt(k, v) { act("options", { mode: "custom", [k]: v }); }
function fallbackCopy(t) {
  const ta = document.createElement("textarea");
  ta.value = t;
  ta.setAttribute("readonly", "");
  ta.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0";
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  ta.setSelectionRange(0, t.length);
  let ok = false;
  try { ok = document.execCommand("copy"); } catch { ok = false; }
  ta.remove();
  if (ok) toast("Link skopiowany do schowka!");
  else toast("Skopiuj link ręcznie (Ctrl+C): " + t, true);
}
function copy(t) {
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(t).then(() => toast("Link skopiowany do schowka!"), () => fallbackCopy(t));
  } else {
    fallbackCopy(t);
  }
}
async function leave() {
  if (!confirm("Na pewno chcesz opuścić ten pokój?")) return;
  await act("leave");
  localStorage.removeItem("oa_session_" + session.room);
  session = null; S = null; history.replaceState(null, "", "/"); renderHome();
}

// ------------------------------------------------------------------ podgląd powiększonej karty
function zoomCard(img, titlePl, titleEn, textPl, flavorPl) {
  document.getElementById("modal-body").innerHTML = `
    <div class="zoom-view">
      <img class="zoom-img" src="${esc(img)}" alt="${esc(titlePl)}">
      <div class="zoom-info">
        <h2>${esc(titlePl)}</h2>
        ${titleEn && titleEn !== titlePl ? `<div class="muted zoom-en">Oryginał na karcie: <b>${esc(titleEn)}</b></div>` : ""}
        ${textPl ? `<p class="zoom-desc">${esc(textPl)}</p>` : ""}
        ${flavorPl ? `<p class="zoom-flav">„${esc(flavorPl)}”</p>` : ""}
      </div>
    </div>`;
  document.getElementById("modal").classList.remove("hidden");
}

function zoomByUid(uid, ev) {
  if (ev) ev.stopPropagation();
  if (!S) return;
  const hc = (S.hand || []).find(c => c.uid === uid);
  if (hc) return zoomCard(hc.img, hc.name, hc.en, hc.text, hc.flavor);
  for (const p of S.players) {
    for (const o of p.organs) {
      if (o.uid === uid) {
        const inf = OI(o.key);
        const desc = o.key === "wild"
          ? `Uniwersalny Dziki Organ — przyjmuje każde schorzenie, ale wymaga aż ${o.need} schorzeń do usunięcia. Nie może zostać wskrzeszony.`
          : `Organ gracza ${p.name} (${o.count}/${o.need} schorzeń).` + (p.vaccinated ? ` Gracz chroniony Szczepionką (${p.vaccinated} tury).` : "");
        return zoomCard(inf.img, inf.name, inf.en, desc, "");
      }
      const af = o.afflictions.find(a => a.uid === uid);
      if (af) return zoomCard(af.img, af.name, af.en, `Nałożone na: ${OI(o.key).name} (${p.name})`, "");
    }
  }
}

// ------------------------------------------------------------------ stół gry
function selectedCard() { return S && S.hand && S.hand.find(c => c.uid === sel.card); }

function organTile(o, owner, ctx, compact) {
  const info = OI(o.key);
  const pips = Array.from({ length: o.need }, (_, i) => `<i class="${i < o.count ? "on" : ""}"></i>`).join("");
  const cls = ["organ"];
  if (compact) cls.push("mini");
  if (o.afflictions.length) cls.push("afflicted");
  let click = `onclick="zoomByUid('${o.uid}', event)"`;
  if (ctx.target) { cls.push("target"); click = `onclick="clickOrgan('${owner.id}','${o.uid}')"`; }
  if (o.key === "wild") cls.push("wildorgan");
  const incoming = S.pending && S.pending.target_organ === o.uid;
  if (incoming) cls.push("incoming");

  const affs = o.afflictions.map(a => {
    const canCure = ctx.cure;
    const on = canCure && sel.cure.includes(a.uid);
    const handler = canCure ? `toggleCure('${a.uid}')` : `zoomByUid('${a.uid}', event)`;
    return `<div class="aff ${canCure ? "cureable" : ""} ${on ? "on" : ""}" onclick="event.stopPropagation();${handler}" title="${esc(a.name)}">
      <img src="${esc(a.img)}" alt="" class="aff-thumb" draggable="false">
      <span>${esc(a.name)}${a.weight > 1 ? " ×2" : ""}</span>
    </div>`;
  }).join("");

  const tip = `${info.name} (${info.en})`
    + (o.afflictions.length ? " — " + o.afflictions.map(a => a.name).join(", ") : "")
    + (owner.vaccinated ? ` [Szczepionka: ${owner.vaccinated}t]` : "");

  return `<div class="${cls.join(" ")}" data-organ-uid="${o.uid}" style="--c:${info.color}" ${click} title="${esc(tip)}">
    <div class="organ-art-wrap">
      <img class="organ-art" src="${esc(info.img)}" alt="${esc(info.name)}" draggable="false">
      <div class="oname-bar">${esc(info.name)}</div>
      <div class="pips">${pips}</div>
      ${incoming ? `<div class="inc-badge">🎯</div>` : ""}
      ${compact && o.afflictions.length ? `<div class="mini-aff-stack">${o.afflictions.map(a => `<img src="${esc(a.img)}" alt="${esc(a.name)}" title="${esc(a.name)}" onclick="zoomByUid('${a.uid}',event)">`).join("")}</div>` : ""}
    </div>
    ${compact ? "" : (affs ? `<div class="affs">${affs}</div>` : "")}
  </div>`;
}

function targetCtx(owner, o) {
  const isMe = owner.id === S.you;
  const ctx = { target: false, cure: false };
  if (S.poison && S.poison.pid === S.you && isMe) { ctx.target = true; return ctx; }
  if (S.prompt && S.prompt.actor === S.you) {
    if (S.prompt.kind === "metastasis") {
      if (owner.id === S.prompt.target_pid && owner.alive && owner.cryo <= 0 && owner.vaccinated <= 0 && o.uid !== S.prompt.exclude) ctx.target = true;
    } else if (S.prompt.kind === "contagious") {
      if (!isMe && owner.alive && owner.cryo <= 0) ctx.target = true;
    }
    return ctx;
  }
  if (!canActWithSelected() || sel.discardMode) return ctx;
  const c = selectedCard();
  if (!c) return ctx;
  if ((c.kind === "medicine" || c.kind === "miracle") && isMe) { ctx.cure = true; return ctx; }
  ctx.target = (c.organ_targets || []).some(t => t[0] === owner.id && t[1] === o.uid);
  return ctx;
}

function seatPanel(p, isMe, pos = "") {
  const turn = S.turn === p.id && S.phase === "play";
  const c = canActWithSelected() && !sel.discardMode && selectedCard();
  const pickPlayer = c && (
    (["sedate", "narcolepsy"].includes(c.kind) && p.cryo <= 0) ||
    (c.kind === "cold" && p.hand_count > 0 && p.cryo <= 0)
  ) && !isMe && p.alive;
  const incomingSeat = S.pending && !S.pending.target_organ && S.pending.target_pid === p.id;
  const compact = !isMe;
  const badges = [
    !p.alive ? "⚰️" : "",
    p.vaccinated > 0 ? `<span class="st-badge vax-badge" title="Szczepionka (${p.vaccinated} tury): chroni przed kartami Schorzeń, Dzikimi i Martwicą">💉×${p.vaccinated}</span>` : "",
    p.cryo > 0 ? `<span class="st-badge cryo" title="Kriokonserwacja (${p.cryo} tury)">🧊×${p.cryo}</span>` : "",
    p.sedated > 0 ? `<span class="st-badge sleep" title="Uśpienie / Narkolepsja (${p.sedated})">😴×${p.sedated}</span>` : "",
    !p.online ? "📴" : "",
  ].filter(Boolean).join(" ");

  const miniBacks = !isMe && p.alive
    ? `<span class="opp-hand" title="Karty na ręce: ${p.hand_count}"><img src="/cards/back_attack.jpg" alt="">×${p.hand_count}</span>`
    : "";

  return `<div class="seat ${pos} ${turn ? "turn" : ""} ${p.alive ? "" : "dead"} ${p.vaccinated > 0 ? "vax-seat" : ""} ${p.cryo > 0 ? "cryo-seat" : ""} ${isMe ? "mine" : ""} ${pickPlayer ? "pickable" : ""} ${incomingSeat ? "incoming" : ""}" data-seat-pid="${p.id}" ${pickPlayer ? `onclick="clickPlayer('${p.id}')"` : ""}>
    <div class="shead">
      <span class="sname">${turn ? "▶ " : ""}${p.host ? "👑 " : ""}${esc(p.name)}${isMe ? " (Ty)" : ""} ${badges}</span>
      ${miniBacks}
    </div>
    ${pickPlayer ? `<div class="pickhint">👉 kliknij ${esc(p.name)}</div>` : ""}
    <div class="organs">${p.organs.map(o => organTile(o, p, targetCtx(p, o), compact)).join("") || (p.alive ? "" : "<div class='muted'>Brak organów</div>")}</div>
  </div>`;
}

function handCard(c) {
  const selected = sel.card === c.uid, disc = sel.discard.includes(c.uid);
  const canSelectNow = sel.discardMode ? c.swappable : c.playable;
  const targets = c.targets.map(k => `<span title="${esc(OI(k).name)}">${OI(k).emoji}</span>`).join("");
  const remBadge = c.removes.length ? `<span class="cbadge rem" title="USUŃ: ${esc(c.removes.map(k => OI(k).name).join(', '))}">💀 USUŃ</span>` : "";
  const instBadge = c.instant ? `<span class="cbadge inst" title="Karta Natychmiastowa — nie zużywa tury, można zagrać w dowolnym momencie">🔥</span>` : "";
  const coldLock = c.kind === "cold" ? `<span class="cbadge cold" title="Nie można odrzucić przy wymianie">🤧</span>` : "";
  return `<div class="card cat-${c.cat} ${canSelectNow ? "playable" : "dim"} ${selected ? "sel" : ""} ${disc ? "disc" : ""}" onclick="clickCard('${c.uid}')" title="${esc(c.name)} (${esc(c.en)}) — ${esc(c.text)}">
    <div class="card-img-wrap">
      <img class="card-img" src="${esc(c.img)}" alt="${esc(c.name)}" draggable="false">
      <button class="card-zoom" onclick="zoomByUid('${c.uid}', event)" title="Powiększ kartę i opis PL" aria-label="Powiększ">🔍</button>
      <div class="card-badges">${instBadge}${remBadge}${coldLock}</div>
    </div>
    <div class="card-caption">
      <div class="cname">${esc(c.name)}</div>
      ${targets ? `<div class="ctargets">${targets}</div>` : ""}
    </div>
  </div>`;
}

function auditPanel() {
  if (!S.audit || S.audit.actor !== S.you || !S.audit.hands) return "";
  const entries = Object.entries(S.audit.hands);
  const ready = entries.every(([qid]) => sel.audit[qid]);
  return `<div class="audit-box">
    <div class="audit-head">
      <b>📋 KONTROLA KLINICZNA</b> — kliknij po 1 karcie do odrzucenia z ręki każdego przeciwnika
      <span class="timer" data-deadline="${S.audit.deadline}">${secondsLeft(S.audit.deadline)}s</span>
    </div>
    ${entries.map(([qid, cards]) => `
      <div class="audit-row">
        <div class="audit-who">${esc(playerById(qid).name)}:</div>
        <div class="audit-cards">
          ${cards.map(c => `
            <div class="picker-card ${sel.audit[qid] === c.uid ? "on" : ""}" onclick="pickAudit('${qid}','${c.uid}')" title="${esc(c.name)} — ${esc(c.text)}">
              <img src="${esc(c.img)}" alt="${esc(c.name)}">
              <span>${esc(c.name)}</span>
            </div>`).join("")}
        </div>
      </div>`).join("")}
    <div class="audit-foot">
      <button ${ready ? "" : "disabled"} onclick="submitAudit()">🗑 Odrzuć wybrane karty</button>
    </div>
  </div>`;
}

function researchPanel() {
  if (!S.research || S.research.actor !== S.you || !S.research.cards) return "";
  const cards = S.research.cards;
  return `<div class="audit-box">
    <div class="audit-head">
      <b>🔎 BADANIA (Research!)</b> — wybierz kartę ze stosu odrzuconych, którą zabierzesz na rękę:
      <span class="timer" data-deadline="${S.research.deadline}">${secondsLeft(S.research.deadline)}s</span>
    </div>
    <div class="audit-cards research-grid">
      ${cards.map(c => `
        <div class="picker-card ${sel.research === c.uid ? "on" : ""}" onclick="sel.research='${c.uid}';render()" title="${esc(c.name)} — ${esc(c.text)}">
          <img src="${esc(c.img)}" alt="${esc(c.name)}">
          <span>${esc(c.name)}</span>
        </div>`).join("")}
    </div>
    <div class="audit-foot">
      <button ${sel.research ? "" : "disabled"} onclick="act('research',{card:sel.research})">🔎 Pobierz wybraną kartę</button>
    </div>
  </div>`;
}

function itsAliveBanner(c) {
  const rev = S.revivable_organs || [];
  return `<div class="revive-picker">
    <div>⚡ <b>TO ŻYJE!</b> Kliknij odrzucony organ, który chcesz wskrzesić dla siebie:
      <button class="ghost tiny" onclick="sel.card=null;render()">anuluj</button>
    </div>
    <div class="audit-cards">
      ${rev.map(o => `
        <div class="picker-card" onclick="act('play',{card:'${c.uid}',discard_organ:'${o.uid}'})">
          <img src="${esc(o.img)}" alt="${esc(o.name)}">
          <span>${esc(o.name)}</span>
        </div>`).join("")}
    </div>
  </div>`;
}

function statusBar() {
  const m = me();
  const cur = S.turn && playerById(S.turn);
  if (S.phase === "over") {
    const w = S.winner && playerById(S.winner);
    return `<div class="banner win">🏆 ${w ? esc(w.name) + " wygrywa!" : "Koniec gry"} ${S.host === S.you ? `<button onclick="act('start')">Zagraj ponownie</button><button class="ghost" onclick="act('rematch')">Wróć do poczekalni</button>` : "<span class='muted'>Oczekiwanie na gospodarza…</span>"}</div>`;
  }
  if (S.pending) {
    const p = S.pending;
    const btns = p.can_block
      ? `<span class="react"><button class="block" onclick="act('react',{rid:'${p.id}',block:true})">🛡️ Zablokuj (Wzmocnienie Odporności)</button><button class="ghost" onclick="act('react',{rid:'${p.id}',block:false})">Przepuść</button></span>`
      : (p.can_pass
        ? `<span class="react"><button class="ghost" onclick="act('react',{rid:'${p.id}',block:false})">Przepuść</button></span>`
        : `<span class="muted">oczekiwanie na reakcję…</span>`);
    return `<div class="banner pend">⚡ ${esc(p.text)}${p.blocks.length ? ` — 🛡️ blokuje: ${p.blocks.map(esc).join(" → ")}` : ""}
      <span class="timer" data-deadline="${p.deadline}">${secondsLeft(p.deadline)}s</span>
      ${btns}
    </div>`;
  }
  if (S.audit) {
    const actor = playerById(S.audit.actor);
    return S.audit.actor === S.you
      ? auditPanel()
      : `<div class="banner pend">📋 ${esc(actor.name)} przeprowadza Kontrolę Kliniczną i przegląda karty przeciwników… <span class="timer" data-deadline="${S.audit.deadline}">${secondsLeft(S.audit.deadline)}s</span></div>`;
  }
  if (S.research) {
    const actor = playerById(S.research.actor);
    return S.research.actor === S.you
      ? researchPanel()
      : `<div class="banner pend">🔎 ${esc(actor.name)} przeszukuje stos kart odrzuconych (Badania)… <span class="timer" data-deadline="${S.research.deadline}">${secondsLeft(S.research.deadline)}s</span></div>`;
  }
  if (S.poison) {
    const pp = playerById(S.poison.pid);
    return pp.id === S.you
      ? `<div class="banner bad"><img src="/cards/poisoned.jpg" class="inline-card-ico" alt=""> ☠️ Dobrałeś <b>ZATRUCIE!</b> Kliknij jeden ze SWOICH organów, aby go usunąć. <span class="timer" data-deadline="${S.poison.deadline}">${secondsLeft(S.poison.deadline)}s</span></div>`
      : `<div class="banner">☠️ ${esc(pp.name)} dobrał(a) Zatrucie i wybiera organ do usunięcia… <span class="timer" data-deadline="${S.poison.deadline}">${secondsLeft(S.poison.deadline)}s</span></div>`;
  }
  if (S.prompt) {
    const isMeta = S.prompt.kind === "metastasis";
    if (S.prompt.actor === S.you) {
      const label = isMeta
        ? `🦠 <b>PRZERZUTY!</b> Kliknij inny organ gracza <b>${esc(playerById(S.prompt.target_pid).name)}</b>, aby wykonać dodatkowy atak.`
        : `🤧 <b>ZARAŹLIWY!</b> Zostałeś zaatakowany — kliknij organ dowolnego przeciwnika, aby odpowiedzieć Dziką Chorobą!`;
      return `<div class="banner pend">${label} <span class="timer" data-deadline="${S.prompt.deadline}">${secondsLeft(S.prompt.deadline)}s</span> <button class="ghost" onclick="act('prompt',{skip:true})">Pomiń</button></div>`;
    }
    const aname = esc(playerById(S.prompt.actor).name);
    return `<div class="banner">${aname} może zagrać kartę reakcyjną (${isMeta ? "Przerzuty" : "Zaraźliwy"})… <span class="timer" data-deadline="${S.prompt.deadline}">${secondsLeft(S.prompt.deadline)}s</span></div>`;
  }

  // Jeśli wybrano kartę Natychmiastową 🔥 poza własną turą
  const c = selectedCard();
  if (c && c.instant && (!cur || cur.id !== S.you)) {
    return `<div class="banner pend">${selectedCardPrompt(c)}</div>`;
  }

  if (cur && cur.id === S.you && m && m.alive) {
    return `<div class="banner yours">${yourTurnText()}</div>`;
  }
  if (cur) {
    const hasOotInstant = (S.hand || []).some(x => x.instant && x.playable);
    const instHint = hasOotInstant ? ` <span class="inst-hint">🔥 Masz kartę Natychmiastową — możesz ją zagrać nawet teraz!</span>` : "";
    return `<div class="banner">⏳ Tura gracza: <b>${esc(cur.name)}</b>${instHint}${S.host === S.you ? ` <button class="tiny ghost" onclick="if(confirm('Pominąć turę gracza ${esc(cur.name)}?'))act('skip')">pomiń (gospodarz)</button>` : ""}</div>`;
  }
  return "";
}

function selectedCardPrompt(c) {
  const k = c.kind;
  const cancelBtn = `<button class="ghost tiny" onclick="sel.card=null;sel.cure=[];render()">anuluj</button>`;
  if (k === "itsalive") return itsAliveBanner(c);
  let msg = "";
  if (["affliction", "wild", "necrosis", "outbreak"].includes(k)) {
    msg = `Kliknij podświetlony organ przeciwnika, aby zagrać <b>${esc(c.name)}</b>.`;
  } else if (k === "vaccine") {
    msg = `Przez 2 tury będziesz niewrażliwy(a) na karty Schorzeń, Dzikie oraz Martwicę! <button onclick="act('play',{card:'${c.uid}'})">💉 Zagraj Szczepionkę</button>`;
  } else if (k === "medicine") {
    msg = `Kliknij 1 schorzenie na swoim organie, a potem <button ${sel.cure.length ? "" : "disabled"} onclick="playCure()">💧 Wylecz (${sel.cure.length}/1)</button>`;
  } else if (k === "miracle") {
    msg = `Kliknij 1–2 schorzenia na swoich organach, a potem <button ${sel.cure.length ? "" : "disabled"} onclick="playCure()">💧 Wylecz (${sel.cure.length}/2)</button>`;
  } else if (k === "transplant") {
    msg = `Kliknij podświetlony organ przeciwnika, aby <b>zabrać go dla siebie wraz z dolegliwościami</b> (nie oddajesz swojego organu!).`;
  } else if (["sedate", "narcolepsy", "cold"].includes(k)) {
    msg = `Kliknij planszę wybranego przeciwnika, aby zagrać <b>${esc(c.name)}</b>.`;
  } else if (k === "reverse") {
    msg = `Odwróci kierunek rozgrywki wokół stołu (nie zużywa tury). <button onclick="act('play',{card:'${c.uid}'})">🔄 Zagraj Odwrócenie Trzewi</button>`;
  } else if (k === "cryo") {
    msg = `Przez 2 swoje tury nie wykonasz ruchu, ale będziesz niewrażliwy(a) na KAŻDY ruch rywali (nawet Przeszczep i Zaraźliwego!). <button onclick="act('play',{card:'${c.uid}'})">🧊 Włącz Kriokonserwację</button>`;
  } else if (k === "bythebook") {
    msg = `Wszyscy gracze odrzucą karty inne niż zwykłe Schorzenia (nie do zablokowania!). <button onclick="act('play',{card:'${c.uid}'})">📋 Zagraj Zgodnie z Przepisami</button>`;
  } else if (k === "chartmixup") {
    msg = `Gracze odrzucą ręce na stos odrzuconych; przetasujemy stos odrzuconych i rozdamy z niego po 5 kart (reszta odrzuconych zostaje!). <button onclick="act('play',{card:'${c.uid}'})">📋 Zagraj Pomylone Karty</button>`;
  } else if (k === "audit") {
    msg = `Obejrzysz ręce przeciwników i odrzucisz po 1 karcie od każdego (nie zużywa tury, nie do zablokowania!). <button onclick="act('play',{card:'${c.uid}'})">📋 Rozpocznij Kontrolę</button>`;
  } else if (k === "research") {
    msg = `Przejrzysz stos kart odrzuconych i wybierzesz z niego dowolną kartę na rękę! <button onclick="act('play',{card:'${c.uid}'})">🔎 Otwórz stos odrzuconych</button>`;
  }
  return `🎯 ${msg} ${cancelBtn}`;
}

function yourTurnText() {
  if (S.turn_over) return "Kończenie tury…";
  const adv = S.options.play_all;
  const swappableCount = (S.hand || []).filter(x => x.swappable).length;
  const anyPlayable = (S.hand || []).some(x => x.playable);
  const c = selectedCard();
  if (c) return selectedCardPrompt(c);

  if (sel.discardMode || (!S.has_playable && !anyPlayable)) {
    const canDiscard = !(adv && S.moves > 0) && swappableCount > 0;
    const btns = `${canDiscard ? `<button ${sel.discard.length ? "" : "disabled"} onclick="act('discard',{cards:sel.discard})">🗑 Wymień (${sel.discard.length})</button>` : ""}
      ${!S.has_playable ? `<button class="ghost" onclick="act('end_turn')">${S.moves ? "Zakończ turę" : "Pasuj"}</button>` : `<button class="ghost tiny" onclick="sel.discardMode=false;sel.discard=[];render()">anuluj</button>`}`;
    return `🎯 TWOJA TURA — ${S.has_playable ? "wybierz 1–2 karty do wymiany zamiast ruchu." : "brak obowiązkowych kart do zagrania. Wymień 1–2 karty lub zakończ turę."} ${btns}`;
  }

  const swapBtn = !adv && swappableCount > 0
    ? ` <button class="ghost tiny" onclick="sel.discardMode=true;sel.card=null;sel.discard=[];render()">🗑 Wymień 1–2 karty</button>`
    : "";
  const passBtn = !S.has_playable
    ? ` <button class="ghost tiny" onclick="act('end_turn')">${S.moves ? "Zakończ turę" : "Pasuj (zachowaj 🔥)"}</button>`
    : "";
  return `🎯 TWOJA TURA${adv && S.moves ? ` (ruch ${S.moves + 1} — tryb zaawansowany)` : ""} — kliknij podświetloną kartę z ręki.${swapBtn}${passBtn}`;
}

function showDiscardOrgansModal() {
  const rev = S.revivable_organs || [];
  document.getElementById("modal-body").innerHTML = `
    <h2>⚰️ Stos odrzuconych organów (${S.organ_discard})</h2>
    ${rev.length ? `<p class="muted">Organy możliwe do wskrzeszenia kartą <b>To Żyje! (It's Alive!)</b>:</p>
    <div class="gallery-grid small">${rev.map(o => `
      <div class="gcard" onclick="zoomCard('${esc(o.img)}','${esc(o.name)}','','Usunięty organ w puli odrzuconych.','')">
        <img src="${esc(o.img)}" alt="${esc(o.name)}">
        <div class="gtitle">${esc(o.name)}</div>
      </div>`).join("")}</div>` : `<p class="muted">Brak standardowych organów na stosie odrzuconych.</p>`}`;
  document.getElementById("modal").classList.remove("hidden");
}

function centerTable() {
  const dirLabel = S.direction === -1 ? "↺ kierunek odwrócony" : "↻ kierunek zgodny z zegarem";
  let spot = `<div class="spot-idle"><span>STÓŁ</span><small>${S.direction === -1 ? "↺" : "↻"}</small></div>`;
  if (S.pending && S.pending.card) {
    const pc = S.pending.card;
    const blocks = S.pending.blocks || [];
    const blockCard = blocks.length ? `
      <div class="tcard tcard-img tcard-block anim-slam">
        <img src="/cards/immunity_boost.jpg" alt="Wzmocnienie Odporności!">
        <div class="tcard-cap">${esc(blocks[blocks.length - 1])}${blocks.length > 1 ? ` ×${blocks.length}` : ""}</div>
      </div>` : "";
    spot = `<div class="spot-stack">
      <div class="tcard tcard-img anim-land" onclick="zoomCard('${esc(pc.img)}','${esc(pc.name)}','${esc(pc.en || "")}','','')">
        <img src="${esc(pc.img)}" alt="${esc(pc.name)}">
        <div class="tcard-cap">${esc(pc.name)} · ${esc(S.pending.actor_name || "")}</div>
      </div>
      ${blockCard}
    </div>`;
  }

  const topDiscImg = S.discard_top_img
    ? `<img class="pile-img" src="${esc(S.discard_top_img)}" alt="${esc(S.discard_top || "")}">`
    : `<div class="pile-empty">—</div>`;

  return `<div class="center-table" title="${dirLabel}">
    <div class="pile pile-organs" onclick="showDiscardOrgansModal()" title="Usunięte organy (kliknij, aby podejrzeć)">
      <div class="pile-card-wrap ${S.organ_discard ? "" : "empty"}">
        <img class="pile-img" src="/cards/back_organ.jpg" alt="Organy">
      </div>
      <div class="pile-cnt">⚰️ ${S.organ_discard}</div>
    </div>
    <div class="pile pile-deck" title="Stos dobierania kart Ataku (${S.deck})">
      <div class="pile-card-wrap ${S.deck ? "" : "empty"}">
        <img class="pile-img" src="/cards/back_attack.jpg" alt="Talia Ataku">
      </div>
      <div class="pile-cnt">🂠 ${S.deck}</div>
    </div>
    <div class="table-spot">${spot}</div>
    <div class="pile pile-discard" ${S.discard_top_img ? `onclick="zoomCard('${esc(S.discard_top_img)}','${esc(S.discard_top)}','','Wierzchnia karta na stosie kart odrzuconych.','')"` : ""} title="Stos kart odrzuconych (${S.discard})">
      <div class="pile-card-wrap">${topDiscImg}</div>
      <div class="pile-cnt">♻️ ${S.discard}</div>
    </div>
  </div>`;
}

// ------------------------------------------------------------------ animacje lotu kart (stół -> organ / stos odrzuconych)
function centerOf(el) {
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}

function makeFxCard(img, name) {
  const d = document.createElement("div");
  d.className = "fx-card";
  d.innerHTML = img
    ? `<img src="${esc(img)}" alt="${esc(name)}"><div class="tcard-cap">${esc(name)}</div>`
    : `<div class="tcard-name">${esc(name)}</div>`;
  document.body.appendChild(d);
  return d;
}

function checkFlightAnimation() {
  if (!S || S.phase === "lobby" || !S.last_event || !S.last_event.v) return;
  const ev = S.last_event;
  if (ev.v === lastAnimEventV) return;
  lastAnimEventV = ev.v;

  const spotEl = document.querySelector(".table-spot");
  const discEl = document.querySelector(".pile-discard");
  const spot = centerOf(spotEl);
  const disc = centerOf(discEl);
  if (!spot) return;

  if (ev.type === "blocked" && ev.card) {
    const dest = disc || { x: spot.x + 120, y: spot.y };
    const isVaccine = ev.blocker === "Szczepionka";
    const c1 = makeFxCard(ev.card.img, ev.card.name);
    const c2 = makeFxCard(isVaccine ? "/cards/vaccine.jpg" : "/cards/immunity_boost.jpg", isVaccine ? "Szczepionka!" : "Wzmocnienie Odporności!");
    c2.classList.add("tcard-block");

    const burst = document.createElement("div");
    burst.className = "fx-burst";
    burst.textContent = "✋ ZABLOKOWANO!";
    burst.style.left = spot.x + "px";
    burst.style.top = spot.y + "px";
    document.body.appendChild(burst);
    setTimeout(() => burst.remove(), 950);

    const dx = dest.x - spot.x, dy = dest.y - spot.y;
    c1.style.left = spot.x + "px"; c1.style.top = spot.y + "px";
    c2.style.left = spot.x + "px"; c2.style.top = spot.y + "px";

    c1.animate([
      { transform: "translate(-50%,-50%) scale(1) rotate(-4deg)", opacity: 1 },
      { transform: "translate(-64%,-58%) scale(1.06) rotate(-14deg)", opacity: 1, offset: 0.3 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(0.38) rotate(-28deg)`, opacity: 0.1 }
    ], { duration: 820, easing: "cubic-bezier(.4,0,.2,1)", fill: "forwards" }).onfinish = () => c1.remove();

    c2.animate([
      { transform: "translate(-44%,-54%) scale(1.08) rotate(8deg)", opacity: 1 },
      { transform: "translate(-36%,-62%) scale(1.12) rotate(16deg)", opacity: 1, offset: 0.3 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(0.38) rotate(24deg)`, opacity: 0.1 }
    ], { duration: 860, easing: "cubic-bezier(.4,0,.2,1)", fill: "forwards" }).onfinish = () => {
      c2.remove();
      if (discEl) { discEl.classList.add("pile-pop"); setTimeout(() => discEl.classList.remove("pile-pop"), 350); }
    };
  } else if (ev.type === "resolved" && ev.card) {
    const destEl = (ev.target_organ && document.querySelector(`[data-organ-uid="${ev.target_organ}"]`))
      || (ev.target_pid && document.querySelector(`[data-seat-pid="${ev.target_pid}"]`))
      || discEl;
    const dest = centerOf(destEl) || disc || spot;
    const actorEl = ev.actor && document.querySelector(`[data-seat-pid="${ev.actor}"]`);
    const start = hadPending ? spot : (centerOf(actorEl) || spot);

    const c = makeFxCard(ev.card.img, ev.card.name);
    c.style.left = spot.x + "px"; c.style.top = spot.y + "px";

    const sx = start.x - spot.x, sy = start.y - spot.y;
    const dx = dest.x - spot.x, dy = dest.y - spot.y;

    const frames = hadPending ? [
      { transform: "translate(-50%,-50%) scale(1.05) rotate(-2deg)", opacity: 1 },
      { transform: "translate(-50%,-56%) scale(1.1) rotate(2deg)", opacity: 1, offset: 0.22 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(0.42) rotate(12deg)`, opacity: 0.15 }
    ] : [
      { transform: `translate(calc(-50% + ${sx}px), calc(-50% + ${sy}px)) scale(0.45) rotate(-14deg)`, opacity: 0.3 },
      { transform: "translate(-50%,-50%) scale(1.1) rotate(-2deg)", opacity: 1, offset: 0.28 },
      { transform: "translate(-50%,-50%) scale(1.06) rotate(2deg)", opacity: 1, offset: 0.56 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(0.42) rotate(12deg)`, opacity: 0.15 }
    ];
    const dur = hadPending ? 680 : 1050;
    c.animate(frames, { duration: dur, easing: "cubic-bezier(.25,.8,.25,1)", fill: "forwards" }).onfinish = () => {
      c.remove();
      if (destEl) { destEl.classList.add("hit-flash"); setTimeout(() => destEl.classList.remove("hit-flash"), 450); }
    };
  }
}

function renderGame() {
  const m = me();
  const others = clockwiseOpponents();
  const o = S.options;
  const lastMsg = S.log.length ? S.log[S.log.length - 1] : "";

  let left = null, right = null, top = [];
  if (others.length <= 2) {
    top = others;
  } else {
    left = others[0];
    right = others[others.length - 1];
    top = others.slice(1, -1);
  }

  const sc = selectedCard();
  const targeting = canActWithSelected() && !sel.discardMode && sc && !["vaccine", "reverse", "cryo", "bythebook", "chartmixup", "audit", "research", "itsalive"].includes(sc.kind);
  const mustPickOwn = (S.poison && S.poison.pid === S.you);
  const reactPrompt = (S.prompt && S.prompt.actor === S.you);
  const dimNonTargets = targeting || mustPickOwn || reactPrompt;
  const myTurnNow = isMyTurnFree() || (isTableFree() && (S.hand || []).some(x => x.instant && x.playable));

  $app.innerHTML = `
  <div class="game ${dimNonTargets ? "targeting-mode" : ""} ${myTurnNow ? "my-turn" : ""}">
    <div class="topbar">
      <span class="brand">Bardzo Ostry <b>DYŻUR!</b></span>
      <span class="chip">${S.room}</span>
      <span class="chip ${o.mode} hide-sm">${MODE_LABEL[o.mode] || o.mode.toUpperCase()}</span>
      <span class="chip hide-sm" title="Schorzenia potrzebne do usunięcia organu">🦠 ${o.need} / Ⓦ ${o.wild_need}</span>
      <span class="chip hide-sm" title="Kierunek rozgrywki">${S.direction === -1 ? "↺" : "↻"}</span>
      <span class="spacer"></span>
      <button class="tiny ghost show-sm" onclick="showLogModal()" title="Historia ruchów">📜</button>
      <button class="tiny ghost" onclick="copy(shareLink())" title="Kopiuj link">🔗</button>
      <button class="tiny ghost" onclick="showRules('gallery')" title="Galeria kart">🃏</button>
      <button class="tiny ghost" onclick="showRules('rules')" title="Zasady">📖</button>
      <button class="tiny ghost" onclick="leave()" title="Opuść pokój">🚪</button>
    </div>
    <div class="main">
      <div class="uno-arena">
        <div class="top-seats count-${top.length}">${top.map(p => seatPanel(p, false, "seat-top")).join("")}</div>
        <div class="mid-row ${left ? "has-sides" : ""}">
          ${left ? seatPanel(left, false, "seat-side seat-left") : ""}
          ${centerTable()}
          ${right ? seatPanel(right, false, "seat-side seat-right") : ""}
        </div>
        <div class="ticker show-sm" onclick="showLogModal()"><span>📜 ${esc(lastMsg)}</span></div>
        <div class="status">${statusBar()}</div>
        ${m ? seatPanel(m, true, "seat-bottom") : ""}
        <div class="hand-wrap">
          <div class="hand">${(S.hand || []).map(handCard).join("") || (m && m.alive ? "<div class='muted'>Brak kart na ręce</div>" : "<div class='muted'>Odpadłeś z gry — oglądaj finał! 🍿</div>")}</div>
        </div>
      </div>
      <div class="log" id="log">${S.log.map(l => `<div>${esc(l)}</div>`).join("")}</div>
    </div>
  </div>`;
  const lg = document.getElementById("log"); if (lg) lg.scrollTop = lg.scrollHeight;
}

function showLogModal() {
  document.getElementById("modal-body").innerHTML = `
  <h2>📜 Historia rozgrywki</h2>
  <div class="log-modal">${(S && S.log || []).slice().reverse().map(l => `<div>${esc(l)}</div>`).join("") || "<p class='muted'>Brak zdarzeń</p>"}</div>`;
  document.getElementById("modal").classList.remove("hidden");
}

// ------------------------------------------------------------------ kliknięcia
function clickCard(uid) {
  if (!S || S.phase !== "play") return;
  const c = S.hand.find(x => x.uid === uid);
  if (!c) return;
  if (S.prompt && S.prompt.actor === S.you) {
    if (c.kind === S.prompt.kind) toast("Kliknij podświetlony organ przeciwnika na stole!");
    return;
  }
  const anyPlayable = (S.hand || []).some(x => x.playable);
  if (isMyTurnFree() && (sel.discardMode || (!S.has_playable && !anyPlayable))) {
    if (!c.swappable) {
      toast("Przeziębienia nie można odrzucić — musisz przekazać je przeciwnikowi w swojej turze!", true);
      return;
    }
    const i = sel.discard.indexOf(uid);
    if (i >= 0) sel.discard.splice(i, 1); else if (sel.discard.length < 2) sel.discard.push(uid); else toast("Możesz wymienić maks. 2 karty");
    return render();
  }
  if (c.playable && isTableFree() && (isMyTurnFree() || c.instant)) {
    sel.card = sel.card === uid ? null : uid;
    sel.cure = [];
    return render();
  }
  if (!isMyTurnFree()) {
    toast(`${c.name} — ${c.text}`);
    return;
  }
  toast(
    c.kind === "immunity" ? "Wzmocnienie Odporności zagrywasz w reakcji na kartę przeciwnika." :
    c.kind === "metastasis" ? "Przerzuty zagrywasz zaraz po własnym udanym ataku Schorzeniem lub Dziką Chorobą." :
    c.kind === "contagious" ? "Zaraźliwy! zagrywasz natychmiast po tym, jak ktoś zaatakuje Twój organ." :
    "Brak prawidłowego celu dla tej karty w tym momencie.",
    true
  );
}

function clickOrgan(pid, ouid) {
  if (S.poison && S.poison.pid === S.you) return act("poison", { organ: ouid });
  if (S.prompt && S.prompt.actor === S.you) {
    const rc = S.hand.find(c => c.kind === S.prompt.kind);
    if (!rc) return;
    return act("prompt", { card: rc.uid, target_pid: pid, target_organ: ouid });
  }
  const c = selectedCard(); if (!c) return;
  if (c.kind === "vaccine") return act("play", { card: c.uid });
  act("play", { card: c.uid, target_pid: pid, target_organ: ouid });
}

function clickPlayer(pid) {
  const c = selectedCard();
  if (c) act("play", { card: c.uid, target_pid: pid });
}

function toggleCure(aid) {
  const c = selectedCard();
  const maxN = c && c.kind === "medicine" ? 1 : 2;
  const i = sel.cure.indexOf(aid);
  if (i >= 0) sel.cure.splice(i, 1);
  else if (maxN === 1) sel.cure = [aid];
  else if (sel.cure.length < maxN) sel.cure.push(aid);
  else toast("Cud Medycyny usuwa maks. 2 schorzenia");
  render();
}
function playCure() { act("play", { card: sel.card, afflictions: sel.cure }); }
function pickAudit(qid, cuid) { sel.audit[qid] = cuid; render(); }
function submitAudit() { act("audit", { picks: sel.audit }); }

// ------------------------------------------------------------------ okno zasad i pełna galeria 108 kart
function closeModal() { document.getElementById("modal").classList.add("hidden"); }

async function ensureCatalog() {
  if (catalogCache) return catalogCache;
  try {
    catalogCache = await (await fetch("/api/catalog", { headers: NGROK_HDR })).json();
  } catch { }
  return catalogCache;
}

async function showRules(tab = "rules") {
  const cat = await ensureCatalog();
  const tabsHtml = `
    <div class="modal-tabs">
      <button class="${tab === "rules" ? "" : "ghost"}" onclick="showRules('rules')">📖 Zasady gry</button>
      <button class="${tab === "gallery" ? "" : "ghost"}" onclick="showRules('gallery')">🃏 Galeria kart (${cat ? cat.organs.length + cat.cards.length : 108})</button>
    </div>`;

  if (tab === "gallery" && cat) {
    document.getElementById("modal-body").innerHTML = `
      ${tabsHtml}
      <h2>🃏 Oryginalne karty Organ ATTACK! (z polskimi opisami)</h2>
      <p class="muted">Kliknij dowolną kartę, aby zobaczyć ją w pełnym powiększeniu.</p>
      <h3>🫀 Talia Organów (${cat.organs.length})</h3>
      <div class="gallery-grid">
        ${cat.organs.map(o => `
          <div class="gcard" onclick="zoomCard('${esc(o.img)}','${esc(o.name)}','${esc(o.en)}','Karta organu (${esc(o.en)}).','')">
            <img src="${esc(o.img)}" alt="${esc(o.name)}" loading="lazy">
            <div class="gtitle">${esc(o.name)}</div>
            <div class="gsub">${esc(o.en)}</div>
          </div>`).join("")}
      </div>
      <h3>⚔️ Talia Akcji i Ataku (${cat.cards.length} unikalne wzory / 102 karty)</h3>
      <div class="gallery-grid">
        ${cat.cards.map(c => `
          <div class="gcard" onclick="zoomCard('${esc(c.img)}','${esc(c.name)}','${esc(c.en)}','${esc(c.text)}','${esc(c.flavor || "")}')">
            <img src="${esc(c.img)}" alt="${esc(c.name)}" loading="lazy">
            <div class="gtitle">${esc(c.name)} ${c.count > 1 ? `<span class="gcnt">×${c.count}</span>` : ""}</div>
            <div class="gsub">${esc(c.en)}</div>
          </div>`).join("")}
      </div>`;
    document.getElementById("modal").classList.remove("hidden");
    return;
  }

  document.getElementById("modal-body").innerHTML = `
  ${tabsHtml}
  <h2>📖 Bardzo Ostry Dyżur (Organ ATTACK!) — Zasady gry</h2>
  <p><b>Cel gry:</b> usuń wszystkie organy przeciwników, zanim oni usuną wszystkie Twoje. Wygrywa ostatni gracz z co najmniej jednym organem (2–6 graczy).</p>
  <h3>Przygotowanie</h3>
  <ul>
    <li><b>24 karty Organów</b> (23 standardowe + 1 <b>Dziki Organ</b>) są rozdawane po równo wszystkim graczom (nadmiarowe trafiają do pudełka).</li>
    <li>Każdy dostaje po 5 ukrytych kart ze <b>102-kartowej oryginalnej talii Akcji i Ataku</b>. Zaczyna gracz z <b>Dzikim Organem</b>.</li>
  </ul>
  <h3>Twoja tura</h3>
  <ul>
    <li><b>Zagraj 1 kartę</b>: Schorzenie / Dziką Chorobę / Martwicę na organ przeciwnika, albo kartę Leczenia, Szczepionki, Taktyczną lub Biurokracji.</li>
    <li><b>Karty Natychmiastowe 🔥</b> (<i>Wzmocnienie Odporności, Epidemia, Przerzuty, Zaraźliwy, Narkolepsja, Odwrócenie Trzewi, Kriokonserwacja, Kontrola Kliniczna</i>): możesz zagrać w dowolnym momencie (nawet poza swoją turą!). Nie zużywają tury i od razu dobierasz za nie kartę zastępczą.</li>
    <li><b>Wymiana</b>: zamiast ruchu możesz wymienić 1–2 karty z ręki (poza <i>Przeziębieniem</i>, które trzeba przekazać rywalowi).</li>
    <li>2 schorzenia usuwają zwykły organ (4 dla Dzikiego Organu). Karty z dopiskiem <b>USUŃ</b> oraz <b>Martwica</b> natychmiast usuwają wskazany organ (na Dzikim Organie liczą się jako 2 schorzenia).</li>
  </ul>
  <h3>Wybrane karty specjalne</h3>
  <ul>
    <li>🦠 <b>Schorzenia (55)</b> – pasują do wskazanych ikonami organów (np. <i>Miłość!</i> atakuje Serce lub Żołądek albo natychmiast USUWA Mózg; <i>Wymioty!</i> atakują Żołądek, Przełyk, Język lub Zęby).</li>
    <li>Ⓦ <b>Dzikie Choroby (9) + Epidemia 🔥 (3)</b> – działają jak Schorzenie na dowolny organ.</li>
    <li>💀 <b>Martwica (4)</b> – natychmiast niszczy organ przeciwnika.</li>
    <li>🔥 <b>Przerzuty (2)</b> – po udanym ataku rozprzestrzenia chorobę na inny organ tego samego przeciwnika.</li>
    <li>🤧 <b>Zaraźliwy! 🔥 (3)</b> – gdy ktoś zaatakuje Twój organ, możesz natychmiast odpowiedzieć Dziką Chorobą na dowolnego rywala.</li>
    <li>🛡️ <b>Wzmocnienie Odporności 🔥 (5)</b> – blokuje zagrywaną kartę rywala (także zagrania graczy ze Szczepionką oraz samo zagranie Kriokonserwacji). <b>Szczepionka (3)</b> – przez 2 tury chroni Twoje organy przed kartami Schorzeń, Dzikimi i Martwicą (nie chroni przed <i>Zaraźliwym!</i> ani kartami taktycznymi jak <i>Przeszczep!</i>). <b>Kriokonserwacja 🔥 (1)</b> – przez 2 tury brak ruchów, ale całkowita niewrażliwość na KAŻDY ruch przeciwników (w tym <i>Przeszczep!</i> i <i>Zaraźliwego!</i>).</li>
    <li>💧 <b>Lekarstwo (2)</b> / <b>Cud Medycyny (1)</b> – leczą odpowiednio 1 lub do 2 schorzeń z własnych organów.</li>
    <li>♟️ <b>Przeszczep (1)</b> – zabierasz wybrany organ od przeciwnika wraz z dolegliwościami dla siebie (nie wymieniasz się organami; 1× na grę). <b>To Żyje! (1)</b> – wskrzesza odrzucony wcześniej organ (1× na grę).</li>
    <li>😴 <b>Uśpienie (2)</b> / <b>Narkolepsja 🔥 (2)</b> – wyłączają przeciwnika z gry i obrony odpowiednio na 2 lub 1 turę.</li>
    <li>📋 <b>Pomylone Karty (1)</b> – gracze odrzucają ręce na stos odrzuconych, po czym tasujemy stos odrzuconych i rozdajemy z niego po 5 kart (reszta stosu odrzuconych zostaje!). <b>Kontrola Kliniczna 🔥 (1)</b>, <b>Badania (2)</b>, <b>Zgodnie z Przepisami (1)</b> – nie do zablokowania!</li>
    <li>☠️ <b>Zatrucie (1)</b> – po dobraniu ze stosu musisz natychmiast usunąć jeden ze swoich organów.</li>
  </ul>`;
  document.getElementById("modal").classList.remove("hidden");
}

// ------------------------------------------------------------------ start
(async function boot() {
  try { info = await (await fetch("/api/info", { headers: NGROK_HDR })).json(); } catch { }
  const room = roomFromUrl() || "";
  const saved = room && loadSession(room);
  if (saved) { session = saved; poll(); return; }
  renderHome();
})();
