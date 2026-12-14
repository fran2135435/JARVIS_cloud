import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import Flask, Response, jsonify, render_template_string, request
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"
app = Flask(__name__)

api_key = os.environ.get("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=api_key) if api_key else None

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="120" fill="#030811"/>
  <circle cx="256" cy="256" r="188" fill="none" stroke="#00f0ff" stroke-width="14" opacity="0.55"/>
  <circle cx="256" cy="256" r="148" fill="none" stroke="#00f0ff" stroke-width="18" stroke-dasharray="42 18"/>
  <circle cx="256" cy="256" r="92" fill="none" stroke="#ffb703" stroke-width="8"/>
  <circle cx="256" cy="256" r="46" fill="#00f0ff"/>
</svg>"""

MANIFEST_JSON = """{
  "name": "J.A.R.V.I.S. STARK HUD",
  "short_name": "JARVIS HUD",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#030811",
  "theme_color": "#030811",
  "icons": [
    {
      "src": "/icon.svg",
      "sizes": "any",
      "type": "image/svg+xml",
      "purpose": "any maskable"
    }
  ]
}"""

SW_JS = """
self.addEventListener('install', (e) => { self.skipWaiting(); });
self.addEventListener('activate', (e) => { e.waitUntil(clients.claim()); });
self.addEventListener('fetch', (e) => { e.respondWith(fetch(e.request)); });
"""

HTML_UI = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <meta name="theme-color" content="#030811" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <link rel="manifest" href="/manifest.json" />
  <link rel="icon" href="/icon.svg" type="image/svg+xml" />
  <title>J.A.R.V.I.S. // STARK MARK VII HUD</title>
  <style>
    :root {
      --bg: #030811;
      --bg-2: #07162b;
      --panel: rgba(7, 20, 38, 0.88);
      --panel-2: rgba(11, 31, 58, 0.72);
      --cyan: #00f0ff;
      --cyan-soft: rgba(0, 240, 255, 0.18);
      --cyan-border: rgba(0, 240, 255, 0.34);
      --gold: #ffb703;
      --gold-soft: rgba(255, 183, 3, 0.15);
      --text: #e8fbff;
      --muted: #7aa6ba;
      --ok: #00f59b;
      --warn: #ffb703;
      --err: #ff4d6d;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }

    body {
      background:
        radial-gradient(circle at 50% 0%, rgba(0, 240, 255, 0.14) 0%, transparent 45%),
        radial-gradient(circle at 15% 85%, rgba(255, 183, 3, 0.08) 0%, transparent 40%),
        linear-gradient(180deg, var(--bg-2) 0%, var(--bg) 68%);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      justify-content: center;
      padding: 14px 12px 28px;
      overflow-x: hidden;
    }

    .hud-shell {
      width: 100%;
      max-width: 860px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      position: relative;
    }

    /* CABECERA STARK */
    .topbar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      border-radius: 16px;
      padding: 12px 16px;
      box-shadow: 0 0 28px rgba(0, 240, 255, 0.08), inset 0 0 18px rgba(0, 240, 255, 0.04);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .brand-title {
      font-size: 1.18rem;
      font-weight: 900;
      letter-spacing: 3.5px;
      color: var(--cyan);
      text-shadow: 0 0 14px rgba(0, 240, 255, 0.45);
    }

    .mark-badge {
      font-size: 0.66rem;
      font-weight: 800;
      letter-spacing: 1px;
      color: var(--gold);
      background: var(--gold-soft);
      border: 1px solid rgba(255, 183, 3, 0.45);
      padding: 3px 8px;
      border-radius: 999px;
      text-transform: uppercase;
    }

    .top-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
    }

    .chip-btn {
      background: var(--panel-2);
      border: 1px solid var(--cyan-border);
      color: var(--text);
      padding: 6px 10px;
      border-radius: 10px;
      font-size: 0.76rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease, border-color 0.15s ease, background 0.15s ease;
    }

    .chip-btn:hover { border-color: var(--cyan); background: var(--cyan-soft); }
    .chip-btn:active { transform: scale(0.97); }

    .install-btn {
      display: none;
      background: rgba(0, 240, 255, 0.22);
      border: 1px solid var(--cyan);
      color: var(--cyan);
      font-weight: 800;
    }

    .net-pill {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 0.76rem;
      color: var(--muted);
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(0, 0, 0, 0.28);
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .led {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ok);
      box-shadow: 0 0 10px var(--ok);
    }

    /* NÚCLEO ARC REACTOR + TELEMETRÍA */
    .arc-stage {
      display: grid;
      grid-template-columns: 148px 1fr;
      gap: 16px;
      align-items: center;
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      border-radius: 18px;
      padding: 14px 18px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    }

    @media (max-width: 600px) {
      .arc-stage { grid-template-columns: 1fr; justify-items: center; text-align: center; }
    }

    .arc-reactor {
      width: 112px;
      height: 112px;
      border-radius: 50%;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      background: radial-gradient(circle, rgba(0, 240, 255, 0.22) 0%, rgba(0, 240, 255, 0.03) 72%);
      box-shadow: 0 0 28px rgba(0, 240, 255, 0.28), inset 0 0 22px rgba(0, 240, 255, 0.22);
    }

    .ring-outer {
      position: absolute;
      inset: 4px;
      border-radius: 50%;
      border: 2px solid rgba(0, 240, 255, 0.55);
      border-top-color: var(--gold);
      animation: spinCW 8s linear infinite;
    }

    .ring-mid {
      position: absolute;
      inset: 18px;
      border-radius: 50%;
      border: 2px dashed var(--cyan);
      animation: spinCCW 13s linear infinite;
    }

    .ring-inner {
      position: absolute;
      inset: 34px;
      border-radius: 50%;
      border: 2px solid rgba(0, 240, 255, 0.75);
      background: radial-gradient(circle, #ffffff 0%, var(--cyan) 55%, rgba(0, 240, 255, 0.15) 100%);
      box-shadow: 0 0 20px var(--cyan);
    }

    .arc-reactor.active .ring-outer { animation-duration: 2.2s; border-top-color: var(--ok); }
    .arc-reactor.active .ring-mid { animation-duration: 3s; }
    .arc-reactor.active .ring-inner { transform: scale(1.12); transition: transform 0.2s ease; }

    @keyframes spinCW { to { transform: rotate(360deg); } }
    @keyframes spinCCW { to { transform: rotate(-360deg); } }

    .telemetry-title {
      font-size: 0.76rem;
      letter-spacing: 2px;
      text-transform: uppercase;
      color: var(--cyan);
      font-weight: 800;
      margin-bottom: 4px;
    }

    .telemetry-sub {
      font-size: 0.92rem;
      color: var(--text);
      margin-bottom: 8px;
    }

    .telemetry-meta {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 0.78rem;
      color: var(--muted);
    }

    @media (max-width: 600px) {
      .telemetry-meta { justify-content: center; }
    }

    .meta-tag {
      background: rgba(0, 240, 255, 0.07);
      border: 1px solid rgba(0, 240, 255, 0.18);
      padding: 4px 9px;
      border-radius: 8px;
    }

    /* BANNER TEMPORIZADOR */
    .timer-banner {
      display: none;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      background: var(--gold-soft);
      border: 1px solid var(--gold);
      color: var(--gold);
      padding: 9px 14px;
      border-radius: 12px;
      font-size: 0.88rem;
      font-weight: 700;
    }

    /* NAVEGACIÓN DE PESTAÑAS */
    .nav-tabs {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .nav-tab {
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      color: var(--muted);
      padding: 9px 10px;
      border-radius: 12px;
      font-size: 0.82rem;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .nav-tab.active {
      color: var(--cyan);
      border-color: var(--cyan);
      background: rgba(0, 240, 255, 0.14);
      box-shadow: 0 0 16px rgba(0, 240, 255, 0.12);
    }

    .view { display: none; flex-direction: column; gap: 10px; }
    .view.active { display: flex; }

    /* ATAJOS RÁPIDOS */
    .quick-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
    }

    @media (max-width: 680px) {
      .quick-grid { grid-template-columns: repeat(2, 1fr); }
    }

    .quick-card {
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      color: var(--text);
      padding: 9px 11px;
      border-radius: 12px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      text-align: left;
      transition: border-color 0.15s ease, background 0.15s ease;
    }

    .quick-card:hover { border-color: var(--cyan); background: rgba(0, 240, 255, 0.13); }

    /* CONSOLA DE DIÁLOGO */
    .log-box {
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      border-radius: 16px;
      padding: 14px;
      height: 310px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .bubble {
      max-width: 88%;
      padding: 10px 13px;
      border-radius: 13px;
      font-size: 0.9rem;
      line-height: 1.45;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .bubble.user {
      align-self: flex-end;
      background: rgba(0, 240, 255, 0.17);
      border: 1px solid rgba(0, 240, 255, 0.4);
    }

    .bubble.jarvis {
      align-self: flex-start;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.12);
    }

    .bubble-who {
      font-size: 0.65rem;
      font-weight: 800;
      letter-spacing: 1.2px;
      color: var(--cyan);
      margin-bottom: 3px;
      text-transform: uppercase;
    }

    /* PANELES SECUNDARIOS */
    .card {
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      border-radius: 16px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .card-title {
      font-size: 0.88rem;
      font-weight: 800;
      color: var(--cyan);
      letter-spacing: 0.6px;
    }

    .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }

    textarea, .field-input {
      width: 100%;
      background: rgba(3, 8, 17, 0.85);
      border: 1px solid var(--cyan-border);
      border-radius: 11px;
      padding: 10px 12px;
      color: var(--text);
      font-size: 0.88rem;
      outline: none;
    }

    textarea { min-height: 105px; resize: vertical; }
    textarea:focus, .field-input:focus { border-color: var(--cyan); }

    /* BARRA DE COMANDO INFERIOR */
    .cmd-form {
      display: flex;
      gap: 8px;
      align-items: stretch;
    }

    .cmd-input {
      flex: 1;
      background: var(--panel);
      border: 1px solid var(--cyan-border);
      border-radius: 13px;
      padding: 12px 14px;
      color: var(--text);
      font-size: 0.94rem;
      outline: none;
    }

    .cmd-input:focus { border-color: var(--cyan); box-shadow: 0 0 14px rgba(0, 240, 255, 0.16); }

    .send-btn {
      background: var(--cyan);
      color: #03101c;
      border: none;
      border-radius: 13px;
      padding: 0 18px;
      font-weight: 800;
      font-size: 0.9rem;
      cursor: pointer;
    }

    .mic-btn {
      background: var(--panel);
      color: var(--cyan);
      border: 1px solid var(--cyan);
      border-radius: 13px;
      padding: 0 14px;
      font-size: 1.05rem;
      cursor: pointer;
    }

    .mic-btn.rec { background: var(--err); border-color: var(--err); color: #fff; }

    .hint-text { font-size: 0.78rem; color: var(--muted); line-height: 1.35; }
  </style>
</head>
<body>
  <div class="hud-shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-title">J.A.R.V.I.S.</span>
        <span class="mark-badge">STARK HUD</span>
      </div>
      <div class="top-controls">
        <button id="btnVoice" class="chip-btn" type="button" onclick="toggleVoice()">🔊 Voz: ON</button>
        <button class="chip-btn" type="button" onclick="copyLastReply()">📋 Copiar</button>
        <button class="chip-btn" type="button" onclick="clearHistory()">🗑️ Limpiar</button>
        <button id="btnInstall" class="chip-btn install-btn" type="button" onclick="installPWA()">📲 Instalar</button>
        <div class="net-pill"><span class="led"></span><span id="smtpBadge">SMTP: ?</span></div>
      </div>
    </header>

    <section class="arc-stage">
      <div id="reactor" class="arc-reactor">
        <div class="ring-outer"></div>
        <div class="ring-mid"></div>
        <div class="ring-inner"></div>
      </div>
      <div>
        <div id="coreHeadline" class="telemetry-title">Sistema en línea · Todos los protocolos nominales</div>
        <div id="coreDetail" class="telemetry-sub">A sus órdenes, Señor. ¿Qué ejecutamos hoy?</div>
        <div class="telemetry-meta">
          <span id="clockTag" class="meta-tag">--:--:--</span>
          <span id="dateTag" class="meta-tag">---</span>
          <span id="latencyTag" class="meta-tag">Latencia: --</span>
        </div>
      </div>
    </section>

    <div id="timerBanner" class="timer-banner">
      <span id="timerLabel">⏱️ Temporizador: 00:00</span>
      <button class="chip-btn" type="button" onclick="stopTimer()">Cancelar</button>
    </div>

    <nav class="nav-tabs">
      <button id="tabMain" class="nav-tab active" type="button" onclick="switchView('main')">⚡ Comando</button>
      <button id="tabMail" class="nav-tab" type="button" onclick="switchView('mail')">✉️ Correo</button>
      <button id="tabTools" class="nav-tab" type="button" onclick="switchView('tools')">🛠️ Crono & Notas</button>
    </nav>

    <!-- VISTA PRINCIPAL -->
    <div id="viewMain" class="view active">
      <div class="quick-grid">
        <button class="quick-card" type="button" onclick="runCommand('Abre fotos')">📸 Abrir Fotos</button>
        <button class="quick-card" type="button" onclick="runCommand('Abre Spotify')">🎵 Spotify</button>
        <button class="quick-card" type="button" onclick="runCommand('Abre YouTube')">▶️ YouTube</button>
        <button class="quick-card" type="button" onclick="runCommand('Abre Classroom')">🎓 Classroom</button>
        <button class="quick-card" type="button" onclick="runCommand('Abre WhatsApp')">💬 WhatsApp</button>
        <button class="quick-card" type="button" onclick="runCommand('Pon un temporizador de 5 minutos')">⏱️ Timer 5m</button>
        <button class="quick-card" type="button" onclick="runCommand('Calcula 128 * 4')">🧮 Calcular</button>
        <button class="quick-card" type="button" onclick="runCommand('Dame un plan rápido de estudio y tareas para hoy')">⚡ Plan del día</button>
      </div>

      <div id="logBox" class="log-box"></div>
    </div>

    <!-- VISTA CORREO DIRECTO -->
    <div id="viewMail" class="view">
      <div class="card">
        <div class="card-title">✉️ Envío de correo (SMTP del servidor o gestor local)</div>
        <p class="hint-text">
          Si configuraste <code>SMTP_USER</code> y <code>SMTP_PASSWORD</code> en Render, se envía desde el servidor.
          También puedes pedirlo por chat diciendo: <em>"Envía un correo a nombre@correo.com diciendo que llego en 10 minutos"</em>.
        </p>
        <input id="mailTo" class="field-input" type="email" placeholder="Destinatario (ej. ejemplo@correo.com)" />
        <input id="mailSubject" class="field-input" type="text" placeholder="Asunto (ej. Informe rápido)" />
        <textarea id="mailBody" placeholder="Escribe o pide a J.A.R.V.I.S. que redacte el cuerpo del correo..."></textarea>
        <div class="row">
          <button class="send-btn" style="padding:9px 15px;" type="button" onclick="sendMailFromForm()">Enviar por SMTP</button>
          <button class="chip-btn" type="button" onclick="openMailtoFromForm()">Abrir app de correo (mailto)</button>
          <button class="chip-btn" type="button" onclick="draftMailWithAI()">✨ Redactar con J.A.R.V.I.S.</button>
        </div>
        <div id="mailStatus" class="hint-text"></div>
      </div>
    </div>

    <!-- VISTA CRONO Y NOTAS -->
    <div id="viewTools" class="view">
      <div class="card">
        <div class="card-title">⏱️ Cronómetro de precisión</div>
        <div class="row">
          <span id="chronoView" style="font-size:1.35rem;font-weight:800;color:var(--cyan);min-width:105px;">00:00.0</span>
          <button class="chip-btn" type="button" onclick="startChrono()">Iniciar</button>
          <button class="chip-btn" type="button" onclick="pauseChrono()">Pausar</button>
          <button class="chip-btn" type="button" onclick="resetChrono()">Reiniciar</button>
        </div>
      </div>

      <div class="card">
        <div class="card-title">📝 Bloc de notas local (este navegador)</div>
        <textarea id="notesArea" placeholder="Anota recordatorios, ideas o tareas..."></textarea>
        <div class="row">
          <button class="chip-btn" type="button" onclick="saveNotes()">💾 Guardar</button>
          <button class="chip-btn" type="button" onclick="runCommand('Resume estas notas en 3 puntos clave: ' + document.getElementById('notesArea').value)">✨ Resumir</button>
          <span id="notesSavedMsg" class="hint-text"></span>
        </div>
      </div>
    </div>

    <form class="cmd-form" onsubmit="handleFormSubmit(event)">
      <button id="btnMic" class="mic-btn" type="button" title="Dictar por voz" onclick="startVoiceInput()">🎙️</button>
      <input id="cmdInput" class="cmd-input" type="text" placeholder="Ordena a J.A.R.V.I.S. (ej. 'Abre fotos', 'Envía un correo a ...', 'Timer 2 min')..." autocomplete="off" />
      <button class="send-btn" type="submit">Ejecutar</button>
    </form>
  </div>

  <script>
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    }

    let deferredPrompt = null;
    const btnInstall = document.getElementById('btnInstall');
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredPrompt = e;
      btnInstall.style.display = 'inline-block';
    });

    async function installPWA() {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      await deferredPrompt.userChoice;
      deferredPrompt = null;
      btnInstall.style.display = 'none';
    }

    // Reloj y diagnóstico inicial
    const clockTag = document.getElementById('clockTag');
    const dateTag = document.getElementById('dateTag');
    const smtpBadge = document.getElementById('smtpBadge');

    function tickClock() {
      const now = new Date();
      clockTag.textContent = now.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      dateTag.textContent = now.toLocaleDateString('es-ES', { weekday: 'short', day: 'numeric', month: 'short' });
    }
    tickClock();
    setInterval(tickClock, 1000);

    fetch('/health')
      .then((r) => r.json())
      .then((d) => {
        smtpBadge.textContent = d.smtp_configured ? 'SMTP: Listo' : 'SMTP: Sin clave';
      })
      .catch(() => {
        smtpBadge.textContent = 'SMTP: ?';
      });

    // Navegación
    function switchView(name) {
      document.getElementById('tabMain').classList.toggle('active', name === 'main');
      document.getElementById('tabMail').classList.toggle('active', name === 'mail');
      document.getElementById('tabTools').classList.toggle('active', name === 'tools');
      document.getElementById('viewMain').classList.toggle('active', name === 'main');
      document.getElementById('viewMail').classList.toggle('active', name === 'mail');
      document.getElementById('viewTools').classList.toggle('active', name === 'tools');
    }

    // Voz de salida
    let voiceEnabled = true;
    const btnVoice = document.getElementById('btnVoice');
    function toggleVoice() {
      voiceEnabled = !voiceEnabled;
      btnVoice.textContent = voiceEnabled ? '🔊 Voz: ON' : '🔇 Voz: OFF';
      if (!voiceEnabled && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    }

    function speak(text) {
      if (!voiceEnabled || !('speechSynthesis' in window) || !text) return;
      try {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text.slice(0, 320));
        u.lang = 'es-ES';
        window.speechSynthesis.speak(u);
      } catch {}
    }

    // Temporizador
    let timerId = null;
    const timerBanner = document.getElementById('timerBanner');
    const timerLabel = document.getElementById('timerLabel');

    function startTimer(seconds) {
      if (timerId) clearInterval(timerId);
      let left = seconds;
      timerBanner.style.display = 'flex';
      const draw = () => {
        const m = String(Math.floor(left / 60)).padStart(2, '0');
        const s = String(left % 60).padStart(2, '0');
        timerLabel.textContent = `⏱️ Temporizador: ${m}:${s}`;
      };
      draw();
      timerId = setInterval(() => {
        left -= 1;
        if (left <= 0) {
          clearInterval(timerId);
          timerBanner.style.display = 'none';
          const msg = 'Temporizador finalizado, Señor.';
          addMessage('J.A.R.V.I.S.', msg, 'jarvis');
          speak(msg);
        } else {
          draw();
        }
      }, 1000);
    }

    function stopTimer() {
      if (timerId) clearInterval(timerId);
      timerBanner.style.display = 'none';
    }

    // Cronómetro
    let chronoStart = 0, chronoAccum = 0, chronoTimer = null;
    const chronoView = document.getElementById('chronoView');
    function drawChrono(ms) {
      const sec = ms / 1000;
      const m = String(Math.floor(sec / 60)).padStart(2, '0');
      const s = (sec % 60).toFixed(1).padStart(4, '0');
      chronoView.textContent = `${m}:${s}`;
    }
    function startChrono() {
      if (chronoTimer) return;
      chronoStart = performance.now() - chronoAccum;
      chronoTimer = setInterval(() => {
        chronoAccum = performance.now() - chronoStart;
        drawChrono(chronoAccum);
      }, 100);
    }
    function pauseChrono() {
      if (!chronoTimer) return;
      clearInterval(chronoTimer);
      chronoTimer = null;
    }
    function resetChrono() {
      pauseChrono();
      chronoAccum = 0;
      drawChrono(0);
    }

    // Notas locales
    const notesArea = document.getElementById('notesArea');
    const notesSavedMsg = document.getElementById('notesSavedMsg');
    notesArea.value = localStorage.getItem('jarvis_stark_notes') || '';
    function saveNotes() {
      localStorage.setItem('jarvis_stark_notes', notesArea.value);
      notesSavedMsg.textContent = 'Guardado en este dispositivo ✓';
      setTimeout(() => { notesSavedMsg.textContent = ''; }, 2000);
    }

    // Rutas web / apps
    const ROUTES = {
      'google fotos': 'https://photos.google.com',
      'fotos': 'https://photos.google.com',
      'galeria': 'https://photos.google.com',
      'galería': 'https://photos.google.com',
      'spotify': 'https://open.spotify.com',
      'youtube': 'https://www.youtube.com',
      'google': 'https://www.google.com',
      'whatsapp': 'https://web.whatsapp.com',
      'classroom': 'https://classroom.google.com',
      'gmail': 'https://mail.google.com',
      'drive': 'https://drive.google.com',
      'traductor': 'https://translate.google.com',
      'mapas': 'https://maps.google.com',
      'maps': 'https://maps.google.com',
      'wikipedia': 'https://es.wikipedia.org',
      'github': 'https://github.com',
      'netflix': 'https://www.netflix.com',
      'twitch': 'https://www.twitch.tv'
    };

    function isIOS() {
      return /iPad|iPhone|iPod/.test(navigator.userAgent) ||
             (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    }

    function openTarget(key, url) {
      if ((key === 'fotos' || key === 'galeria' || key === 'galería') && isIOS()) {
        window.location.href = 'photos-redirect://';
        setTimeout(() => window.open(url, '_blank'), 750);
        return;
      }
      window.open(url, '_blank');
    }

    function safeCalc(expr) {
      const clean = expr.replace(/,/g, '.').replace(/x/gi, '*').replace(/÷/g, '/');
      if (!/^[0-9+\-*/().%\s]+$/.test(clean)) return null;
      try {
        const val = Function('"use strict"; return (' + clean + ')')();
        return (typeof val === 'number' && Number.isFinite(val)) ? val : null;
      } catch {
        return null;
      }
    }

    function localAction(text) {
      const t = text.toLowerCase().trim();

      if (t === 'qué hora es' || t === 'que hora es' || t === 'hora') {
        return 'Son las ' + new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) + ', Señor.';
      }
      if (t === 'qué día es' || t === 'que dia es' || t === 'fecha') {
        return 'Hoy es ' + new Date().toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) + ', Señor.';
      }

      const mCalc = t.match(/^(?:calcula|cuanto es|cuánto es)\s+(.+)$/);
      if (mCalc) {
        const ans = safeCalc(mCalc[1]);
        if (ans !== null) return `Resultado: ${ans}, Señor.`;
      }

      const mMin = t.match(/temporizador(?:\s+de)?\s+(\d+)\s*min/);
      const mSec = t.match(/temporizador(?:\s+de)?\s+(\d+)\s*seg/);
      if (mMin) {
        const n = parseInt(mMin[1], 10);
        startTimer(n * 60);
        return `Temporizador iniciado a ${n} ${n === 1 ? 'minuto' : 'minutos'}, Señor.`;
      }
      if (mSec) {
        const n = parseInt(mSec[1], 10);
        startTimer(n);
        return `Temporizador iniciado a ${n} segundos, Señor.`;
      }

      const mYT = t.match(/(?:busca|pon|reproduce)\s+(.+?)\s+en\s+youtube$/);
      if (mYT) {
        window.open(`https://www.youtube.com/results?search_query=${encodeURIComponent(mYT[1].trim())}`, '_blank');
        return `Buscando "${mYT[1].trim()}" en YouTube, Señor.`;
      }

      const mSearch = t.match(/^busca\s+(.+)$/);
      if (mSearch) {
        window.open(`https://www.google.com/search?q=${encodeURIComponent(mSearch[1].trim())}`, '_blank');
        return `Buscando "${mSearch[1].trim()}" en Google, Señor.`;
      }

      if (/\b(abre|abrir|pon|lanza|ver)\b/.test(t)) {
        const keys = Object.keys(ROUTES).sort((a, b) => b.length - a.length);
        for (const k of keys) {
          if (t.includes(k)) {
            openTarget(k, ROUTES[k]);
            return `Abriendo ${k.charAt(0).toUpperCase() + k.slice(1)}, Señor.`;
          }
        }
      }

      return null;
    }

    // Correo real por SMTP
    async function dispatchSMTP(to, subject, body) {
      const res = await fetch('/send-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ to, subject, body })
      });
      const data = await res.json();
      if (res.ok && data.ok) {
        return { ok: true, msg: data.message || `Correo enviado a ${to}, Señor.` };
      }
      return { ok: false, msg: data.error || 'Error SMTP desconocido.' };
    }

    async function maybeSendEmailFromText(text) {
      const mEmail = text.match(/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/);
      const intentSend = /\b(env[ií]a|enviale|envíale|manda|mándale|correo|email|mail)\b/i.test(text);
      if (!mEmail || !intentSend) return null;

      const to = mEmail[1];
      let subject = 'Mensaje de J.A.R.V.I.S.';
      let body = text;

      try {
        const r = await fetch('/command', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: `Redacta un correo breve en español para esta petición: "${text}". Responde SOLO así:\nASUNTO: <asunto>\nCUERPO:\n<cuerpo>`,
            history: []
          })
        });
        const d = await r.json();
        const raw = d.reply || '';
        const ms = raw.match(/ASUNTO:\s*(.+)/i);
        const mb = raw.match(/CUERPO:\s*([\s\S]+)/i);
        if (ms) subject = ms[1].trim();
        if (mb) body = mb[1].trim();
      } catch {}

      const sent = await dispatchSMTP(to, subject, body);
      if (sent.ok) {
        return `${sent.msg} Asunto: "${subject}".`;
      }
      const mailtoUrl = `mailto:${encodeURIComponent(to)}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      return `SMTP no envió el correo (${sent.msg}). Pulsa o copia este enlace para abrir tu correo listo: ${mailtoUrl}`;
    }

    const mailStatus = document.getElementById('mailStatus');
    async function sendMailFromForm() {
      const to = document.getElementById('mailTo').value.trim();
      const subject = document.getElementById('mailSubject').value.trim() || 'Mensaje de J.A.R.V.I.S.';
      const body = document.getElementById('mailBody').value.trim();
      if (!to || !body) {
        mailStatus.textContent = 'Completa destinatario y cuerpo antes de enviar.';
        return;
      }
      mailStatus.textContent = 'Enviando por SMTP...';
      const r = await dispatchSMTP(to, subject, body);
      mailStatus.textContent = r.msg;
      addMessage('J.A.R.V.I.S.', r.msg, 'jarvis');
    }

    function openMailtoFromForm() {
      const to = document.getElementById('mailTo').value.trim();
      const subject = encodeURIComponent(document.getElementById('mailSubject').value.trim() || 'Mensaje de J.A.R.V.I.S.');
      const body = encodeURIComponent(document.getElementById('mailBody').value.trim() || '');
      window.location.href = `mailto:${encodeURIComponent(to)}?subject=${subject}&body=${body}`;
    }

    async function draftMailWithAI() {
      const prompt = document.getElementById('mailBody').value.trim() || document.getElementById('mailSubject').value.trim();
      if (!prompt) {
        mailStatus.textContent = 'Escribe una idea en el asunto o cuerpo para que J.A.R.V.I.S. la redacte.';
        return;
      }
      mailStatus.textContent = 'Redactando...';
      try {
        const res = await fetch('/command', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: `Redacta solo el cuerpo de un correo claro y directo en español sobre: "${prompt}"`,
            history: []
          })
        });
        const data = await res.json();
        if (data.reply) {
          document.getElementById('mailBody').value = data.reply.trim();
          mailStatus.textContent = 'Borrador listo ✓';
        }
      } catch {
        mailStatus.textContent = 'No se pudo redactar.';
      }
    }

    // Chat + historial
    const logBox = document.getElementById('logBox');
    const cmdInput = document.getElementById('cmdInput');
    const reactor = document.getElementById('reactor');
    const coreHeadline = document.getElementById('coreHeadline');
    const coreDetail = document.getElementById('coreDetail');
    const latencyTag = document.getElementById('latencyTag');
    const btnMic = document.getElementById('btnMic');

    let lastReply = '';
    let chatHist = JSON.parse(localStorage.getItem('jarvis_stark_hist') || '[]');

    function renderBubble(who, text, cls) {
      const el = document.createElement('div');
      el.className = 'bubble ' + cls;
      const head = document.createElement('div');
      head.className = 'bubble-who';
      head.textContent = who;
      const content = document.createElement('div');
      content.textContent = text;
      el.appendChild(head);
      el.appendChild(content);
      logBox.appendChild(el);
      logBox.scrollTop = logBox.scrollHeight;
    }

    function addMessage(who, text, cls, persist = true) {
      renderBubble(who, text, cls);
      if (cls === 'jarvis') lastReply = text;
      if (persist && (cls === 'user' || cls === 'jarvis')) {
        chatHist.push({ role: cls === 'user' ? 'user' : 'model', text, who });
        chatHist = chatHist.slice(-24);
        localStorage.setItem('jarvis_stark_hist', JSON.stringify(chatHist));
      }
    }

    function initHistory() {
      if (!chatHist.length) {
        renderBubble(
          'J.A.R.V.I.S.',
          'Interfaz STARK HUD operativa, Señor. Pídame abrir apps o webs, poner temporizadores, calcular, redactar o enviar correos.',
          'jarvis'
        );
        return;
      }
      for (const item of chatHist) {
        const cls = item.role === 'user' ? 'user' : 'jarvis';
        renderBubble(item.who || (cls === 'user' ? 'Señor' : 'J.A.R.V.I.S.'), item.text, cls);
        if (cls === 'jarvis') lastReply = item.text;
      }
    }
    initHistory();

    function clearHistory() {
      chatHist = [];
      localStorage.removeItem('jarvis_stark_hist');
      logBox.innerHTML = '';
      renderBubble('J.A.R.V.I.S.', 'Memoria de sesión purgada, Señor.', 'jarvis');
    }

    async function copyLastReply() {
      if (!lastReply || !navigator.clipboard) return;
      try {
        await navigator.clipboard.writeText(lastReply);
        coreDetail.textContent = 'Última respuesta copiada al portapapeles, Señor.';
      } catch {}
    }

    async function runCommand(rawText) {
      const text = (rawText || '').trim();
      if (!text) return;
      switchView('main');

      addMessage('Señor', text, 'user');
      reactor.classList.add('active');
      coreHeadline.textContent = 'Procesando orden...';
      coreDetail.textContent = text;

      const t0 = performance.now();

      const localRes = localAction(text);
      if (localRes) {
        latencyTag.textContent = 'Latencia: 0 ms (local)';
        addMessage('J.A.R.V.I.S.', localRes, 'jarvis');
        speak(localRes);
        reactor.classList.remove('active');
        coreHeadline.textContent = 'Sistema en línea · Todos los protocolos nominales';
        coreDetail.textContent = localRes;
        return;
      }

      try {
        const mailRes = await maybeSendEmailFromText(text);
        if (mailRes) {
          latencyTag.textContent = `Latencia: ${Math.round(performance.now() - t0)} ms`;
          addMessage('J.A.R.V.I.S.', mailRes, 'jarvis');
          speak(mailRes);
          reactor.classList.remove('active');
          coreHeadline.textContent = 'Sistema en línea · Todos los protocolos nominales';
          coreDetail.textContent = mailRes;
          return;
        }
      } catch (e) {
        const errMsg = `Fallo al intentar enviar correo: ${e.message || e}`;
        addMessage('Sistema', errMsg, 'jarvis', false);
        reactor.classList.remove('active');
        coreHeadline.textContent = 'Aviso de sistema';
        coreDetail.textContent = errMsg;
        return;
      }

      try {
        const res = await fetch('/command', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text, history: chatHist.slice(-8) })
        });
        const data = await res.json();
        latencyTag.textContent = `Latencia: ${Math.round(performance.now() - t0)} ms`;
        const reply = data.reply || data.error || 'Sin respuesta del núcleo.';
        addMessage('J.A.R.V.I.S.', reply, 'jarvis');
        speak(reply);
        coreDetail.textContent = reply;
      } catch (e) {
        const netErr = `Error de conexión con el servidor: ${e.message || e}`;
        addMessage('Sistema', netErr, 'jarvis', false);
        coreDetail.textContent = netErr;
      } finally {
        reactor.classList.remove('active');
        coreHeadline.textContent = 'Sistema en línea · Todos los protocolos nominales';
      }
    }

    function handleFormSubmit(e) {
      e.preventDefault();
      const val = cmdInput.value;
      cmdInput.value = '';
      runCommand(val);
    }

    function startVoiceInput() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        coreDetail.textContent = 'Tu navegador no soporta dictado por voz directo; usa el micrófono del teclado.';
        return;
      }
      const rec = new SR();
      rec.lang = 'es-ES';
      rec.interimResults = false;
      btnMic.classList.add('rec');
      coreHeadline.textContent = 'Escuchando voz...';
      rec.onresult = (ev) => {
        if (ev.results && ev.results[0] && ev.results[0][0]) {
          runCommand(ev.results[0][0].transcript);
        }
      };
      rec.onerror = () => {
        coreDetail.textContent = 'No se pudo capturar el audio.';
      };
      rec.onend = () => {
        btnMic.classList.remove('rec');
        if (!reactor.classList.contains('active')) {
          coreHeadline.textContent = 'Sistema en línea · Todos los protocolos nominales';
        }
      };
      rec.start();
    }
  </script>
</body>
</html>
"""


def send_smtp_email(to_addr: str, subject: str, body: str):
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
    port = int(os.environ.get("SMTP_PORT", "587").strip())
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip()
    sender = (os.environ.get("SMTP_FROM") or user).strip()

    if not user or not password:
        raise RuntimeError("Faltan SMTP_USER o SMTP_PASSWORD en las variables de entorno de Render.")

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(sender, [to_addr], msg.as_string())


@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_UI)


