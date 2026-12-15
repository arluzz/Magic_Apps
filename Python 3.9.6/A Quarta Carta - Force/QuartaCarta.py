# -*- coding: utf-8 -*-
"""
A Quarta Carta - Force | versão Flask
Compatível com Python 3.9.6

Instalação: python -m pip install flask
Execução:   python QuartaCarta.py

A aplicação fica em um único arquivo: backend Flask, HTML, CSS e JavaScript.
O estado da rotina é guardado em um cookie assinado pelo Flask/ItsDangerous.
"""

import os
import random
import secrets
import time
from datetime import timedelta

from flask import Flask, jsonify, make_response, render_template_string, request
from itsdangerous import BadSignature, URLSafeTimedSerializer


# -----------------------------------------------------------------------------
# Configuração
# -----------------------------------------------------------------------------

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["JSON_AS_ASCII"] = False

COOKIE_NAME = "quarta_carta_state"
COOKIE_TTL_SECONDS = 300  # 5 minutos
MAX_RANDOM_ATTEMPTS = 999

# Imagens de baralho usadas: AustinGabriel/Public-Domain-and-CC0-Playing-Cards (licença CC0).

serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"], salt="quarta-carta-force-v1")

SUITS = [
    {"symbol": "♠", "name": "Espadas", "color": "black"},
    {"symbol": "♥", "name": "Copas", "color": "red"},
    {"symbol": "♦", "name": "Ouros", "color": "red"},
    {"symbol": "♣", "name": "Paus", "color": "black"},
]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def default_state():
    return {
        "random_attempts": 0,
        "completed_attempts": 0,
        "picks": [],
        "round_forced": False,
        "forced_until": 0,
    }


def clean_state(raw):
    """Valida os dados vindos do cookie antes de usá-los."""
    state = default_state()
    if not isinstance(raw, dict):
        return state

    try:
        state["random_attempts"] = max(0, min(MAX_RANDOM_ATTEMPTS, int(raw.get("random_attempts", 0))))
        state["completed_attempts"] = max(0, int(raw.get("completed_attempts", 0)))
        state["forced_until"] = max(0, int(raw.get("forced_until", 0)))
        state["round_forced"] = bool(raw.get("round_forced", False))

        raw_picks = raw.get("picks", [])
        if isinstance(raw_picks, list):
            safe_picks = []
            used_slots = set()
            for item in raw_picks[:52]:
                if not isinstance(item, dict):
                    continue
                slot = int(item.get("slot", -1))
                rank = str(item.get("rank", ""))
                suit = str(item.get("suit", ""))
                suit_name = str(item.get("suit_name", ""))
                color = str(item.get("color", "black"))
                forced = bool(item.get("forced", False))
                if slot < 0 or slot >= 52 or slot in used_slots:
                    continue
                if rank not in RANKS or suit not in [s["symbol"] for s in SUITS]:
                    continue
                if color not in ("red", "black"):
                    color = "black"
                safe_picks.append({
                    "slot": slot,
                    "rank": rank,
                    "suit": suit,
                    "suit_name": suit_name[:20],
                    "color": color,
                    "forced": forced,
                })
                used_slots.add(slot)
            state["picks"] = safe_picks
    except (TypeError, ValueError, OverflowError):
        return default_state()

    # O bloqueio é contado a partir do momento em que a carta foi forçada.
    # Mesmo que o cookie seja renovado por novas ações, esse horário não muda.
    if state["forced_until"] and int(time.time()) >= state["forced_until"]:
        state["forced_until"] = 0
        state["completed_attempts"] = 0
        state["round_forced"] = False
        state["picks"] = []

    return state


def load_state():
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return default_state()
    try:
        decoded = serializer.loads(token, max_age=COOKIE_TTL_SECONDS)
        return clean_state(decoded)
    except (BadSignature, TypeError, ValueError):
        return default_state()


def attach_state_cookie(response, state):
    token = serializer.dumps(state)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=COOKIE_TTL_SECONDS,
        httponly=True,
        secure=request.is_secure,
        samesite="Lax",
        path="/",
    )
    return response


