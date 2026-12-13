import os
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
  <title>J.A.R.V.I.S. // GOAT</title>
  <style>
    :root {
      --bg: #040911;
      --panel: rgba(9, 24, 44, 0.9);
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
      background: radial-gradient(circle at 50% 10%, #0d2647 0%, var(--bg) 70%);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 14px 12px 24px;
    }
    .container { width: 100%; max-width: 720px; display: flex; flex-direction: column; gap: 12px; }
    header {
      display: flex; justify-content: space-between; align-items: center;
      background: var(--panel); border: 1px solid var(--cyan-dim);
      border-radius: 14px; padding: 12px 16px;
    }
    .title { font-size: 1.15rem; font-weight: 800; letter-spacing: 3px; color: var(--cyan); }
    .goat-tag {
      font-size: 0.65rem; background: rgba(255, 183, 3, 0.18); color: var(--gold);
      border: 1px solid rgba(255, 183, 3, 0.5); padding: 2px 7px; border-radius: 6px; margin-left: 7px;
    }
    .right-head { display: flex; align-items: center; gap: 8px; }
    .install-btn {
      display: none; background: rgba(0, 240, 255, 0.18);
      border: 1px solid var(--cyan); color: var(--cyan);
      border-radius: 8px; padding: 5px 10px; font-size: 0.76rem; font-weight: 600; cursor: pointer;
    }
    .voice-toggle {
      background: transparent; border: 1px solid var(--cyan-dim); color: var(--text);
      border-radius: 8px; padding: 5px 9px; font-size: 0.76rem; cursor: pointer;
    }
    .status { display: flex; align-items: center; gap: 6px; font-size: 0.8rem; color: var(--muted); }
    .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 10px var(--ok); }

    .core-wrapper { display: flex; flex-direction: column; align-items: center; padding: 4px 0; }
    .reactor {
      width: 92px; height: 92px; border-radius: 50%; border: 3px solid var(--cyan);
      box-shadow: 0 0 24px rgba(0, 240, 255, 0.35), inset 0 0 20px rgba(0, 240, 255, 0.35);
      display: flex; align-items: center; justify-content: center; position: relative;
    }
    .reactor::before {
      content: ""; width: 60px; height: 60px; border-radius: 50%;
      border: 2px dashed var(--cyan); animation: spin 10s linear infinite;
    }
    .reactor::after {
      content: ""; position: absolute; width: 24px; height: 24px; border-radius: 50%;
      background: radial-gradient(circle, #ffffff 0%, var(--cyan) 70%, transparent 100%);
    }
    .reactor.busy { animation: pulse 0.85s ease-in-out infinite alternate; }
    @keyframes spin { to { transform: rotate(360deg); } }
    @keyframes pulse { from { transform: scale(0.95); } to { transform: scale(1.07); } }
    .core-label { margin-top: 7px; font-size: 0.74rem; letter-spacing: 2px; color: var(--muted); text-transform: uppercase; }

    .timer-banner {
      display: none; justify-content: space-between; align-items: center;
      background: rgba(255, 183, 3, 0.14); border: 1px solid var(--gold);
      color: var(--gold); padding: 9px 14px; border-radius: 12px; font-size: 0.88rem; font-weight: 600;
    }

    .quick-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    @media (max-width: 520px) { .quick-grid { grid-template-columns: repeat(2, 1fr); } }
    .quick-btn {
      background: var(--panel); border: 1px solid var(--cyan-dim); color: var(--text);
      padding: 9px 11px; border-radius: 11px; font-size: 0.83rem; cursor: pointer; text-align: left;
    }
    .quick-btn:hover, .quick-btn:active { border-color: var(--cyan); background: rgba(0, 240, 255, 0.14); }

    .chat-box {
      background: var(--panel); border: 1px solid var(--cyan-dim); border-radius: 14px;
      padding: 13px; height: 290px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
    }
    .msg { max-width: 86%; padding: 10px 13px; border-radius: 12px; font-size: 0.92rem; line-height: 1.4; white-space: pre-wrap; }
    .msg.user { align-self: flex-end; background: rgba(0, 240, 255, 0.16); border: 1px solid rgba(0, 240, 255, 0.35); }
    .msg.jarvis { align-self: flex-start; background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.12); }
    .msg-sender { font-size: 0.68rem; letter-spacing: 1px; color: var(--cyan); margin-bottom: 3px; text-transform: uppercase; }

    .input-bar { display: flex; gap: 8px; }
    input[type="text"] {
      flex: 1; background: var(--panel); border: 1px solid var(--cyan-dim);
      border-radius: 12px; padding: 12px 14px; color: var(--text); font-size: 0.95rem; outline: none;
    }
    input[type="text"]:focus { border-color: var(--cyan); }
    .action-btn {
      background: var(--cyan); color: #03101c; border: none; border-radius: 12px;
      padding: 0 16px; font-weight: 700; cursor: pointer; font-size: 0.92rem;
    }
    .mic-btn {
      background: var(--panel); color: var(--cyan); border: 1px solid var(--cyan);
      border-radius: 12px; padding: 0 14px; font-size: 1.05rem; cursor: pointer;
    }
    .mic-btn.listening { background: var(--err); border-color: var(--err); color: #fff; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div><span class="title">J.A.R.V.I.S.</span><span class="goat-tag">GOAT</span></div>
      <div class="right-head">
        <button id="voiceToggle" class="voice-toggle" onclick="alternarVozSalida()">🔊 Voz: ON</button>
        <button id="installBtn" class="install-btn" onclick="instalarApp()">Instalar</button>
        <div class="status">
          <span class="dot"></span>
          <span>Online</span>
        </div>
      </div>
    </header>

    <div id="timerBanner" class="timer-banner">
      <span id="timerText">⏱️ Temporizador: 00:00</span>
      <button onclick="cancelarTemporizador()" style="background:none;border:1px solid var(--gold);color:var(--gold);padding:3px 8px;border-radius:6px;cursor:pointer;">Cancelar</button>
    </div>

    <div class="core-wrapper">
      <div id="reactor" class="reactor"></div>
      <div id="coreState" class="core-label">Modo GOAT listo, Señor</div>
    </div>

    <div class="quick-grid">
      <button class="quick-btn" onclick="enviarOrden('Abre Spotify')">🎵 Abrir Spotify</button>
      <button class="quick-btn" onclick="enviarOrden('Abre YouTube')">▶️ Abrir YouTube</button>
      <button class="quick-btn" onclick="enviarOrden('Abre WhatsApp')">💬 Abrir WhatsApp</button>
      <button class="quick-btn" onclick="enviarOrden('Pon un temporizador de 5 minutos')">⏱️ Timer 5 min</button>
      <button class="quick-btn" onclick="enviarOrden('Abre Google')">🌐 Abrir Google</button>
      <button class="quick-btn" onclick="enviarOrden('Dame un plan rápido y directo para hoy')">⚡ Plan del día</button>
    </div>

    <div id="chatBox" class="chat-box">
      <div class="msg jarvis">
        <div class="msg-sender">J.A.R.V.I.S.</div>
        Protocolo GOAT activo en la nube, Señor. Pídame que abra Spotify, YouTube, busque algo o ponga un temporizador y lo ejecuto al momento.
      </div>
    </div>

    <form class="input-bar" onsubmit="manejarEnvio(event)">
      <button type="button" id="micBtn" class="mic-btn" title="Hablar" onclick="activarVoz()">🎙️</button>
      <input type="text" id="cmdInput" placeholder="Ej: Abre Spotify, busca música en YouTube, temporizador de 3 min..." autocomplete="off" />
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

    // Temporizador visual en el dispositivo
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
          agregarMensaje('J.A.R.V.I.S.', aviso, 'jarvis');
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

    const APPS_WEB = {
      'spotify': 'https://open.spotify.com',
      'youtube': 'https://www.youtube.com',
      'google': 'https://www.google.com',
      'whatsapp': 'https://web.whatsapp.com',
      'netflix': 'https://www.netflix.com',
      'twitch': 'https://www.twitch.tv',
      'gmail': 'https://mail.google.com',
      'instagram': 'https://www.instagram.com',
      'tiktok': 'https://www.tiktok.com',
      'amazon': 'https://www.amazon.es'
    };

    function ejecutarAccionLocal(texto) {
      const t = texto.toLowerCase().trim();

      // 1. Temporizador ("pon un temporizador de 5 minutos" / "temporizador de 30 segundos")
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

      // 2. Búsquedas directas ("busca X en youtube" / "pon X en youtube" / "busca X")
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

      // 3. Abrir apps / webs ("abre spotify", "abrir youtube", "pon spotify", etc.)
      if (t.includes('abre ') || t.includes('abrir ') || t.startsWith('pon ') || t.startsWith('lanza ')) {
        for (const [nombre, url] of Object.entries(APPS_WEB)) {
          if (t.includes(nombre)) {
            window.open(url, '_blank');
            return `Abriendo ${nombre.charAt(0).toUpperCase() + nombre.slice(1)} en este dispositivo, Señor.`;
          }
        }
      }

      return null;
    }

    const chatBox = document.getElementById('chatBox');
    const cmdInput = document.getElementById('cmdInput');
    const reactor = document.getElementById('reactor');
    const coreState = document.getElementById('coreState');
    const micBtn = document.getElementById('micBtn');
    const historial = [];

    function agregarMensaje(autor, texto, tipo) {
      const div = document.createElement('div');
      div.className = 'msg ' + tipo;
      div.innerHTML = `<div class="msg-sender">${autor}</div>${texto}`;
      chatBox.appendChild(div);
      chatBox.scrollTop = chatBox.scrollHeight;
    }

    async function enviarOrden(texto) {
      const limpio = texto.trim();
      if (!limpio) return;

      agregarMensaje('Señor', limpio, 'user');
      reactor.classList.add('busy');
      coreState.textContent = 'Ejecutando...';

      const accion = ejecutarAccionLocal(limpio);
      if (accion) {
        agregarMensaje('J.A.R.V.I.S.', accion, 'jarvis');
        hablarEnDispositivo(accion);
        reactor.classList.remove('busy');
        coreState.textContent = 'Modo GOAT listo, Señor';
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
        historial.push({ role: 'user', text: limpio }, { role: 'model', text: reply });
        agregarMensaje('J.A.R.V.I.S.', reply, 'jarvis');
        hablarEnDispositivo(reply);
      } catch (err) {
        agregarMensaje('Sistema', 'No se pudo conectar con la nube.', 'jarvis');
      } finally {
        reactor.classList.remove('busy');
        coreState.textContent = 'Modo GOAT listo, Señor';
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
          coreState.textContent = 'Modo GOAT listo, Señor';
        }
      };
      recognition.start();
    }
  </script>
</body>
</html>
"""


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
    return jsonify({"status": "ok", "mode": "cloud-goat"})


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
                    "Dirígete al usuario como 'Señor'. Responde de forma concisa y útil, sin rodeos ni "
                    "excusas de que no puedes abrir webs o apps básicas en su dispositivo."
                ),
                temperature=0.55,
            ),
        )
        reply = (response.text or "").strip() or "A sus órdenes, Señor."
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": f"Error en el núcleo: {e}"}), 500