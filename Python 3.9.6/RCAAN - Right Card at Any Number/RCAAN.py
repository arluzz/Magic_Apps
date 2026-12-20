from flask import Flask, request, jsonify, session, redirect, url_for, render_template_string, make_response
import random
import json
import secrets
import logging
import os
import re
import urllib.request
import urllib.parse
from functools import wraps

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
CARD_ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards")

PASSWORD = "1234"

MNEMONICA = {
    1: "4C", 2: "2H", 3: "7D", 4: "3C", 5: "4H", 6: "6D", 7: "AS", 8: "5H",
    9: "9S", 10: "2S", 11: "QH", 12: "3D", 13: "QC", 14: "8H", 15: "6S", 16: "5S",
    17: "9H", 18: "KC", 19: "2D", 20: "JH", 21: "3S", 22: "8S", 23: "6H", 24: "10C",
    25: "5D", 26: "KD", 27: "2C", 28: "3H", 29: "8D", 30: "5C", 31: "KS", 32: "JD",
    33: "8C", 34: "10S", 35: "KH", 36: "JC", 37: "7S", 38: "10H", 39: "AD", 40: "4S",
    41: "7H", 42: "4D", 43: "AC", 44: "9C", 45: "JS", 46: "QD", 47: "7C", 48: "QS",
    49: "10D", 50: "6C", 51: "AH", 52: "9D"
}

ARONSON = {
    1: "JS", 2: "KC", 3: "5C", 4: "2H", 5: "9S", 6: "AS", 7: "3H", 8: "6C",
    9: "8D", 10: "AC", 11: "10S", 12: "5H", 13: "2D", 14: "KD", 15: "7D", 16: "8C",
    17: "3S", 18: "AD", 19: "7S", 20: "5S", 21: "QD", 22: "AH", 23: "8S", 24: "3D",
    25: "7H", 26: "QH", 27: "5D", 28: "7C", 29: "4H", 30: "KH", 31: "4D", 32: "10D",
    33: "JC", 34: "JH", 35: "10C", 36: "JD", 37: "4S", 38: "10H", 39: "6H", 40: "3C",
    41: "2S", 42: "9H", 43: "KS", 44: "6S", 45: "4C", 46: "8H", 47: "9C", 48: "QS",
    49: "6D", 50: "QC", 51: "2C", 52: "9D"
}

STEBBINS = {
    1: "AC", 2: "4H", 3: "7S", 4: "10D", 5: "KC", 6: "3H", 7: "6S", 8: "9D",
    9: "QC", 10: "2H", 11: "5S", 12: "8D", 13: "JC", 14: "AH", 15: "4S", 16: "7D",
    17: "10C", 18: "KH", 19: "3S", 20: "6D", 21: "9C", 22: "QH", 23: "2S", 24: "5D",
    25: "8C", 26: "JH", 27: "AS", 28: "4D", 29: "7C", 30: "10H", 31: "KS", 32: "3D",
    33: "6C", 34: "9H", 35: "QS", 36: "2D", 37: "5C", 38: "8H", 39: "JS", 40: "AD",
    41: "4C", 42: "7H", 43: "10S", 44: "KD", 45: "3C", 46: "6H", 47: "9S", 48: "QD",
    49: "2C", 50: "5H", 51: "8S", 52: "JD"
}

EMPTY = {i: "" for i in range(1, 53)}

def get_stack(sid, custom=None):
    if sid == 0: return MNEMONICA.copy()
    if sid == 1: return ARONSON.copy()
    if sid == 2: return STEBBINS.copy()
    if sid == 3: return custom if custom else EMPTY.copy()
    return MNEMONICA.copy()

def calc_offset(face_pos, target):
    if target <= face_pos:
        return target + (52 - face_pos)
    return target - face_pos

def calc_force_pos(face_pos, clicks):
    if clicks > 52 - face_pos:
        return clicks - (52 - face_pos)
    return clicks + face_pos

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("auth"):
            return redirect(url_for("activate"))
        return f(*args, **kwargs)
    return decorated