def json_response(payload, state, status=200):
    response = make_response(jsonify(payload), status)
    attach_state_cookie(response, state)
    return response


def random_card(excluded=None):
    excluded = set(excluded or [])
    available = []
    for rank in RANKS:
        for suit in SUITS:
            key = rank + suit["symbol"]
            if key not in excluded:
                available.append((rank, suit))
    if not available:
        available = [(rank, suit) for rank in RANKS for suit in SUITS]

    rank, suit = random.choice(available)
    return {
        "rank": rank,
        "suit": suit["symbol"],
        "suit_name": suit["name"],
        "color": suit["color"],
        "forced": False,
    }


def queen_of_diamonds():
    return {
        "rank": "Q",
        "suit": "♦",
        "suit_name": "Ouros",
        "color": "red",
        "forced": True,
    }


# -----------------------------------------------------------------------------
# Interface: HTML/CSS/JS embutidos para manter tudo em um único .py
# -----------------------------------------------------------------------------

PAGE = r'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#07150f">
<link rel="preconnect" href="https://raw.githubusercontent.com" crossorigin>
<link rel="dns-prefetch" href="//raw.githubusercontent.com">
<link rel="preload" as="image" href="https://raw.githubusercontent.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards/main/svg%20cards/card%20backs/card%20back%20blue.svg">
<title>Quarta Carta</title>
<style>
:root{color-scheme:dark;--felt:#09271b;--green:#194b34;--ink:#17231c}
*{box-sizing:border-box}
html,body{width:100%;height:100%;margin:0;overflow:hidden}
body{
  background:
    radial-gradient(ellipse at 50% 48%,rgba(12,36,24,.42) 0%,rgba(4,14,9,.84) 52%,transparent 82%),
    radial-gradient(ellipse at 50% 50%,#07110b 0%,#030805 72%,#010302 100%);
  font-family:Georgia,"Times New Roman",serif;
  -webkit-tap-highlight-color:transparent;
  user-select:none;
}
#spread{
  position:fixed;inset:0;width:100vw;height:100vh;height:100dvh;
  overflow:hidden;touch-action:none;
}
#pageTitle{
  position:fixed;z-index:5;top:18px;left:50%;transform:translateX(-50%);
  color:rgba(224,235,226,.58);font:500 11px/1.2 system-ui,-apple-system,"Segoe UI",sans-serif;
  letter-spacing:.2em;text-transform:uppercase;white-space:nowrap;pointer-events:none;
}
.playing-card{
  position:absolute;display:block;left:var(--x);top:var(--y);
  width:clamp(44px,5.2vw,78px);aspect-ratio:5/7;
  padding:0;border:0;border-radius:9px;background:transparent;
  appearance:none;-webkit-appearance:none;outline:none;cursor:pointer;
  perspective:1200px;
  transform:translate(-50%,-50%) rotate(var(--tilt,0deg)) scale(var(--scale,1));
  transform-origin:center;transform-style:preserve-3d;isolation:isolate;
  z-index:var(--z,1);
  transition:filter .16s ease,transform .16s ease;
}
.playing-card:focus-visible{outline:2px solid rgba(227,255,236,.9);outline-offset:5px}
.playing-card:hover:not(:disabled){
  z-index:60;filter:drop-shadow(0 14px 18px rgba(0,0,0,.58));
  transform:translate(-50%,-50%) rotate(var(--tilt,0deg)) scale(calc(var(--scale,1) + .08));
}
.playing-card:disabled{opacity:1;cursor:default}
.inner{
  position:absolute;inset:0;width:100%;height:100%;border-radius:10px;
  transform:rotateY(0deg);transform-style:preserve-3d;
  -webkit-transform-style:preserve-3d;
  transition:transform .72s cubic-bezier(.2,.72,.18,1);
  will-change:transform;
}
.playing-card.revealed .inner{transform:rotateY(180deg)!important}
.face{
  position:absolute;inset:0;overflow:hidden;border-radius:10px;
  backface-visibility:hidden;-webkit-backface-visibility:hidden;
  box-shadow:0 9px 24px rgba(0,0,0,.34),0 2px 5px rgba(0,0,0,.24);
}
.back{
  padding:0;border:1px solid rgba(255,255,255,.78);
  background:#173c6b;
}
.face-image{
  display:block;width:100%;height:100%;object-fit:fill;
  border-radius:8px;pointer-events:none;-webkit-user-drag:none;
}
.front{
  transform:rotateY(180deg);padding:0;color:var(--ink);
  border:1px solid #d8d2c5;background:#fffdf5;
}
.front.red{color:#c52e43}
.corner{
  position:absolute;top:6px;left:7px;display:flex;flex-direction:column;
  align-items:center;font-weight:700;font-size:clamp(13px,1.5vw,20px);line-height:1;
}
.corner .suit-small{font-size:.82em;margin-top:2px}
.corner.bottom{top:auto;left:auto;bottom:6px;right:7px;transform:rotate(180deg)}
.center-suit{
  position:absolute;inset:0;display:grid;place-items:center;
  font-size:clamp(34px,4.5vw,58px);font-family:Georgia,serif;
}
@media(max-width:600px){
  #spread{padding:0}
  .playing-card{width:clamp(52px,16vw,84px);border-radius:7px}
  .face,.inner{border-radius:7px}
  .back{padding:4px}
  .front{padding:5px}
  .corner{top:4px;left:5px;font-size:clamp(11px,3.4vw,16px)}
  .corner.bottom{top:auto;left:auto;bottom:4px;right:5px}
  .center-suit{font-size:clamp(27px,8vw,42px)}
}
#settingsModal{
  position:fixed;z-index:20;inset:0;display:grid;place-items:center;
  padding:20px;background:rgba(0,0,0,.58);backdrop-filter:blur(8px);
}
#settingsModal[hidden]{display:none}
.settings-panel{
  width:min(300px,90vw);display:grid;grid-template-columns:1fr auto auto;
  align-items:center;gap:9px;padding:16px;
  border:1px solid rgba(220,245,225,.2);border-radius:17px;
  background:linear-gradient(145deg,#173c29,#091d13);
  box-shadow:0 20px 70px rgba(0,0,0,.45);
}
#randomAttempts{
  min-width:0;width:100%;height:42px;padding:0 12px;
  border:1px solid rgba(210,239,218,.2);border-radius:10px;
  outline:none;color:#f4fff6;background:rgba(0,0,0,.24);
  font:600 16px system-ui,sans-serif;
}
#randomAttempts:focus{border-color:#a8e5bd}
.icon-button{
  display:grid;place-items:center;width:42px;height:42px;
  border:1px solid rgba(210,239,218,.18);border-radius:10px;
  color:#edf8ef;background:rgba(255,255,255,.06);
  font:20px system-ui,sans-serif;cursor:pointer;
}
.icon-button.save{color:#092015;background:#a8e5bd;border-color:#a8e5bd}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
</style>
</head>
<body>
<div id="pageTitle">Gerador de cartas aleatórias</div>
<main id="spread" aria-label="Cartas"></main>
<div id="settingsModal" hidden>
  <section class="settings-panel" role="dialog" aria-modal="true" aria-label="Configurações">
    <label class="sr-only" for="randomAttempts">Tentativas aleatórias antes de forçar</label>
    <input id="randomAttempts" type="number" min="0" max="999" step="1" value="{{ state.random_attempts }}" inputmode="numeric">
    <button class="icon-button" id="cancelSettings" type="button" aria-label="Fechar">×</button>
    <button class="icon-button save" id="saveSettings" type="button" aria-label="Salvar">✓</button>
  </section>
</div>
<script>
const INITIAL_PICKS = {{ state.picks|tojson }};
const INITIAL_STATE = {randomAttempts:{{ state.random_attempts|int }}};
const spread=document.getElementById('spread');
const modal=document.getElementById('settingsModal');
const input=document.getElementById('randomAttempts');
let picks=Array.isArray(INITIAL_PICKS)?INITIAL_PICKS.slice():[];
let busy=false;
let rightSwipes=0;
let pointerStart=null;
let swallowClick=false;

const FRONT_BASE='https://raw.githubusercontent.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards/main/svg%20cards/card%20fronts/';
const BACK_IMAGE='https://raw.githubusercontent.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards/main/svg%20cards/card%20backs/card%20back%20blue.svg';
const SUIT_FOLDER={'♠':'spades','♥':'hearts','♦':'diamonds','♣':'clubs'};
const RANK_FILE={'A':'ace','J':'jack','Q':'queen','K':'king'};

function frontImageUrl(card){
  const suit=SUIT_FOLDER[card.suit]||'spades';
  const rank=RANK_FILE[String(card.rank)]||String(card.rank);
  const filename=encodeURIComponent(rank+' of '+suit+'.svg');
  return FRONT_BASE+suit+'/'+filename;
}

// Preload das 52 faces para que o clique não inicie um download novo.
const FACE_IMAGE_CACHE=new Map();

function preloadFace(url,priority){
  let entry=FACE_IMAGE_CACHE.get(url);
  if(entry){
    if(priority==='high')entry.image.fetchPriority='high';
    return entry.promise;
  }

  const image=new Image();
  image.decoding='async';
  image.fetchPriority=priority||'low';
  let resolvePromise;
  const promise=new Promise(function(resolve){resolvePromise=resolve;});
  let finished=false;
  function done(){
    if(finished)return;
    finished=true;
    resolvePromise(image.naturalWidth>0?image:null);
  }
  image.onload=function(){
    if(typeof image.decode==='function'){
      image.decode().catch(function(){}).finally(done);
    }else done();
  };
  image.onerror=done;
  entry={image:image,promise:promise,resolve:done};
  FACE_IMAGE_CACHE.set(url,entry);
  image.src=url;

  if(image.complete&&image.naturalWidth>0){
    if(typeof image.decode==='function'){
      image.decode().catch(function(){}).finally(done);
    }else done();
  }
  return promise;
}

function preloadWholeDeck(){
  const ranks=['A','2','3','4','5','6','7','8','9','10','J','Q','K'];
  const suits=['♠','♥','♦','♣'];
  suits.forEach(function(suit){
    ranks.forEach(function(rank){
      preloadFace(frontImageUrl({rank:rank,suit:suit}), 'low');
    });
  });
}

preloadWholeDeck();

function cardMarkup(card){
  const front=frontImageUrl(card);
  const label=String(card.rank)+' de '+String(card.suit_name||'');
  return '<div class="inner">'+
    '<div class="face back"><img class="face-image" src="'+BACK_IMAGE+'" alt="" draggable="false"></div>'+
    '<div class="face front"><img class="face-image" src="'+front+'" alt="'+label+'" draggable="false"></div>'+
  '</div>';
}

function restorePicks(){
  picks.forEach(function(item){
    const el=spread.querySelector('[data-slot="'+item.slot+'"]');
    if(!el)return;
    el.innerHTML=cardMarkup(item);
    el.classList.add('revealed');
    el.disabled=true;
    el.setAttribute('aria-label',String(item.rank)+' '+String(item.suit));
  });
}

function createBoard(){
  spread.innerHTML='';

  const screenWidth=window.innerWidth;
  const columns=screenWidth<620?8:(screenWidth<1100?10:13);
  const rows=Math.ceil(52/columns);
  const anchors=[];

  const left=5;
  const right=95;
  const top=10;
  const bottom=90;
  const stepX=columns>1?(right-left)/(columns-1):0;
  const stepY=rows>1?(bottom-top)/(rows-1):0;

  for(let row=0;row<rows;row++){
    for(let col=0;col<columns;col++){
      anchors.push({
        x:left+col*stepX,
        y:top+row*stepY
      });
    }
  }

  // Mistura as posições para que os naipes e valores não fiquem agrupados.
  for(let i=anchors.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1));
    const temp=anchors[i];
    anchors[i]=anchors[j];
    anchors[j]=temp;
  }

  for(let slot=0;slot<52;slot++){
    const anchor=anchors[slot];
    const el=document.createElement('button');
    el.type='button';
    el.className='playing-card';
    el.dataset.slot=String(slot);
    el.setAttribute('aria-label','Carta');

    const jitterX=stepX*0.22;
    const jitterY=stepY*0.20;
    el.style.setProperty('--x',(anchor.x+(Math.random()*2-1)*jitterX).toFixed(2)+'%');
    el.style.setProperty('--y',(anchor.y+(Math.random()*2-1)*jitterY).toFixed(2)+'%');
    el.style.setProperty('--tilt',(Math.random()*30-15).toFixed(2)+'deg');
    el.style.setProperty('--scale',(0.92+Math.random()*0.12).toFixed(2));
    el.style.setProperty('--z',String(1+Math.floor(Math.random()*52)));

    el.innerHTML='<div class="inner">'+
      '<div class="face back"><img class="face-image" src="'+BACK_IMAGE+'" alt="" draggable="false"></div>'+
      '<div class="face front"></div></div>';
    el.addEventListener('click',function(){chooseCard(slot);});
    spread.appendChild(el);
  }

  restorePicks();
}

