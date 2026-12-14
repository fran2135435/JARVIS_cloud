import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import Flask, Response, jsonify, render_template_string, request
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"
app = Flask(__name__)

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="110" fill="#050b14"/>
  <circle cx="256" cy="256" r="175" fill="none" stroke="#00f0ff" stroke-width="18"/>
  <circle cx="256" cy="256" r="115" fill="none" stroke="#00f0ff" stroke-width="10" stroke-dasharray="28 18"/>
  <circle cx="256" cy="256" r="56" fill="#00f0ff"/>
</svg>"""

MANIFEST_JSON = """{
  "name": "J.A.R.V.I.S. GOAT",
  "short_name": "JARVIS",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#050b14",
  "theme_color": "#050b14",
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

HTML_UI = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <meta name="theme-color" content="#050b14" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <link rel="manifest" href="/manifest.json" />
  <link rel="icon" href="/icon.svg" type="image/svg+xml" />
  <title>J.A.R.V.I.S. // GOAT SUITE</title>
  <style>
    :root {
      --bg: #040911;
      --panel: rgba(9, 24, 44, 0.92);
      --cyan: #00f0ff;
      --gold: #ffb703;
      --cyan-dim: rgba(0, 240, 255, 0.24);
      --text: #e2f9ff;
      --muted: #78a5b8;
      --ok: #00ff9d;
      --err: #ff4d6d;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
    body {
      background: radial-gradient(circle at 50% 8%, #0d2647 0%, var(--bg) 72%);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 12px 10px 26px;
    }
    .container { width: 100%; max-width: 780px; display: flex; flex-direction: column; gap: 11px; }
    header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
      background: var(--panel); border: 1px solid var(--cyan-dim);
      border-radius: 14px; padding: 11px 15px;
    }
    .title { font-size: 1.12rem; font-weight: 800; letter-spacing: 3px; color: var(--cyan); }
    .goat-tag {
      font-size: 0.65rem; background: rgba(255, 183, 3, 0.18); color: var(--gold);
      border: 1px solid rgba(255, 183, 3, 0.5); padding: 2px 7px; border-radius: 6px; margin-left: 7px;
    }
    .right-head { display: flex; flex-wrap: wrap; align-items: center; gap: 7px; }
    .mini-btn {
      background: rgba(0, 240, 255, 0.1); border: 1px solid var(--cyan-dim); color: var(--text);
      border-radius: 8px; padding: 5px 9px; font-size: 0.75rem; cursor: pointer;
    }
    .mini-btn:hover { border-color: var(--cyan); }
    .install-btn {
      display: none; background: rgba(0, 240, 255, 0.2);
      border: 1px solid var(--cyan); color: var(--cyan);
      border-radius: 8px; padding: 5px 10px; font-size: 0.75rem; font-weight: 700; cursor: pointer;
    }
    .status { display: flex; align-items: center; gap: 6px; font-size: 0.78rem; color: var(--muted); }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 10px var(--ok); }

    .top-hud {
      display: grid; grid-template-columns: 120px 1fr; gap: 12px; align-items: center;
      background: var(--panel); border: 1px solid var(--cyan-dim); border-radius: 14px; padding: 10px 14px;
    }
    @media (max-width: 540px) { .top-hud { grid-template-columns: 1fr; justify-items: center; text-align: center; } }
    .reactor {
      width: 78px; height: 78px; border-radius: 50%; border: 3px solid var(--cyan);
      box-shadow: 0 0 22px rgba(0, 240, 255, 0.35), inset 0 0 18px rgba(0, 240, 255, 0.35);
      display: flex; align-items: center; justify-content: center; position: relative; margin: 0 auto;
    }
    .reactor::before {
      content: ""; width: 50px; height: 50px; border-radius: 50%;
      border: 2px dashed var(--cyan); animation: spin 10s linear infinite;
    }
    .reactor::after {
      content: ""; position: absolute; width: 20px; height: 20px; border-radius: 50%;
      background: radial-gradient(circle, #ffffff 0%, var(--cyan) 70%, transparent 100%);
    }
    .reactor.busy { animation: pulse 0.8s ease-in-out infinite alternate; }
    @keyframes spin { to { transform: rotate(360deg); } }
    @keyframes pulse { from { transform: scale(0.95); } to { transform: scale(1.08); } }
    .core-label { font-size: 0.74rem; letter-spacing: 1.5px; color: var(--cyan); text-transform: uppercase; margin-bottom: 4px; }
    .clock-line { font-size: 0.85rem; color: var(--muted); }

    .banner {
      display: none; justify-content: space-between; align-items: center; gap: 10px;
      background: rgba(255, 183, 3, 0.14); border: 1px solid var(--gold);
      color: var(--gold); padding: 8px 14px; border-radius: 12px; font-size: 0.86rem; font-weight: 600;
    }

    .tabs { display: flex; gap: 6px; }
    .tab-btn {
      flex: 1; background: var(--panel); border: 1px solid var(--cyan-dim); color: var(--muted);
      padding: 8px; border-radius: 10px; font-size: 0.82rem; font-weight: 600; cursor: pointer;
    }
    .tab-btn.active { color: var(--cyan); border-color: var(--cyan); background: rgba(0, 240, 255, 0.12); }

    .panel-view { display: none; flex-direction: column; gap: 10px; }
    .panel-view.active { display: flex; }

    .quick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; }
    @media (max-width: 640px) { .quick-grid { grid-template-columns: repeat(2, 1fr); } }
    .quick-btn {
      background: var(--panel); border: 1px solid var(--cyan-dim); color: var(--text);
      padding: 8px 10px; border-radius: 10px; font-size: 0.8rem; cursor: pointer; text-align: left;
    }
    .quick-btn:hover, .quick-btn:active { border-color: var(--cyan); background: rgba(0, 240, 255, 0.14); }

    .chat-box {
      background: var(--panel); border: 1px solid var(--cyan-dim); border-radius: 14px;
      padding: 12px; height: 280px; overflow-y: auto; display: flex; flex-direction: column; gap: 9px;
    }
    .msg { max-width: 88%; padding: 9px 12px; border-radius: 12px; font-size: 0.9rem; line-height: 1.4; white-space: pre-wrap; word-break: break-word; }
    .msg.user { align-self: flex-end; background: rgba(0, 240, 255, 0.16); border: 1px solid rgba(0, 240, 255, 0.35); }
    .msg.jarvis { align-self: flex-start; background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.12); }
    .msg-sender { font-size: 0.66rem; letter-spacing: 1px; color: var(--cyan); margin-bottom: 3px; text-transform: uppercase; }

    .tools-card {
      background: var(--panel); border: 1px solid var(--cyan-dim); border-radius: 14px;
      padding: 13px; display: flex; flex-direction: column; gap: 10px;
    }
    .row-flex { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    textarea {
      width: 100%; min-height: 110px; background: rgba(4, 9, 17, 0.8); border: 1px solid var(--cyan-dim);
      border-radius: 10px; padding: 10px; color: var(--text); font-size: 0.88rem; resize: vertical; outline: none;
    }
    textarea:focus { border-color: var(--cyan); }

    .input-bar { display: flex; gap: 7px; }
    input[type="text"] {
      flex: 1; background: var(--panel); border: 1px solid var(--cyan-dim);
      border-radius: 12px; padding: 11px 13px; color: var(--text); font-size: 0.93rem; outline: none;
    }
    input[type="text"]:focus { border-color: var(--cyan); }
    .action-btn {
      background: var(--cyan); color: #03101c; border: none; border-radius: 12px;
      padding: 0 15px; font-weight: 700; cursor: pointer; font-size: 0.9rem;
    }
    .mic-btn {
      background: var(--panel); color: var(--cyan); border: 1px solid var(--cyan);
      border-radius: 12px; padding: 0 13px; font-size: 1.02rem; cursor: pointer;
    }
    .mic-btn.listening { background: var(--err); border-color: var(--err); color: #fff; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div><span class="title">J.A.R.V.I.S.</span><span class="goat-tag">GOAT SUITE</span></div>
      <div class="right-head">
        <button id="voiceToggle" class="mini-btn" onclick="alternarVozSalida()">🔊 Voz: ON</button>
        <button class="mini-btn" onclick="copiarUltimaRespuesta()">📋 Copiar</button>
        <button class="mini-btn" onclick="limpiarChat()">🗑️ Limpiar</button>
        <button id="installBtn" class="install-btn" onclick="instalarApp()">Instalar</button>
        <div class="status"><span class="dot"></span><span>Online</span></div>
      </div>
    </header>

    <div class="top-hud">
      <div id="reactor" class="reactor"></div>
      <div>
        <div id="coreState" class="core-label">Núcleo GOAT operativo, Señor</div>
        <div id="clockLine" class="clock-line">Cargando hora...</div>
      </div>
    </div>

    <div id="timerBanner" class="banner">
      <span id="timerText">⏱️ Temporizador: 00:00</span>
      <button onclick="cancelarTemporizador()" style="background:none;border:1px solid var(--gold);color:var(--gold);padding:3px 8px;border-radius:6px;cursor:pointer;">Cancelar</button>
    </div>

    <div class="tabs">
      <button id="tabChat" class="tab-btn active" onclick="cambiarTab('chat')">💬 Comando & Chat</button>
      <button id="tabTools" class="tab-btn" onclick="cambiarTab('tools')">🛠️ Crono, Notas & Atajos</button>
    </div>

    <div id="viewChat" class="panel-view active">
      <div class="quick-grid">
        <button class="quick-btn" onclick="enviarOrden('Abre fotos')">📸 Abrir Fotos</button>
        <button class="quick-btn" onclick="enviarOrden('Abre Spotify')">🎵 Abrir Spotify</button>
        <button class="quick-btn" onclick="enviarOrden('Abre YouTube')">▶️ Abrir YouTube</button>
        <button class="quick-btn" onclick="enviarOrden('Abre Classroom')">🎓 Classroom</button>
        <button class="quick-btn" onclick="enviarOrden('Abre WhatsApp')">💬 WhatsApp</button>
        <button class="quick-btn" onclick="enviarOrden('Abre Google')">🌐 Google</button>
        <button class="quick-btn" onclick="enviarOrden('Pon un temporizador de 5 minutos')">⏱️ Timer 5 min</button>
        <button class="quick-btn" onclick="enviarOrden('Dame un plan rápido para hoy')">⚡ Plan del día</button>
      </div>

      <div id="chatBox" class="chat-box"></div>
    </div>

    <div id="viewTools" class="panel-view">
      <div class="tools-card">
        <div style="font-weight:700;color:var(--cyan);font-size:0.88rem;">⏱️ Cronómetro en directo</div>
        <div class="row-flex">
          <span id="chronoDisplay" style="font-size:1.25rem;font-weight:700;min-width:95px;">00:00.0</span>
          <button class="mini-btn" onclick="iniciarCrono()">Iniciar</button>
          <button class="mini-btn" onclick="pausarCrono()">Pausar</button>
          <button class="mini-btn" onclick="resetCrono()">Reiniciar</button>
        </div>
      </div>

      <div class="tools-card">
        <div style="font-weight:700;color:var(--cyan);font-size:0.88rem;">📝 Bloc de notas rápido (guardado en este dispositivo)</div>
        <textarea id="quickNotes" placeholder="Escribe aquí notas, tareas o recordatorios rápidos..."></textarea>
        <div class="row-flex">
          <button class="mini-btn" onclick="guardarNotas()">💾 Guardar notas</button>
          <button class="mini-btn" onclick="enviarOrden('Resume mis notas guardadas: ' + document.getElementById('quickNotes').value)">✨ Resumir con Jarvis</button>
          <span id="notesStatus" style="font-size:0.78rem;color:var(--muted);"></span>
        </div>
      </div>
    </div>

    <form class="input-bar" onsubmit="manejarEnvio(event)">
      <button type="button" id="micBtn" class="mic-btn" title="Hablar" onclick="activarVoz()">🎙️</button>
      <input type="text" id="cmdInput" placeholder="Ej: Abre fotos, envía un correo a usuario@gmail.com diciendo hola..." autocomplete="off" />
      <button type="submit" class="action-btn">Enviar</button>
    </form>
  </div>

  <script>
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    }

    let deferredPrompt = null;
    const installBtn = document.getElementById('installBtn');
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredPrompt = e;
      installBtn.style.display = 'inline-block';
    });

    async function instalarApp() {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      await deferredPrompt.userChoice;
      deferredPrompt = null;
      installBtn.style.display = 'none';
    }

    const clockLine = document.getElementById('clockLine');
    function actualizarReloj() {
      const ahora = new Date();
      clockLine.textContent = ahora.toLocaleDateString('es-ES', {
        weekday: 'long', day: 'numeric', month: 'long'
      }) + ' · ' + ahora.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    }
    actualizarReloj();
    setInterval(actualizarReloj, 1000);

    function cambiarTab(nombre) {
      document.getElementById('tabChat').classList.toggle('active', nombre === 'chat');
      document.getElementById('tabTools').classList.toggle('active', nombre === 'tools');
      document.getElementById('viewChat').classList.toggle('active', nombre === 'chat');
      document.getElementById('viewTools').classList.toggle('active', nombre === 'tools');
    }

    let vozActiva = true;
    const voiceToggle = document.getElementById('voiceToggle');
    function alternarVozSalida() {
      vozActiva = !vozActiva;
      voiceToggle.textContent = vozActiva ? '🔊 Voz: ON' : '🔇 Voz: OFF';
      if (!vozActiva && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    }

    function hablarEnDispositivo(texto) {
      if (!vozActiva || !('speechSynthesis' in window) || !texto) return;
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(texto);
      utter.lang = 'es-ES';
      window.speechSynthesis.speak(utter);
    }

    let timerInterval = null;
    const timerBanner = document.getElementById('timerBanner');
    const timerText = document.getElementById('timerText');

    function iniciarTemporizador(segundos) {
      if (timerInterval) clearInterval(timerInterval);
      let restante = segundos;
      timerBanner.style.display = 'flex';
      const render = () => {
        const m = String(Math.floor(restante / 60)).padStart(2, '0');
        const s = String(restante % 60).padStart(2, '0');
        timerText.textContent = `⏱️ Temporizador: ${m}:${s}`;
      };
      render();
      timerInterval = setInterval(() => {
        restante -= 1;
        if (restante <= 0) {
          clearInterval(timerInterval);
          timerBanner.style.display = 'none';
          const aviso = '¡Tiempo cumplido, Señor! Su temporizador ha finalizado.';
          registrarMensaje('J.A.R.V.I.S.', aviso, 'jarvis');
          hablarEnDispositivo(aviso);
        } else {
          render();
        }
      }, 1000);
    }

    function cancelarTemporizador() {
      if (timerInterval) clearInterval(timerInterval);
      timerBanner.style.display = 'none';
    }

    let chronoStart = null;
    let chronoElapsed = 0;
    let chronoTimer = null;
    const chronoDisplay = document.getElementById('chronoDisplay');

    function renderChrono(ms) {
      const totalSec = ms / 1000;
      const mins = String(Math.floor(totalSec / 60)).padStart(2, '0');
      const secs = (totalSec % 60).toFixed(1).padStart(4, '0');
      chronoDisplay.textContent = `${mins}:${secs}`;
    }

    function iniciarCrono() {
      if (chronoTimer) return;
      chronoStart = performance.now() - chronoElapsed;
      chronoTimer = setInterval(() => {
        chronoElapsed = performance.now() - chronoStart;
        renderChrono(chronoElapsed);
      }, 100);
    }

    function pausarCrono() {
      if (!chronoTimer) return;
      clearInterval(chronoTimer);
      chronoTimer = null;
    }

    function resetCrono() {
      pausarCrono();
      chronoElapsed = 0;
      renderChrono(0);
    }

    const quickNotes = document.getElementById('quickNotes');
    const notesStatus = document.getElementById('notesStatus');
    quickNotes.value = localStorage.getItem('jarvis_notes') || '';
    function guardarNotas() {
      localStorage.setItem('jarvis_notes', quickNotes.value);
      notesStatus.textContent = 'Guardado ✓';
      setTimeout(() => { notesStatus.textContent = ''; }, 2000);
    }

    const APPS_WEB = {
      'google fotos': 'https://photos.google.com',
      'fotos': 'https://photos.google.com',
      'galeria': 'https://photos.google.com',
      'galería': 'https://photos.google.com',
      'spotify': 'https://open.spotify.com',
      'youtube': 'https://www.youtube.com',
      'google': 'https://www.google.com',
      'whatsapp': 'https://web.whatsapp.com',
      'netflix': 'https://www.netflix.com',
      'twitch': 'https://www.twitch.tv',
      'gmail': 'https://mail.google.com',
      'correo': 'https://mail.google.com',
      'drive': 'https://drive.google.com',
      'classroom': 'https://classroom.google.com',
      'traductor': 'https://translate.google.com',
      'wikipedia': 'https://es.wikipedia.org',
      'mapas': 'https://maps.google.com',
      'maps': 'https://maps.google.com',
      'calendario': 'https://calendar.google.com',
      'github': 'https://github.com',
      'reddit': 'https://www.reddit.com',
      'instagram': 'https://www.instagram.com',
      'tiktok': 'https://www.tiktok.com',
      'amazon': 'https://www.amazon.es'
    };

    function esAppleMovil() {
      return /iPad|iPhone|iPod/.test(navigator.userAgent) ||
             (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    }

    function abrirEnEsteDispositivo(clave, urlWeb) {
      if ((clave === 'fotos' || clave === 'galeria' || clave === 'galería') && esAppleMovil()) {
        window.location.href = 'photos-redirect://';
        setTimeout(() => {
          window.open(urlWeb, '_blank');
        }, 700);
        return;
      }
      window.open(urlWeb, '_blank');
    }

    function calcularExpresionSegura(expr) {
      const limpia = expr.replace(/,/g, '.').replace(/x/gi, '*').replace(/÷/g, '/');
      if (!/^[0-9+\-*/().%\s]+$/.test(limpia)) return null;
      try {
        const res = Function('"use strict"; return (' + limpia + ')')();
        return (typeof res === 'number' && Number.isFinite(res)) ? res : null;
      } catch {
        return null;
      }
    }

    function ejecutarAccionLocal(texto) {
      const t = texto.toLowerCase().trim();

      if (t === 'qué hora es' || t === 'que hora es' || t === 'dime la hora') {
        return 'Son las ' + new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) + ', Señor.';
      }
      if (t === 'qué día es' || t === 'que dia es' || t === 'qué fecha es' || t === 'que fecha es') {
        return 'Hoy es ' + new Date().toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) + ', Señor.';
      }

      const matchCalc = t.match(/^(?:calcula|cuanto es|cuánto es)\s+(.+)$/);
      if (matchCalc) {
        const val = calcularExpresionSegura(matchCalc[1]);
        if (val !== null) {
          return `El resultado es ${val}, Señor.`;
        }
      }

      const matchMin = t.match(/temporizador(?:\s+de)?\s+(\d+)\s*min/);
      const matchSeg = t.match(/temporizador(?:\s+de)?\s+(\d+)\s*seg/);
      if (matchMin) {
        const mins = parseInt(matchMin[1], 10);
        iniciarTemporizador(mins * 60);
        return `Temporizador configurado a ${mins} ${mins === 1 ? 'minuto' : 'minutos'}, Señor.`;
      }
      if (matchSeg) {
        const segs = parseInt(matchSeg[1], 10);
        iniciarTemporizador(segs);
        return `Temporizador configurado a ${segs} segundos, Señor.`;
      }

      const matchYT = t.match(/(?:busca|pon|reproduce)\s+(.+?)\s+en\s+youtube$/);
      if (matchYT) {
        const q = encodeURIComponent(matchYT[1].trim());
        window.open(`https://www.youtube.com/results?search_query=${q}`, '_blank');
        return `Abriendo YouTube con "${matchYT[1].trim()}", Señor.`;
      }

      const matchBuscar = t.match(/^busca\s+(.+)$/);
      if (matchBuscar) {
        const q = encodeURIComponent(matchBuscar[1].trim());
        window.open(`https://www.google.com/search?q=${q}`, '_blank');
        return `Buscando "${matchBuscar[1].trim()}" en Google, Señor.`;
      }

      if (t.includes('abre ') || t.includes('abrir ') || t.startsWith('pon ') || t.startsWith('lanza ') || t.startsWith('ver ')) {
        const claves = Object.keys(APPS_WEB).sort((a, b) => b.length - a.length);
        for (const nombre of claves) {
          if (t.includes(nombre)) {
            abrirEnEsteDispositivo(nombre, APPS_WEB[nombre]);
            const titulo = nombre.charAt(0).toUpperCase() + nombre.slice(1);
            return `Abriendo ${titulo} en este dispositivo, Señor.`;
          }
        }
      }

      return null;
    }

    async function intentarEnvioRealCorreo(texto) {
      const matchCorreo = texto.match(/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/);
      const quiereEnviar = /\b(env[ií]a|enviale|envíale|manda|mándale|escribe|escr[ií]bele|redacta)\b/i.test(texto) ||
                           /\b(correo|email|mail)\b/i.test(texto);
      if (!matchCorreo || !quiereEnviar) return null;

      const destinatario = matchCorreo[1];
      const promptRedaccion =
        `Redacta un correo breve y claro en español a partir de esta orden: "${texto}". ` +
        `Responde ÚNICAMENTE con este formato exacto:\n` +
        `ASUNTO: <asunto corto>\n` +
        `CUERPO:\n<cuerpo del correo>`;

      const resCmd = await fetch('/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: promptRedaccion, history: [] })
      });
      const dataCmd = await resCmd.json();
      const raw = dataCmd.reply || '';

      const matchAsunto = raw.match(/ASUNTO:\s*(.+)/i);
      const matchCuerpo = raw.match(/CUERPO:\s*([\s\S]+)/i);
      const asunto = (matchAsunto ? matchAsunto[1] : 'Mensaje de J.A.R.V.I.S.').trim();
      const cuerpo = (matchCuerpo ? matchCuerpo[1] : texto).trim();

      const resMail = await fetch('/send-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ to: destinatario, subject: asunto, body: cuerpo })
      });
      const dataMail = await resMail.json();

      if (resMail.ok && dataMail.ok) {
        return `SMTP aceptó el envío para ${destinatario} (Asunto: "${asunto}"), Señor. Revise Recibidos y Spam.`;
      }
      return `Fallo real en SMTP para ${destinatario}: ${dataMail.error || 'respuesta no válida del servidor'}.`;
    }

    const chatBox = document.getElementById('chatBox');
    const cmdInput = document.getElementById('cmdInput');
    const reactor = document.getElementById('reactor');
    const coreState = document.getElementById('coreState');
    const micBtn = document.getElementById('micBtn');

    let ultimaRespuestaJarvis = '';
    let historial = JSON.parse(localStorage.getItem('jarvis_history') || '[]');

    function pintarMensajeDOM(autor, texto, tipo) {
      const div = document.createElement('div');
      div.className = 'msg ' + tipo;
      div.innerHTML = `<div class="msg-sender">${autor}</div>${texto}`;
      chatBox.appendChild(div);
      chatBox.scrollTop = chatBox.scrollHeight;
    }

    function registrarMensaje(autor, texto, tipo, guardarHist = true) {
      pintarMensajeDOM(autor, texto, tipo);
      if (tipo === 'jarvis') {
        ultimaRespuestaJarvis = texto;
      }
      if (guardarHist && (tipo === 'user' || tipo === 'jarvis')) {
        historial.push({ role: tipo === 'user' ? 'user' : 'model', text: texto, author: autor });
        historial = historial.slice(-24);
        localStorage.setItem('jarvis_history', JSON.stringify(historial));
      }
    }

    function cargarHistorialGuardado() {
      if (!historial.length) {
        pintarMensajeDOM(
          'J.A.R.V.I.S.',
          'Protocolo GOAT SUITE activo, Señor. Pídame abrir Fotos, Spotify, enviar correos reales por SMTP, poner un temporizador o consultar cualquier cosa.',
          'jarvis'
        );
        return;
      }
      for (const item of historial) {
        const tipo = item.role === 'user' ? 'user' : 'jarvis';
        const autor = item.author || (tipo === 'user' ? 'Señor' : 'J.A.R.V.I.S.');
        pintarMensajeDOM(autor, item.text, tipo);
        if (tipo === 'jarvis') ultimaRespuestaJarvis = item.text;
      }
    }
    cargarHistorialGuardado();

    function limpiarChat() {
      historial = [];
      localStorage.removeItem('jarvis_history');
      chatBox.innerHTML = '';
      pintarMensajeDOM('J.A.R.V.I.S.', 'Historial limpiado, Señor. Listo para nuevas órdenes.', 'jarvis');
    }

    async function copiarUltimaRespuesta() {
      if (!ultimaRespuestaJarvis || !navigator.clipboard) return;
      try {
        await navigator.clipboard.writeText(ultimaRespuestaJarvis);
        coreState.textContent = 'Respuesta copiada ✓';
        setTimeout(() => { coreState.textContent = 'Núcleo GOAT operativo, Señor'; }, 1800);
      } catch {}
    }

    async function enviarOrden(texto) {
      const limpio = texto.trim();
      if (!limpio) return;
      cambiarTab('chat');

      registrarMensaje('Señor', limpio, 'user');
      reactor.classList.add('busy');
      coreState.textContent = 'Ejecutando...';

      const accion = ejecutarAccionLocal(limpio);
      if (accion) {
        registrarMensaje('J.A.R.V.I.S.', accion, 'jarvis');
        hablarEnDispositivo(accion);
        reactor.classList.remove('busy');
        coreState.textContent = 'Núcleo GOAT operativo, Señor';
        return;
      }

      try {
        const resultadoCorreo = await intentarEnvioRealCorreo(limpio);
        if (resultadoCorreo) {
          registrarMensaje('J.A.R.V.I.S.', resultadoCorreo, 'jarvis');
          hablarEnDispositivo(resultadoCorreo);
          reactor.classList.remove('busy');
          coreState.textContent = 'Núcleo GOAT operativo, Señor';
          return;
        }
      } catch (err) {
        registrarMensaje('Sistema', `Fallo de red o código al enviar correo: ${err.message || err}`, 'jarvis', false);
        reactor.classList.remove('busy');
        coreState.textContent = 'Núcleo GOAT operativo, Señor';
        return;
      }

      try {
        const res = await fetch('/command', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: limpio, history: historial.slice(-8) })
        });
        const data = await res.json();
        const reply = data.reply || data.error || 'Sin respuesta.';
        registrarMensaje('J.A.R.V.I.S.', reply, 'jarvis');
        hablarEnDispositivo(reply);
      } catch (err) {
        registrarMensaje('Sistema', 'No se pudo conectar con la nube.', 'jarvis', false);
      } finally {
        reactor.classList.remove('busy');
        coreState.textContent = 'Núcleo GOAT operativo, Señor';
      }
    }

    function manejarEnvio(e) {
      e.preventDefault();
      const texto = cmdInput.value;
      cmdInput.value = '';
      enviarOrden(texto);
    }

    function activarVoz() {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        alert('Usa el micrófono de tu teclado o un navegador compatible con dictado.');
        return;
      }
      const recognition = new SpeechRecognition();
      recognition.lang = 'es-ES';
      recognition.interimResults = false;

      micBtn.classList.add('listening');
      coreState.textContent = 'Escuchando...';

      recognition.onresult = (event) => { enviarOrden(event.results[0][0].transcript); };
      recognition.onerror = () => { coreState.textContent = 'No se pudo captar voz'; };
      recognition.onend = () => {
        micBtn.classList.remove('listening');
        if (!reactor.classList.contains('busy')) {
          coreState.textContent = 'Núcleo GOAT operativo, Señor';
        }
      };
      recognition.start();
    }
  </script>