@app.route("/activate", methods=["GET", "POST"])
def activate():
    if request.method == "POST":
        password = request.form.get("password", "").strip()
        if password == PASSWORD:
            session["auth"] = True
            session["stack_id"] = 0
            session["clicks_before"] = 0
            session["face_card"] = "9D"
            session["save_face"] = False
            session["custom"] = EMPTY.copy()
            session["custom_name"] = ""
            session["used"] = []
            session["card_clicks"] = 0
            session["pos_clicks"] = 0
            session["current_card"] = "9D"
            session["current_pos"] = 1
            return redirect(url_for("index"))
        return render_template_string(ACTIVATE_HTML, error="Wrong password")
    return render_template_string(ACTIVATE_HTML, error=None)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("activate"))

@app.route("/")
@login_required
def index():
    return MAIN_HTML

@app.route("/support")
@login_required
def support():
    return render_template_string(SUPPORT_HTML)

@app.route("/cards/<card_code>.svg")
def card_image(card_code):
    code = str(card_code).upper()
    match = re.fullmatch(r"(A|[2-9]|10|J|Q|K)([SHDC])", code)
    if not match:
        return ("Not found", 404)

    rank, suit_code = match.groups()
    suit_names = {"S": "spades", "H": "hearts", "D": "diamonds", "C": "clubs"}
    rank_names = {"A": "ace", "J": "jack", "Q": "queen", "K": "king"}
    suit = suit_names[suit_code]
    rank_name = rank_names.get(rank, rank)

    filename = code + ".svg"
    local_path = os.path.join(CARD_ASSETS_DIR, filename)
    content = None

    # 1. Read the bundled file without Flask/Werkzeug send_file version differences.
    if os.path.isfile(local_path):
        try:
            with open(local_path, "rb") as card_file:
                content = card_file.read()
            app.logger.debug("Carta %s carregada do arquivo local", code)
        except OSError:
            app.logger.exception("Não foi possível ler a carta local %s", code)

    # 2. If only RCAAN.py was copied, obtain the asset from GitHub.
    if content is None:
        source_urls = [
            "https://raw.githubusercontent.com/arluzz/Magic_Apps/main/"
            "Python%203.9.6/RCAAN%20-%20Right%20Card%20at%20Any%20Number/"
            "cards/" + code + ".svg",
            "https://raw.githubusercontent.com/"
            "AustinGabriel/Public-Domain-and-CC0-Playing-Cards/main/"
            + urllib.parse.quote(
                "svg cards/card fronts/{}/{} of {}.svg".format(
                    suit, rank_name, suit
                ),
                safe="/"
            )
        ]

        last_error = None
        for source_url in source_urls:
            try:
                request = urllib.request.Request(
                    source_url,
                    headers={"User-Agent": "RCAAN/1.0", "Accept": "image/svg+xml"}
                )
                with urllib.request.urlopen(request, timeout=15) as response:
                    content = response.read()

                if b"<svg" not in content[:4096]:
                    raise ValueError("O arquivo recebido não contém SVG válido")

                try:
                    os.makedirs(CARD_ASSETS_DIR, exist_ok=True)
                    temporary_path = local_path + ".download"
                    with open(temporary_path, "wb") as card_file:
                        card_file.write(content)
                    os.replace(temporary_path, local_path)
                    app.logger.info("Carta %s baixada e armazenada localmente", code)
                except OSError:
                    app.logger.warning(
                        "Carta %s servida diretamente; pasta local indisponível",
                        code
                    )
                break
            except Exception as error:
                last_error = error
                content = None

        if content is None:
            app.logger.error(
                "Falha ao carregar carta %s: %s",
                code,
                last_error
            )
            return ("Card image unavailable: {}".format(last_error), 503)

    # Remove XML declaration / external DTD; the browser only needs the SVG root.
    content = re.sub(br"^\s*<\?xml[^>]*\?>\s*", b"", content, count=1)
    content = re.sub(br"<!DOCTYPE[^>]*>\s*", b"", content, count=1)

    if b"<svg" not in content[:4096]:
        app.logger.error("A carta %s não contém um documento SVG válido", code)
        return ("Invalid SVG card asset", 500)

    image_response = make_response(content)
    image_response.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
    image_response.headers["Content-Disposition"] = 'inline; filename="{}.svg"'.format(code)
    image_response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    image_response.headers["X-Content-Type-Options"] = "nosniff"
    return image_response