async function postJSON(url,body){
  const response=await fetch(url,{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    credentials:'same-origin',
    cache:'no-store',
    body:JSON.stringify(body||{})
  });
  const data=await response.json();
  if(!response.ok||!data.ok)throw new Error(data.error||'Request failed');
  return data;
}

async function chooseCard(slot){
  if(busy||picks.length>=52)return;
  busy=true;
  let el=spread.querySelector('[data-slot="'+slot+'"]');
  try{
    if(!el||el.disabled){busy=false;return;}
    el.disabled=true;
    const data=await postJSON('/api/choose',{slot:slot});
    const card=data.card;
    await preloadFace(frontImageUrl(card),'high');
    picks.push(card);
    el.innerHTML=cardMarkup(card);
    void el.offsetWidth;
    requestAnimationFrame(function(){
      el.classList.add('revealed');
    });
    el.setAttribute('aria-label',String(card.rank)+' '+String(card.suit));
  }catch(error){
    if(el)el.disabled=false;
    console.error(error);
  }finally{
    busy=false;
  }
}

function openSettings(){
  input.value=String(INITIAL_STATE.randomAttempts);
  modal.hidden=false;
  setTimeout(function(){input.focus();input.select();},30);
}
function closeSettings(){modal.hidden=true;}
document.getElementById('cancelSettings').addEventListener('click',closeSettings);
modal.addEventListener('click',function(event){if(event.target===modal)closeSettings();});
document.addEventListener('keydown',function(event){
  if(event.key==='Escape'&&!modal.hidden)closeSettings();
  if(event.key==='Enter'&&!modal.hidden)saveSettings();
});