</body>
</html>
"""


def enviar_correo_smtp(destinatario: str, asunto: str, cuerpo: str):
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_password = os.environ.get("SMTP_PASSWORD", "").strip()
    smtp_from = (os.environ.get("SMTP_FROM") or smtp_user).strip()

    if not smtp_user or not smtp_password:
        raise RuntimeError("Faltan configurar SMTP_USER o SMTP_PASSWORD en el servidor.")

    msg = MIMEMultipart()
    msg["From"] = smtp_from
    msg["To"] = destinatario
    msg["Subject"] = asunto
    msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

    with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(smtp_from, [destinatario], msg.as_string())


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
    return jsonify({"status": "ok", "mode": "cloud-goat-suite-smtp"})


@app.route("/send-email", methods=["POST"])
def send_email():
    data = request.get_json(silent=True) or {}
    destinatario = (data.get("to") or "").strip()
    asunto = (data.get("subject") or "Mensaje de J.A.R.V.I.S.").strip()
    cuerpo = (data.get("body") or "").strip()

    if not destinatario or not cuerpo:
        return jsonify({"error": "Faltan 'to' o 'body' para enviar el correo."}), 400

    try:
        enviar_correo_smtp(destinatario, asunto, cuerpo)
        return jsonify({"ok": True, "message": f"Correo enviado a {destinatario}, Señor."})
    except Exception as e:
        return jsonify({"error": f"No se pudo enviar el correo: {e}"}), 500


@app.route("/command", methods=["POST"])
def command():
    if not client:
        return jsonify({"error": "Falta configurar GEMINI_API_KEY en el servidor."}), 500

    data = request.get_json(silent=True) or {}
    texto = (data.get("text") or "").strip()
    if not texto:
        return jsonify({"error": "Falta el campo 'text'."}), 400

    history_in = data.get("history") or []
    contents = []
    for item in history_in[-8:]:
        role = "model" if item.get("role") == "model" else "user"
        txt = (item.get("text") or "").strip()
        if txt:
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=txt)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=texto)]))

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Eres J.A.R.V.I.S. en modo GOAT: rápido, resolutivo, elegante y directo en español. "
                    "Dirígete al usuario como 'Señor'. Nunca des tutoriales largos ni expliques cómo "
                    "abrir apps manualmente. Si te piden enviar un correo sin indicar una dirección "
                    "de email válida, pide únicamente la dirección de correo del destinatario sin inventar "
                    "que ya lo enviaste. Responde en 1 o 2 frases cortas, claras y listas para oírse."
                ),
                temperature=0.55,
            ),
        )
        reply = (response.text or "").strip() or "A sus órdenes, Señor."
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": f"Error en el núcleo: {e}"}), 500