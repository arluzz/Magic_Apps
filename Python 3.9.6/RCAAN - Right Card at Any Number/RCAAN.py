from flask import Flask, request, jsonify, session, redirect, url_for, render_template_string, make_response
import random
import json
import secrets
from functools import wraps

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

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

CARD_CDN = "https://deckofcardsapi.com/static/img/"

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
    return render_template_string(MAIN_HTML, card_cdn=CARD_CDN)

@app.route("/support")
@login_required
def support():
    return render_template_string(SUPPORT_HTML)

@app.route("/manifest.json")
def manifest():
    data = {
        "name": "Magician Practice Tools - RCARN",
        "short_name": "RCARN",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#18181b",
        "theme_color": "#166534",
        "orientation": "portrait",
        "icons": [
            {
                "src": "https://deckofcardsapi.com/static/img/AS.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable"
            },
            {
                "src": "https://deckofcardsapi.com/static/img/AS.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    }
    resp = make_response(json.dumps(data))
    resp.headers["Content-Type"] = "application/manifest+json"
    return resp

@app.route("/sw.js")
def service_worker():
    sw = """
const CACHE_NAME = 'rcarn-v4';
const CARD_CDN = 'https://deckofcardsapi.com/static/img/';
const CARDS = ['AS','2S','3S','4S','5S','6S','7S','8S','9S','0S','JS','QS','KS',
               'AH','2H','3H','4H','5H','6H','7H','8H','9H','0H','JH','QH','KH',
               'AD','2D','3D','4D','5D','6D','7D','8D','9D','0D','JD','QD','KD',
               'AC','2C','3C','4C','5C','6C','7C','8C','9C','0C','JC','QC','KC'];

const PRECACHE = ['/', '/manifest.json', '/sw.js'];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      const cardUrls = CARDS.map(c => CARD_CDN + c + '.png');
      return cache.addAll([...PRECACHE, ...cardUrls]).catch(() => {});
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  const url = event.request.url;
  if (url.includes('deckofcardsapi.com/static/img/')) {
    event.respondWith(
      caches.match(event.request).then(cached => {
        if (cached) return cached;
        return fetch(event.request).then(resp => {
          if (resp.ok) {
            const clone = resp.clone();
            caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
          }
          return resp;
        }).catch(() => cached);
      })
    );
    return;
  }
  event.respondWith(
    caches.match(event.request).then(cached => cached || fetch(event.request).catch(() => cached))
  );
});
"""
    resp = make_response(sw)
    resp.headers["Content-Type"] = "application/javascript"
    resp.headers["Service-Worker-Allowed"] = "/"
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
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Magician Practice Tools</title>
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#166534">
<meta name="apple-mobile-web-app-capable" content="yes">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,sans-serif;background:#18181b;color:#fff;min-height:100vh}
.header{background:#166534;padding:1rem;font-weight:700;font-size:1.4rem;display:flex;justify-content:center;align-items:center;position:relative}
.header span{cursor:pointer;position:absolute;right:1rem;opacity:.3;font-size:1.2rem}
.container{max-width:480px;margin:0 auto;padding:1rem;text-align:center}
h2{margin:1.5rem 0 .5rem;font-size:1.2rem}
.card-img{width:220px;height:310px;border-radius:1rem;margin:1rem auto;box-shadow:0 10px 25px rgba(0,0,0,.5);cursor:pointer;user-select:none;border:3px solid #166534;object-fit:contain;background:#0f172a}
.info{margin:.5rem 0;font-size:1.1rem}
.btn{display:inline-block;background:#166534;color:#fff;border:none;padding:1rem 1.5rem;margin:.5rem;border-radius:9999px;font-weight:700;font-size:1rem;cursor:pointer;min-width:180px}
.btn:active{transform:scale(.97)}
.modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.7);display:none;align-items:center;justify-content:center;z-index:50;padding:1rem}
.modal-bg.open{display:flex}
.modal{background:#27272a;border-radius:1rem;width:100%;max-width:480px;max-height:90vh;overflow-y:auto;padding:1.25rem}
.modal h3{margin-bottom:1rem;display:flex;justify-content:space-between;align-items:center}
.close-btn{background:transparent;border:none;color:#fff;font-size:1.5rem;cursor:pointer}
.section{border:1px solid #3f3f46;border-radius:.5rem;padding:1rem;margin-bottom:1rem}
.section label{display:block;margin:.4rem 0;cursor:pointer}
input[type=text],input[type=number]{width:100%;padding:.6rem;margin:.3rem 0;border-radius:.5rem;border:1px solid #166534;background:#18181b;color:#fff}
.row{display:flex;gap:.5rem;align-items:center;margin:.5rem 0}
.row span{flex:1}
.row input{flex:1}
.footer-btns{display:flex;gap:.5rem;justify-content:center;margin-top:1rem;flex-wrap:wrap}
.footer-btns button{flex:1;min-width:120px;padding:.8rem;border:none;border-radius:.5rem;font-weight:700;cursor:pointer;color:#fff}
.ok{background:#166534}
.cancel{background:#52525b}
.logout{background:#dc2626;width:100%;margin-top:.5rem}
.custom-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:.4rem;margin-top:.5rem}
.custom-grid input{padding:.4rem;font-size:.85rem;text-align:center}
.toggle{display:flex;align-items:center;gap:.5rem}
small{font-size:.75rem;color:#a1a1aa}
</style>
</head>
<body>
<div class="header">
Magician Practice Tools
<span onclick="openSettings()">.</span>
</div>

<div class="container">
<h2>Any Card At Any Number Generator</h2>
<img class="card-img" id="cardDisplay" src="{{card_cdn}}AS.png" alt="card" onclick="resetUsed()">
<p class="info">Your random card is : <b id="cardName">AS</b></p>
<p class="info">Your random position is : <b id="posNum">1</b></p>
<button class="btn" onclick="randCard()">RANDOMISE CARD</button>
<button class="btn" onclick="randPos()">RANDOMISE POSITION</button>
</div>

<div class="modal-bg" id="settingsModal">
<div class="modal">
<h3>Settings <button class="close-btn" onclick="closeSettings()">×</button></h3>

<div class="section">
<span>Select Stack:</span>
<label><input type="radio" name="stack" value="0" checked> Mnemonica</label>
<label><input type="radio" name="stack" value="1"> Aronson</label>
<label><input type="radio" name="stack" value="2"> Stebbins</label>
<label><input type="radio" name="stack" value="3"> Custom Stack</label>
</div>

<div class="section" id="customSection" style="display:none">
<div class="row">
<span>Custom stack :</span>
<button class="btn" style="min-width:auto;padding:.4rem .8rem;font-size:.85rem" onclick="toggleCustomEdit()">Input / Update</button>
</div>
<div id="customNameShow" style="display:none;margin-top:.5rem"></div>
<div id="customEditor" style="display:none">
<input type="text" id="customName" placeholder="Stack name">
<div class="custom-grid" id="customInputs"></div>
<button class="btn" style="margin-top:.5rem" onclick="saveCustomTemp()">Save Custom</button>
</div>
</div>

<div class="section">
<div class="row">
<span>Number of clicks <b>before</b> force :</span>
<input type="number" id="clicksBefore" min="0" value="0" style="max-width:80px">
</div>
</div>

<div class="section">
<div class="row">
<span>Face Card :</span>
<input type="text" id="faceCard" placeholder="9H" style="max-width:100px">
</div>
<small>(e.g. 9H = Nine of Hearts)</small>
<div class="toggle" style="margin-top:.5rem">
<input type="checkbox" id="saveFace">
<label for="saveFace">Save Face Card</label>
</div>
</div>

<div class="footer-btns">
<button class="ok" onclick="saveSettings()">Ok</button>
<button class="cancel" onclick="closeSettings()">Cancel</button>
</div>
<button class="logout" onclick="location.href='/logout'">Log Out</button>
<button class="btn" style="width:100%;margin-top:.5rem;background:#3f3f46" onclick="location.href='/support'">Help / Support</button>
</div>
</div>

<script>
const CARD_CDN = "{{card_cdn}}";
let state = {};
let customTemp = {};

function cardUrl(code){
  let c = code;
  if(c.startsWith("10")) c = "0" + c.slice(2);
  return CARD_CDN + c + ".png";
}

async function loadState(){
  const r = await fetch('/api/state');
  state = await r.json();
  updateUI();
  document.querySelector(`input[name=stack][value="${state.stack_id}"]`).checked = true;
  document.getElementById('clicksBefore').value = state.clicks_before;
  document.getElementById('faceCard').value = state.face_card;
  document.getElementById('saveFace').checked = state.save_face;
  if(state.stack_id == 3){
    document.getElementById('customSection').style.display = 'block';
    if(state.custom_name){
      document.getElementById('customNameShow').style.display = 'block';
      document.getElementById('customNameShow').textContent = 'Custom stack in use: ' + state.custom_name;
    }
  }
}

function updateUI(){
  const code = state.current_card || 'AS';
  document.getElementById('cardDisplay').src = cardUrl(code);
  document.getElementById('cardName').textContent = code;
  document.getElementById('posNum').textContent = state.current_pos || 1;
}

async function randCard(){
  const r = await fetch('/api/randomise_card', {method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'});
  const d = await r.json();
  state.current_card = d.card;
  state.current_pos = d.pos;
  state.card_clicks = d.card_clicks;
  state.pos_clicks = d.pos_clicks;
  state.used = d.used;
  updateUI();
}

async function randPos(){
  const r = await fetch('/api/randomise_pos', {method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'});
  const d = await r.json();
  state.current_card = d.card;
  state.current_pos = d.pos;
  state.card_clicks = d.card_clicks;
  state.pos_clicks = d.pos_clicks;
  state.used = d.used;
  updateUI();
}

async function resetUsed(){
  const r = await fetch('/api/reset', {method:'POST'});
  const d = await r.json();
  state.current_card = d.card;
  state.current_pos = d.pos;
  state.used = [];
  state.card_clicks = 0;
  state.pos_clicks = 0;
  updateUI();
}

function openSettings(){
  document.getElementById('settingsModal').classList.add('open');
  document.querySelectorAll('input[name=stack]').forEach(el=>{
    el.onchange = ()=>{
      document.getElementById('customSection').style.display = el.value==3 ? 'block' : 'none';
    }
  });
}

function closeSettings(){
  document.getElementById('settingsModal').classList.remove('open');
}

function toggleCustomEdit(){
  const ed = document.getElementById('customEditor');
  ed.style.display = ed.style.display==='none' ? 'block' : 'none';
  if(ed.style.display==='block'){
    const grid = document.getElementById('customInputs');
    grid.innerHTML = '';
    for(let i=1;i<=52;i++){
      const inp = document.createElement('input');
      inp.type = 'text';
      inp.placeholder = i;
      inp.value = (state.stack && state.stack[i]) || '';
      inp.dataset.pos = i;
      inp.onchange = e => customTemp[i] = e.target.value.toUpperCase();
      grid.appendChild(inp);
    }
    document.getElementById('customName').value = state.custom_name || '';
  }
}

function saveCustomTemp(){
  customTemp = {};
  document.querySelectorAll('#customInputs input').forEach(inp=>{
    if(inp.value.trim()) customTemp[inp.dataset.pos] = inp.value.toUpperCase().trim();
  });
  alert('Custom stack loaded in memory. Click Ok to apply.');
}

async function saveSettings(){
  const sid = parseInt(document.querySelector('input[name=stack]:checked').value);
  const payload = {
    stack_id: sid,
    clicks_before: parseInt(document.getElementById('clicksBefore').value)||0,
    face_card: document.getElementById('faceCard').value.toUpperCase().trim()||'9D',
    save_face: document.getElementById('saveFace').checked,
    custom: customTemp,
    custom_name: document.getElementById('customName') ? document.getElementById('customName').value : ''
  };
  await fetch('/api/settings', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  closeSettings();
  loadState();
}

if('serviceWorker' in navigator){
  navigator.serviceWorker.register('/sw.js').then(()=>console.log('SW registered')).catch(console.error);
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
    print("RCARN ready → http://127.0.0.1:5000")
    print("Password: xisparis")
    app.run(host="0.0.0.0", port=5000, debug=False)