@app.route("/manifest.json")
def manifest():
    data = {
        "name": "RCAAN",
        "short_name": "RCAAN",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#111111",
        "theme_color": "#111111",
        "orientation": "portrait",
        "icons": [
            {
                "src": "/icon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
                "purpose": "any maskable"
            }
        ]
    }
    resp = make_response(json.dumps(data))
    resp.headers["Content-Type"] = "application/manifest+json"
    return resp


@app.route("/icon.svg")
def app_icon():
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
      <rect x="12" y="6" width="104" height="116" rx="13" fill="#f4f4f5"/>
      <text x="28" y="48" font-family="Arial,sans-serif" font-size="28" font-weight="700" fill="#111">A</text>
      <text x="27" y="78" font-family="Arial,sans-serif" font-size="30" fill="#111">♠</text>
      <text x="64" y="91" text-anchor="middle" font-family="Arial,sans-serif" font-size="55" fill="#111">♠</text>
    </svg>"""
    resp = make_response(svg)
    resp.headers["Content-Type"] = "image/svg+xml"
    return resp


@app.route("/sw.js")
def service_worker():
    sw = """
const CACHE_NAME = 'rcaan-v13';
const PRECACHE = ['/manifest.json', '/icon.svg'];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(PRECACHE))
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(
      keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))
    );
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== 'GET' || url.origin !== self.location.origin) return;

  if (url.pathname.startsWith('/api/')) {
    event.respondWith(fetch(request));
    return;
  }

  if (url.pathname.startsWith('/cards/')) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const cached = await cache.match(request);
      if (cached) return cached;

      const response = await fetch(request);
      if (response.ok) await cache.put(request, response.clone());
      return response;
    })());
    return;
  }

  event.respondWith(
    fetch(request).then(response => {
      if (response.ok && (
          url.pathname === '/' ||
          url.pathname === '/manifest.json' ||
          url.pathname === '/icon.svg')) {
        const copy = response.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
      }
      return response;
    }).catch(() => caches.match(request))
  );
});
"""
    resp = make_response(sw)
    resp.headers["Content-Type"] = "application/javascript"
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


@app.route("/api/state")
@login_required
def api_state():
    sid = session.get("stack_id", 0)
    custom = session.get("custom", EMPTY)
    stack = get_stack(sid, custom)
    face = session.get("face_card", "9D")
    face_pos = 52
    for k, v in stack.items():
        if v == face:
            face_pos = k
            break
    return jsonify({
        "stack_id": sid,
        "stack": stack,
        "face_card": face,
        "face_pos": face_pos,
        "save_face": session.get("save_face", False),
        "clicks_before": session.get("clicks_before", 0),
        "custom_name": session.get("custom_name", ""),
        "current_card": session.get("current_card", stack.get(1, "AS")),
        "current_pos": session.get("current_pos", 1),
        "used": session.get("used", []),
        "card_clicks": session.get("card_clicks", 0),
        "pos_clicks": session.get("pos_clicks", 0)
    })

@app.route("/api/randomise_card", methods=["POST"])
@login_required
def randomise_card():
    sid = session.get("stack_id", 0)
    custom = session.get("custom", EMPTY)
    stack = get_stack(sid, custom)
    face = session.get("face_card", "9D")
    face_pos = 52
    for k, v in stack.items():
        if v == face:
            face_pos = int(k)
            break
    used = session.get("used", [])
    clicks_before = int(session.get("clicks_before", 0))
    card_clicks = session.get("card_clicks", 0) + 1
    pos_clicks = session.get("pos_clicks", 0)

    if pos_clicks > 0 and card_clicks > clicks_before:
        target_pos = calc_force_pos(face_pos, session.get("current_pos", 1))
        new_card = stack.get(target_pos, "AS")
        session["current_card"] = new_card
        session["card_clicks"] = 0
        session["pos_clicks"] = 0
        if target_pos not in used:
            used.append(target_pos)
            session["used"] = used
    else:
        available = [i for i in range(1, 53) if i not in used]
        if not available:
            available = list(range(1, 53))
            used = []
        choice = random.choice(available)
        session["current_card"] = stack[choice]
        session["card_clicks"] = card_clicks
        if choice not in used:
            used.append(choice)
            session["used"] = used

    return jsonify({
        "card": session["current_card"],
        "pos": session.get("current_pos", 1),
        "card_clicks": session["card_clicks"],
        "pos_clicks": session["pos_clicks"],
        "used": session["used"]
    })

@app.route("/api/randomise_pos", methods=["POST"])
@login_required
def randomise_pos():
    sid = session.get("stack_id", 0)
    custom = session.get("custom", EMPTY)
    stack = get_stack(sid, custom)
    face = session.get("face_card", "9D")
    face_pos = 52
    for k, v in stack.items():
        if v == face:
            face_pos = int(k)
            break
    used = session.get("used", [])
    clicks_before = int(session.get("clicks_before", 0))
    pos_clicks = session.get("pos_clicks", 0) + 1
    card_clicks = session.get("card_clicks", 0)

    if card_clicks > 0 and pos_clicks > clicks_before:
        card = session.get("current_card", "AS")
        card_pos = 1
        for k, v in stack.items():
            if v == card:
                card_pos = int(k)
                break
        forced = calc_offset(face_pos, card_pos)
        session["current_pos"] = forced
        session["pos_clicks"] = 0
        session["card_clicks"] = 0
        if forced not in used:
            used.append(forced)
            session["used"] = used
    else:
        available = [i for i in range(1, 53) if i not in used]
        if not available:
            available = list(range(1, 53))
            used = []
        choice = random.choice(available)
        session["current_pos"] = choice
        session["pos_clicks"] = pos_clicks
        if choice not in used:
            used.append(choice)
            session["used"] = used

    return jsonify({
        "card": session.get("current_card"),
        "pos": session["current_pos"],
        "card_clicks": session["card_clicks"],
        "pos_clicks": session["pos_clicks"],
        "used": session["used"]
    })

@app.route("/api/reset", methods=["POST"])
@login_required
def reset_used():
    session["used"] = []
    session["card_clicks"] = 0
    session["pos_clicks"] = 0
    sid = session.get("stack_id", 0)
    custom = session.get("custom", EMPTY)
    stack = get_stack(sid, custom)
    available = list(range(1, 53))
    choice = random.choice(available)
    session["current_card"] = stack[choice]
    session["current_pos"] = random.choice(available)
    return jsonify({"ok": True, "card": session["current_card"], "pos": session["current_pos"]})

@app.route("/api/settings", methods=["POST"])
@login_required
def save_settings():
    data = request.get_json(force=True) or {}
    sid = int(data.get("stack_id", 0))
    session["stack_id"] = sid
    session["clicks_before"] = int(data.get("clicks_before", 0))
    face = str(data.get("face_card", "9D")).upper().strip()
    session["face_card"] = face
    session["save_face"] = bool(data.get("save_face", False))
    if sid == 3:
        custom = data.get("custom", {})
        clean = {}
        for k, v in custom.items():
            try:
                clean[int(k)] = str(v).upper().strip()
            except:
                pass
        session["custom"] = clean
        session["custom_name"] = str(data.get("custom_name", "")).strip()
    session["used"] = []
    session["card_clicks"] = 0
    session["pos_clicks"] = 0
    stack = get_stack(sid, session.get("custom"))
    session["current_card"] = stack.get(52, "9D") if sid != 2 else stack.get(52, "JD")
    session["current_pos"] = 1
    return jsonify({"ok": True})

ACTIVATE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RCARN Login</title>
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#166534">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,sans-serif;background:#27272a;color:#fff;min-height:100vh;display:flex;align-items:center;justify-content:center}
.card{background:#3f3f46;padding:2rem;border-radius:1rem;width:90%;max-width:360px;box-shadow:0 10px 25px rgba(0,0,0,.4)}
h1{text-align:center;color:#166534;margin-bottom:1.5rem;font-size:1.5rem}
label{display:block;margin:.75rem 0 .25rem;font-size:.9rem}
input{width:100%;padding:.75rem;border-radius:.5rem;border:1px solid #166534;background:#18181b;color:#fff;font-size:1rem}
button{width:100%;margin-top:1.5rem;padding:.9rem;background:#166534;color:#fff;border:none;border-radius:.5rem;font-weight:700;font-size:1rem;cursor:pointer}
button:hover{background:#14532d}
.error{color:#f87171;text-align:center;margin-top:1rem;font-size:.9rem}
</style>
</head>
<body>
<div class="card">
<h1>Magician Practice Tools</h1>
<form method="POST">
<label>Password</label>
<input type="password" name="password" required placeholder="Enter password" autofocus>
<button type="submit">Enter</button>
{% if error %}<p class="error">{{error}}</p>{% endif %}
</form>
</div>
<script>
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}
</script>
</body>
</html>
"""