@app.route("/manifest.json", methods=["GET"])
def manifest():
    return Response(MANIFEST_JSON, mimetype="application/manifest+json")


@app.route("/sw.js", methods=["GET"])
def sw():
    return Response(SW_JS, mimetype="application/javascript")


@app.route("/icon.svg", methods=["GET"])
def icon():
    return Response(ICON_SVG, mimetype="image/svg+xml")


@app.route("/health", methods=["GET"])
def health():
    smtp_ok = bool(os.environ.get("SMTP_USER", "").strip() and os.environ.get("SMTP_PASSWORD", "").strip())
    return jsonify({"status": "ok", "model": MODEL_NAME, "smtp_configured": smtp_ok})


@app.route("/send-email", methods=["POST"])
def send_email():
    data = request.get_json(silent=True) or {}
    to_addr = (data.get("to") or "").strip()
    subject = (data.get("subject") or "Mensaje de J.A.R.V.I.S.").strip()
    body = (data.get("body") or "").strip()

    if not to_addr or not body:
        return jsonify({"error": "Faltan 'to' o 'body'."}), 400

    try:
        send_smtp_email(to_addr, subject, body)
        return jsonify({"ok": True, "message": f"Correo enviado por SMTP a {to_addr}, Señor."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/command", methods=["POST"])
def command():
    if not client:
        return jsonify({"error": "Falta GEMINI_API_KEY en el servidor."}), 500

    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Falta el campo 'text'."}), 400

    history_in = data.get("history") or []
    contents = []
    for item in history_in[-8:]:
        role = "model" if item.get("role") == "model" else "user"
        txt = (item.get("text") or "").strip()
        if txt:
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=txt)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=text)]))

    t0 = time.perf_counter()
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Eres J.A.R.V.I.S., el asistente inteligente de Tony Stark / 'Señor'. "
                    "Habla en español con elegancia, rapidez y precisión, tratándolo siempre como 'Señor'. "
                    "No des rodeos ni tutoriales largos; responde de forma directa y útil en 1 a 3 frases."
                ),
                temperature=0.6,
            ),
        )
        reply = (response.text or "").strip() or "A sus órdenes, Señor."
        elapsed_ms = round((time.perf_counter() - t0) * 1000)
        return jsonify({"reply": reply, "elapsed_ms": elapsed_ms})
    except Exception as e:
        return jsonify({"error": f"Fallo en el núcleo: {e}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)