async function saveSettings(){
  const amount=Number.parseInt(input.value,10);
  if(!Number.isInteger(amount)||amount<0||amount>999){input.focus();return;}
  const button=document.getElementById('saveSettings');
  button.disabled=true;
  try{
    const data=await postJSON('/api/settings',{random_attempts:amount});
    INITIAL_STATE.randomAttempts=data.random_attempts;
    picks=[];
    createBoard();
    closeSettings();
  }catch(error){
    console.error(error);
  }finally{
    button.disabled=false;
  }
}
document.getElementById('saveSettings').addEventListener('click',saveSettings);

// Quatro arrastos distintos para a direita abrem o painel de configuração.
spread.addEventListener('pointerdown',function(event){
  if(event.pointerType==='mouse'&&event.button!==0)return;
  if(!event.target.closest('.playing-card'))return;
  pointerStart={x:event.clientX,y:event.clientY};
});
spread.addEventListener('pointerup',function(event){
  if(!pointerStart)return;
  const dx=event.clientX-pointerStart.x;
  const dy=event.clientY-pointerStart.y;
  pointerStart=null;
  if(dx>55&&Math.abs(dy)<90){
    swallowClick=true;
    rightSwipes++;
    if(rightSwipes>=4){rightSwipes=0;openSettings();}
    setTimeout(function(){swallowClick=false;},180);
  }
});
spread.addEventListener('pointercancel',function(){pointerStart=null;});
spread.addEventListener('click',function(event){
  if(swallowClick){event.preventDefault();event.stopImmediatePropagation();}
},true);

createBoard();
</script>
</body>
</html>'''


# -----------------------------------------------------------------------------
# Rotas Flask
# -----------------------------------------------------------------------------


@app.route("/", methods=["GET"])
def index():
    state = load_state()

    # Ao recarregar depois de uma sequência completa, começa um novo conjunto.
    # O marcador de 5 minutos continua no cookie, então a carta não será forçada
    # novamente durante esse período.
    if len(state["picks"]) >= 4:
        state["picks"] = []
        state["round_forced"] = False

    response = make_response(render_template_string(PAGE, state=state))
    attach_state_cookie(response, state)
    return response


@app.route("/api/choose", methods=["POST"])
def choose():
    state = load_state()
    data = request.get_json(silent=True) or {}

    try:
        slot = int(data.get("slot", -1))
    except (TypeError, ValueError):
        return json_response({"ok": False, "error": "Carta inválida."}, state, 400)

    if slot < 0 or slot >= 52:
        return json_response({"ok": False, "error": "Carta inválida."}, state, 400)
    if len(state["picks"]) >= 52:
        return json_response({"ok": False, "error": "Todas as cartas já foram escolhidas."}, state, 409)
    if any(item["slot"] == slot for item in state["picks"]):
        return json_response({"ok": False, "error": "Você já escolheu essa carta."}, state, 409)

    excluded = [item["rank"] + item["suit"] for item in state["picks"]]
    pick_in_group = len(state["picks"]) % 4
    is_fourth_choice = pick_in_group == 3
    cooldown_active = state["forced_until"] > int(time.time())
    should_force = (
        is_fourth_choice
        and not cooldown_active
        and state["completed_attempts"] >= state["random_attempts"]
    )

    if should_force:
        card = queen_of_diamonds()
        state["round_forced"] = True
        state["forced_until"] = int(time.time()) + COOKIE_TTL_SECONDS
    else:
        # Se esta rodada está elegível para a força, reserve Q♦ para a quarta
        # escolha. Assim ela não pode aparecer por acaso entre as três primeiras.
        if not cooldown_active and state["completed_attempts"] >= state["random_attempts"]:
            excluded.append("Q♦")
        card = random_card(excluded)

    card["slot"] = slot
    state["picks"].append(card)

    if pick_in_group == 3:
        if not state["round_forced"]:
            state["completed_attempts"] += 1
        state["round_forced"] = False

    response_data = {
        "ok": True,
        "card": card,
        "pick_number": len(state["picks"]),
        "completed_attempts": state["completed_attempts"],
        "random_attempts": state["random_attempts"],
        "forced": bool(card.get("forced")),
    }
    return json_response(response_data, state)


@app.route("/api/new-round", methods=["POST"])
def new_round():
    state = load_state()
    state["picks"] = []
    state["round_forced"] = False
    return json_response({"ok": True}, state)


@app.route("/api/settings", methods=["POST"])
def settings():
    state = load_state()
    data = request.get_json(silent=True) or {}

    try:
        amount = int(data.get("random_attempts", -1))
    except (TypeError, ValueError):
        amount = -1

    if amount < 0 or amount > MAX_RANDOM_ATTEMPTS:
        return json_response({"ok": False, "error": "Use um número entre 0 e 999."}, state, 400)

    state["random_attempts"] = amount
    state["completed_attempts"] = 0
    state["picks"] = []
    state["round_forced"] = False
    return json_response({"ok": True, "random_attempts": amount}, state)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "app": "Quarta Carta - Force"})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    print("\n[A Quarta Carta - Force] Servidor iniciado.")
    print("Acesse: http://127.0.0.1:{0}\n".format(port))
    app.run(host=host, port=port, debug=False)