MAIN_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<meta name="theme-color" content="#111111">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json">
<link rel="preload" as="image" href="/cards/9D.svg" fetchpriority="high">
<title>RCAAN</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{color-scheme:dark}
body{
  min-height:100vh;
  min-height:100svh;
  background:#111;
  color:#f4f4f5;
  font-family:Arial,Helvetica,sans-serif;
}
.container{
  width:100%;
  max-width:420px;
  min-height:100vh;
  min-height:100svh;
  margin:0 auto;
  padding:68px 24px 28px;
  display:flex;
  flex-direction:column;
  align-items:center;
  justify-content:center;
  gap:22px;
}
.card-img{
  display:block;
  width:210px;
  height:294px;
  object-fit:contain;
  user-select:none;
  -webkit-user-drag:none;
  filter:drop-shadow(0 14px 28px rgba(0,0,0,.55));
}
.position{
  min-height:54px;
  color:#f4f4f5;
  font-size:46px;
  line-height:1;
  font-weight:700;
  letter-spacing:-2px;
  font-variant-numeric:tabular-nums;
}
.actions{
  width:100%;
  display:flex;
  flex-direction:column;
  gap:12px;
  margin-top:4px;
}
.btn{
  width:100%;
  min-height:56px;
  padding:15px 18px;
  border:1px solid #e4e4e7;
  border-radius:12px;
  background:#e4e4e7;
  color:#111;
  font-size:16px;
  font-weight:700;
  cursor:pointer;
  transition:background .12s ease,transform .12s ease,opacity .12s ease;
}
.btn:active{transform:scale(.985);background:#fff}
.btn:disabled{opacity:.55;cursor:wait}
.settings-trigger{
  position:fixed;
  top:12px;
  right:16px;
  width:22px;
  height:22px;
  padding:0;
  border:0;
  background:transparent;
  color:#a1a1aa;
  font-size:24px;
  line-height:18px;
  text-align:center;
  cursor:pointer;
  opacity:.55;
}
.modal-bg{
  position:fixed;
  inset:0;
  z-index:50;
  display:none;
  align-items:center;
  justify-content:center;
  padding:16px;
  background:rgba(0,0,0,.82);
}
.modal-bg.open{display:flex}
.modal{
  width:100%;
  max-width:480px;
  max-height:90vh;
  overflow-y:auto;
  padding:20px;
  border:1px solid #3f3f46;
  border-radius:16px;
  background:#18181b;
  color:#f4f4f5;
}
.modal h3{
  display:flex;
  align-items:center;
  justify-content:space-between;
  margin-bottom:16px;
  font-size:19px;
}
.close-btn{
  border:0;
  background:transparent;
  color:#e4e4e7;
  font-size:25px;
  cursor:pointer;
}
.section{
  margin-bottom:12px;
  padding:14px;
  border:1px solid #3f3f46;
  border-radius:10px;
}
.section label{display:block;margin:8px 0;cursor:pointer}
input[type=text],input[type=number]{
  width:100%;
  margin:4px 0;
  padding:10px;
  border:1px solid #52525b;
  border-radius:8px;
  background:#09090b;
  color:#fff;
}
.row{display:flex;align-items:center;gap:10px;margin:7px 0}
.row span{flex:1}
.row input{max-width:110px}
.footer-btns{display:flex;gap:8px;margin-top:14px}
.footer-btns button,.modal-action{
  flex:1;
  min-height:42px;
  padding:10px;
  border:1px solid #71717a;
  border-radius:8px;
  background:#e4e4e7;
  color:#111;
  font-weight:700;
  cursor:pointer;
}
.footer-btns .cancel{background:#27272a;color:#f4f4f5}
.logout{
  width:100%;
  margin-top:10px;
  min-height:42px;
  border:1px solid #52525b;
  border-radius:8px;
  background:#27272a;
  color:#f4f4f5;
  font-weight:700;
  cursor:pointer;
}
.custom-grid{
  display:grid;
  grid-template-columns:repeat(4,1fr);
  gap:6px;
  margin-top:8px;
}
.custom-grid input{text-align:center;padding:8px 4px}
small{color:#a1a1aa;font-size:12px}
@media(max-height:650px){
  .container{gap:14px;padding-top:54px}
  .card-img{width:155px;height:217px}
  .position{font-size:38px;min-height:42px}
  .btn{min-height:49px;padding:12px}
}
</style>
</head>
<body>
<button class="settings-trigger" type="button" aria-label="Configurações" onclick="openSettings()">·</button>

<main class="container">
  <img class="card-img" id="cardDisplay" src="/cards/9D.svg" alt="Carta atual" decoding="async" loading="eager" fetchpriority="high">
  <div class="position" id="posNum">1</div>
  <div class="actions">
    <button class="btn" id="cardButton" type="button" onclick="randCard()">Gerar carta aleatória</button>
    <button class="btn" id="positionButton" type="button" onclick="randPos()">Gerar número aleatório</button>
  </div>
</main>

<div class="modal-bg" id="settingsModal">
  <div class="modal">
    <h3>Configurações <button class="close-btn" type="button" onclick="closeSettings()">×</button></h3>

    <div class="section">
      <span>Sequência</span>
      <label><input type="radio" name="stack" value="0" checked> Mnemonica</label>
      <label><input type="radio" name="stack" value="1"> Aronson</label>
      <label><input type="radio" name="stack" value="2"> Stebbins</label>
      <label><input type="radio" name="stack" value="3"> Personalizada</label>
    </div>

    <div class="section" id="customSection" style="display:none">
      <div class="row">
        <span>Baralho personalizado</span>
        <button class="modal-action" type="button" style="flex:0 0 auto" onclick="toggleCustomEdit()">Editar</button>
      </div>
      <div id="customNameShow" style="display:none;margin-top:8px"></div>
      <div id="customEditor" style="display:none">
        <input type="text" id="customName" placeholder="Nome da sequência">
        <div class="custom-grid" id="customInputs"></div>
        <button class="modal-action" type="button" style="width:100%;margin-top:8px" onclick="saveCustomTemp()">Salvar baralho</button>
      </div>
    </div>

    <div class="section">
      <div class="row">
        <span>Cliques antes do resultado</span>
        <input type="number" id="clicksBefore" min="0" max="51" value="0">
      </div>
    </div>

    <div class="section">
      <div class="row">
        <span>Carta da face inferior</span>
        <input type="text" id="faceCard" placeholder="9D">
      </div>
      <small>Exemplo: 9D, AS, KH ou 10C.</small>
      <div class="row" style="margin-top:10px">
        <input type="checkbox" id="saveFace">
        <label for="saveFace">Manter carta da face</label>
      </div>
    </div>

    <div class="footer-btns">
      <button type="button" onclick="saveSettings()">Salvar</button>
      <button class="cancel" type="button" onclick="closeSettings()">Fechar</button>
    </div>
    <button class="logout" type="button" onclick="location.href='/logout'">Sair</button>
  </div>
</div>

<script>
let state = {};
let customTemp = {};

const CARD_CODES = [
  'AS','2S','3S','4S','5S','6S','7S','8S','9S','10S','JS','QS','KS',
  'AH','2H','3H','4H','5H','6H','7H','8H','9H','10H','JH','QH','KH',
  'AD','2D','3D','4D','5D','6D','7D','8D','9D','10D','JD','QD','KD',
  'AC','2C','3C','4C','5C','6C','7C','8C','9C','10C','JC','QC','KC'
];
const cardImageLoads = new Map();

function cardUrl(code){
  const match = String(code || 'AS').toUpperCase().match(/^(10|[2-9]|A|J|Q|K)([SHDC])$/);
  if(!match) return '/cards/AS.svg';
  return '/cards/' + match[1] + match[2] + '.svg';
}

function preloadCard(code){
  const url = cardUrl(code);
  if(cardImageLoads.has(url)) return cardImageLoads.get(url);

  const promise = new Promise(resolve => {
    const image = new Image();
    image.decoding = 'async';
    image.onload = async () => {
      if(typeof image.decode === 'function'){
        try{ await image.decode(); }catch(_error){}
      }
      resolve(true);
    };
    image.onerror = () => {
      cardImageLoads.delete(url);
      console.warn('Não foi possível pré-carregar a imagem:', url);
      resolve(false);
    };
    image.src = url;
    if(image.complete && image.naturalWidth > 0) resolve(true);
  });
  cardImageLoads.set(url, promise);
  return promise;
}

async function warmAllCards(){
  // Small batches avoid flooding Flask while the page is becoming usable.
  for(let i = 0; i < CARD_CODES.length; i += 8){
    const batch = CARD_CODES.slice(i, i + 8);
    await Promise.all(batch.map(preloadCard));
  }
}

function updateUI(){
  const code = state.current_card || 'AS';
  const image = document.getElementById('cardDisplay');
  image.onerror = function(){
    image.onerror = null;
    console.error('Falha ao carregar a imagem da carta:', image.src);
    image.alt = 'Imagem indisponível';
  };
  image.src = cardUrl(code);
  image.alt = 'Carta ' + code;
  document.getElementById('posNum').textContent = state.current_pos || 1;
}

async function loadState(){
  try{
    const response = await fetch('/api/state', {cache:'no-store'});
    if(!response.ok) throw new Error('Falha ao carregar estado');
    state = await response.json();
    updateUI();
    warmAllCards().catch(error => console.warn('Falha no pré-carregamento do baralho:', error));

    const stackInput = document.querySelector('input[name=stack][value="' + state.stack_id + '"]');
    if(stackInput) stackInput.checked = true;
    document.getElementById('clicksBefore').value = state.clicks_before || 0;
    document.getElementById('faceCard').value = state.face_card || '9D';
    document.getElementById('saveFace').checked = !!state.save_face;

    if(state.stack_id == 3){
      document.getElementById('customSection').style.display = 'block';
      if(state.custom_name){
        document.getElementById('customNameShow').style.display = 'block';
        document.getElementById('customNameShow').textContent = state.custom_name;
      }
    }
  }catch(error){
    console.error(error);
  }
}

async function runAction(endpoint){
  const buttons = [
    document.getElementById('cardButton'),
    document.getElementById('positionButton')
  ];
  buttons.forEach(button => button.disabled = true);
  try{
    const response = await fetch(endpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:'{}',
      cache:'no-store'
    });
    if(!response.ok) throw new Error('Falha na solicitação');
    const data = await response.json();
    state.current_card = data.card;
    state.current_pos = data.pos;
    state.card_clicks = data.card_clicks;
    state.pos_clicks = data.pos_clicks;
    state.used = data.used;
    await preloadCard(data.card);
    updateUI();
  }catch(error){
    console.error(error);
  }finally{
    buttons.forEach(button => button.disabled = false);
  }
}

function randCard(){ return runAction('/api/randomise_card'); }
function randPos(){ return runAction('/api/randomise_pos'); }

function openSettings(){
  document.getElementById('settingsModal').classList.add('open');
  document.querySelectorAll('input[name=stack]').forEach(el=>{
    el.onchange = ()=>{
      document.getElementById('customSection').style.display = el.value == 3 ? 'block' : 'none';
    };
  });
}

function closeSettings(){
  document.getElementById('settingsModal').classList.remove('open');
}

function toggleCustomEdit(){
  const editor = document.getElementById('customEditor');
  editor.style.display = editor.style.display === 'none' ? 'block' : 'none';
  if(editor.style.display === 'block'){
    const grid = document.getElementById('customInputs');
    grid.innerHTML = '';
    for(let i=1;i<=52;i++){
      const input = document.createElement('input');
      input.type = 'text';
      input.placeholder = i;
      input.value = (state.stack && state.stack[i]) || '';
      input.dataset.pos = i;
      grid.appendChild(input);
    }
    document.getElementById('customName').value = state.custom_name || '';
  }
}

function saveCustomTemp(){
  customTemp = {};
  document.querySelectorAll('#customInputs input').forEach(input=>{
    if(input.value.trim()) customTemp[input.dataset.pos] = input.value.toUpperCase().trim();
  });
}

async function saveSettings(){
  const selected = document.querySelector('input[name=stack]:checked');
  const payload = {
    stack_id: selected ? parseInt(selected.value, 10) : 0,
    clicks_before: parseInt(document.getElementById('clicksBefore').value, 10) || 0,
    face_card: document.getElementById('faceCard').value.toUpperCase().trim() || '9D',
    save_face: document.getElementById('saveFace').checked,
    custom: customTemp,
    custom_name: document.getElementById('customName').value
  };
  const response = await fetch('/api/settings', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify(payload)
  });
  if(response.ok){
    closeSettings();
    await loadState();
  }
}

if('serviceWorker' in navigator){
  navigator.serviceWorker.register('/sw.js', {updateViaCache:'none'}).catch(error => console.error(error));
}

loadState();
</script>
</body>
</html>
"""

SUPPORT_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RCARN Support</title>
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#166534">
<style>
body{font-family:system-ui,sans-serif;background:#a1a1aa;color:#111;padding:1rem;max-width:700px;margin:0 auto}
h1,h2,h3{color:#166534}
a{color:#166534;font-weight:700}
ul{margin-left:1.2rem}
.section{margin:1.5rem 0}
</style>
</head>
<body>
<a href="/">← Back to App</a>
<h1>RCARN User Guide</h1>
<p>Random Card at Random Number — Flask + PWA edition</p>

<div class="section">
<h2>Login</h2>
<p>Password: <b>xisparis</b></p>
</div>

<div class="section">
<h2>Como usar</h2>
<ul>
<li>Clique no “.” do header para abrir Settings</li>
<li>Escolha o stack (Mnemonica / Aronson / Stebbins / Custom)</li>
<li>Defina quantos cliques antes da força</li>
<li>Se cortar o baralho, coloque a carta de face (bottom) no campo Face Card</li>
<li>Clique na carta grande para resetar as posições usadas</li>
</ul>
</div>

<div class="section">
<h2>PWA / Offline</h2>
<p>As 52 cartas ficam em cache no primeiro load. Depois funciona offline. No celular: “Adicionar à tela inicial”.</p>
</div>
</body>
</html>
"""

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    app.logger.info("Iniciando RCAAN em http://127.0.0.1:5000")
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )
