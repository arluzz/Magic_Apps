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
            for item in raw_picks[:4]:
                if not isinstance(item, dict):
                    continue
                slot = int(item.get("slot", -1))
                rank = str(item.get("rank", ""))
                suit = str(item.get("suit", ""))
                suit_name = str(item.get("suit_name", ""))
                color = str(item.get("color", "black"))
                forced = bool(item.get("forced", False))
                if slot < 0 or slot >= 16 or slot in used_slots:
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
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
  grid-template-rows:repeat(4,minmax(0,1fr));
  gap:clamp(7px,1.6vw,22px);
  padding:54px clamp(10px,2vw,28px) 16px;
  place-items:center;overflow:hidden;touch-action:none;
}
#pageTitle{
  position:fixed;z-index:5;top:18px;left:50%;transform:translateX(-50%);
  color:rgba(224,235,226,.58);font:500 11px/1.2 system-ui,-apple-system,"Segoe UI",sans-serif;
  letter-spacing:.2em;text-transform:uppercase;white-space:nowrap;pointer-events:none;
}
.playing-card{
  position:relative;display:block;width:min(100%,16.5vh);aspect-ratio:5/7;
  padding:0;border:0;border-radius:10px;background:transparent;
  appearance:none;-webkit-appearance:none;outline:none;cursor:pointer;
  perspective:1100px;transform:rotate(var(--tilt,0deg));
  transform-style:preserve-3d;isolation:isolate;
}
.playing-card:focus-visible{outline:2px solid rgba(227,255,236,.9);outline-offset:5px}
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
  padding:6px;border:1px solid rgba(166,190,171,.38);
  background:linear-gradient(145deg,#111a14,#050906);
}
.back-pattern{
  position:relative;display:grid;place-items:center;width:100%;height:100%;
  overflow:hidden;border:2px solid #1b3827;border-radius:6px;
  background:
    repeating-linear-gradient(45deg,rgba(12,39,24,.96) 0 3px,rgba(21,55,34,.98) 3px 6px),
    #07150c;
}
.back-pattern:before,.back-pattern:after{
  content:"";position:absolute;width:62%;height:62%;border:2px solid rgba(145,177,151,.44);
  transform:rotate(45deg);border-radius:4px;
}
.back-pattern:after{width:38%;height:38%;border-color:rgba(145,177,151,.28)}
.back-mark{width:18%;height:18%;background:#819987;transform:rotate(45deg);border:3px solid #1b3827;z-index:1}
.front{
  transform:rotateY(180deg);padding:0;color:var(--ink);
  border:1px solid #f5f1e6;background:linear-gradient(145deg,#fffefa,#e9e9df);
}
.card-art{display:block;width:100%;height:100%;border-radius:9px}
.court-art{background:#fffdf5}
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
  #spread{gap:8px;padding:48px 10px 10px}
  .playing-card{width:min(100%,13.8vh);border-radius:7px}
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

const SUIT_PATHS = {
  '♥':'M50 91 C39 79 7 54 7 30 C7 10 32 3 50 24 C68 3 93 10 93 30 C93 54 61 79 50 91 Z',
  '♦':'M50 4 L94 50 L50 96 L6 50 Z',
  '♠':'M50 5 C39 22 8 43 8 61 C8 80 28 87 43 72 C41 84 35 92 26 96 L74 96 C65 92 59 84 57 72 C72 87 92 80 92 61 C92 43 61 22 50 5 Z',
  '♣':'M50 5 C35 5 25 19 30 33 C15 27 4 39 7 53 C10 68 26 72 39 62 C39 76 34 89 25 96 L75 96 C66 89 61 76 61 62 C74 72 90 68 93 53 C96 39 85 27 70 33 C75 19 65 5 50 5 Z'
};

function suitShape(suit,x,y,size,color,rotation){
  const path=SUIT_PATHS[suit]||SUIT_PATHS['♠'];
  return '<g transform="translate('+x+' '+y+') rotate('+(rotation||0)+') scale('+(size/100)+') translate(-50 -50)" fill="'+color+'"><path d="'+path+'"/></g>';
}

function cardFrame(rank,suit,color){
  const index='<g fill="'+color+'" font-family="Georgia,serif" font-weight="bold" text-anchor="middle">'+
    '<text x="20" y="31" font-size="24">'+rank+'</text></g>'+
    suitShape(suit,20,48,17,color,0);
  return '<rect x="1.5" y="1.5" width="197" height="277" rx="9" fill="#fffdf5" stroke="#b8ad98" stroke-width="2"/>'+
    '<rect x="7" y="7" width="186" height="266" rx="6" fill="none" stroke="#d8cdb9" stroke-width="1"/>'+
    '<path d="M13 81 V13 H81 M119 13 H187 V81 M13 199 V267 H81 M119 267 H187 V199" fill="none" stroke="#d7cbb5" stroke-width="1"/>'+
    '<g>'+index+'</g>'+
    '<g transform="translate(200 280) rotate(180)">'+index+'</g>';
}

function pipCard(rank,suit,color){
  const positions={
    '2':[[100,65],[100,215]],
    '3':[[100,48],[100,140],[100,232]],
    '4':[[62,62],[138,62],[62,218],[138,218]],
    '5':[[62,62],[138,62],[100,140],[62,218],[138,218]],
    '6':[[62,48],[138,48],[62,140],[138,140],[62,232],[138,232]],
    '7':[[62,43],[138,43],[100,91],[62,140],[138,140],[62,237],[138,237]],
    '8':[[62,43],[138,43],[62,91],[138,91],[62,189],[138,189],[62,237],[138,237]],
    '9':[[62,43],[138,43],[62,91],[138,91],[100,140],[62,189],[138,189],[62,237],[138,237]],
    '10':[[62,37],[138,37],[62,86],[138,86],[62,140],[138,140],[62,194],[138,194],[62,243],[138,243]]
  };
  let marks='';
  if(rank==='A'){
    marks=suitShape(suit,100,140,76,color,0)+
      '<circle cx="100" cy="140" r="46" fill="none" stroke="'+color+'" stroke-width="1.5" opacity=".4"/>'+
      '<circle cx="100" cy="140" r="51" fill="none" stroke="'+color+'" stroke-width=".8" opacity=".3"/>';
  }else{
    const pts=positions[rank]||positions['2'];
    const size=rank==='10'?27:(rank>='7'?31:35);
    marks=pts.map(function(p){
      const turn=p[1]>140?180:0;
      return suitShape(suit,p[0],p[1],size,color,turn);
    }).join('');
  }
  return '<svg class="card-art" viewBox="0 0 200 280" role="img" aria-label="'+rank+' de '+suit+'" xmlns="http://www.w3.org/2000/svg">'+
    cardFrame(rank,suit,color)+marks+'</svg>';
}

function courtHalf(rank,suit,color){
  const gold='#bd9b55',skin='#e7bf91',hair='#4b3024',robe=rank==='Q'?'#7d2d43':(rank==='K'?'#254a3b':'#29466a');
  let headwear='';
  if(rank==='K'){
    headwear='<path d="M73 53 L68 27 L86 39 L100 14 L114 39 L132 27 L127 53 Z" fill="'+gold+'" stroke="#6b512d" stroke-width="2"/>'+
      '<path d="M76 48 H124" stroke="#fff0b6" stroke-width="3"/>'+
      '<circle cx="100" cy="24" r="4" fill="#9c3340"/><circle cx="82" cy="36" r="3" fill="#285e83"/><circle cx="118" cy="36" r="3" fill="#285e83"/>';
  }else if(rank==='Q'){
    headwear='<path d="M74 52 Q70 24 88 33 Q100 8 112 33 Q130 24 126 52 Z" fill="'+gold+'" stroke="#6b512d" stroke-width="2"/>'+
      '<path d="M78 48 Q100 38 122 48" fill="none" stroke="#fff0b6" stroke-width="3"/>'+
      '<circle cx="100" cy="23" r="5" fill="#9c3340"/><circle cx="83" cy="35" r="3" fill="#285e83"/><circle cx="117" cy="35" r="3" fill="#285e83"/>';
  }else{
    headwear='<path d="M81 48 Q65 22 83 11 Q91 25 101 7 Q117 20 119 10 Q134 30 119 50 Z" fill="#d8d4bd" stroke="'+color+'" stroke-width="2"/>'+
      '<path d="M76 48 Q100 39 124 48 L121 56 H79 Z" fill="'+gold+'" stroke="#6b512d" stroke-width="2"/>'+
      '<circle cx="100" cy="45" r="4" fill="#9c3340"/>';
  }
  const beard=rank==='K'
    ?'<path d="M80 84 Q100 111 120 84 L116 105 Q100 125 84 105 Z" fill="'+hair+'" stroke="#2b1b16" stroke-width="1.5"/><path d="M91 99 Q100 107 109 99" fill="none" stroke="#d5b08d" stroke-width="2"/>'
    :'';
  return '<g stroke-linejoin="round" stroke-linecap="round">'+
    '<path d="M28 137 Q39 105 69 104 L82 112 H118 L131 104 Q161 105 172 137 Z" fill="'+robe+'" stroke="'+color+'" stroke-width="2"/>'+
    '<path d="M70 107 L100 135 L130 107 L119 138 H81 Z" fill="#f1e7ce" stroke="'+gold+'" stroke-width="1.6"/>'+
    '<path d="M80 119 L100 135 L120 119 L113 138 H87 Z" fill="'+color+'" opacity=".92"/>'+
    '<path d="M70 105 Q57 81 69 57 Q75 42 100 42 Q125 42 131 57 Q143 81 130 105 Q120 119 100 122 Q80 119 70 105 Z" fill="'+hair+'" stroke="#2b1b16" stroke-width="2"/>'+
    '<ellipse cx="100" cy="78" rx="21" ry="27" fill="'+skin+'" stroke="#916d51" stroke-width="1.5"/>'+
    '<path d="M79 73 Q80 48 100 48 Q122 48 121 73 Q112 62 105 61 Q94 68 85 62 Z" fill="'+hair+'"/>'+
    '<path d="M88 77 Q93 73 97 77 M103 77 Q108 73 112 77" fill="none" stroke="#4b3024" stroke-width="2"/>'+
    '<circle cx="93" cy="80" r="1.7" fill="#29231e"/><circle cx="107" cy="80" r="1.7" fill="#29231e"/>'+
    '<path d="M100 81 L97 91 L102 92 M93 99 Q100 103 107 99" fill="none" stroke="#916d51" stroke-width="1.5"/>'+
    beard+
    headwear+
    '<path d="M70 108 Q59 115 48 133 M130 108 Q141 115 152 133" fill="none" stroke="'+gold+'" stroke-width="4"/>'+
    '<path d="M85 117 L100 133 L115 117" fill="none" stroke="#fff0b6" stroke-width="2"/>'+
    '<circle cx="100" cy="125" r="8" fill="'+gold+'" stroke="#765a2f" stroke-width="1.5"/>'+
    suitShape(suit,100,125,12,'#fff4dc',0)+
    '<path d="M39 135 Q54 126 67 136 M161 135 Q146 126 133 136" fill="none" stroke="#d5bd83" stroke-width="2"/>'+
    '<path d="M55 114 L62 105 M145 114 L138 105" stroke="#fff0b6" stroke-width="2"/>'+
    '<path d="M75 53 Q65 75 73 97 M125 53 Q135 75 127 97" fill="none" stroke="'+gold+'" stroke-width="1.5"/>'+
    '<circle cx="76" cy="95" r="2.5" fill="'+gold+'"/><circle cx="124" cy="95" r="2.5" fill="'+gold+'"/>'+
    '</g>';
}

function courtCard(rank,suit,color){
  const portrait=courtHalf(rank,suit,color);
  const ornament='<path d="M100 16 L104 23 L112 25 L104 28 L100 36 L96 28 L88 25 L96 23 Z" fill="#c2a265"/>'+
    '<path d="M100 244 L104 251 L112 253 L104 256 L100 264 L96 256 L88 253 L96 251 Z" fill="#c2a265"/>';
  return '<svg class="card-art court-art" viewBox="0 0 200 280" role="img" aria-label="'+rank+' de '+suit+'" xmlns="http://www.w3.org/2000/svg">'+
    cardFrame(rank,suit,color)+
    '<rect x="25" y="14" width="150" height="252" rx="6" fill="none" stroke="#c6b78f" stroke-width="1"/>'+
    ornament+
    '<g>'+portrait+'</g>'+
    '<g transform="translate(0 280) scale(1 -1)">'+portrait+'</g>'+
    '<path d="M22 140 H178" stroke="#b6a37a" stroke-width="1" opacity=".7"/>'+
    '<circle cx="22" cy="140" r="3" fill="#b6a37a"/><circle cx="178" cy="140" r="3" fill="#b6a37a"/>'+
    '</svg>';
}

function cardMarkup(card){
  const rank=String(card.rank);
  const suit=String(card.suit);
  const color=card.color==='red'?'#b5263b':'#202b29';
  const red=card.color==='red'?' red':'';
  const artwork=(rank==='J'||rank==='Q'||rank==='K')
    ?courtCard(rank,suit,color)
    :pipCard(rank,suit,color);
  return '<div class="inner">'+
    '<div class="face back"><div class="back-pattern"><i class="back-mark"></i></div></div>'+
    '<div class="face front'+red+'">'+artwork+'</div></div>';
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
  for(let slot=0;slot<16;slot++){
    const el=document.createElement('button');
    el.type='button';
    el.className='playing-card';
    el.dataset.slot=String(slot);
    el.setAttribute('aria-label','Carta');
    el.style.setProperty('--tilt',(Math.random()*8-4).toFixed(2)+'deg');
    el.innerHTML=cardMarkup({rank:'A',suit:'♠',color:'black'});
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
  if(busy||picks.length>=4)return;
  busy=true;
  let el=spread.querySelector('[data-slot="'+slot+'"]');
  try{
    if(!el||el.disabled){busy=false;return;}
    el.disabled=true;
    const data=await postJSON('/api/choose',{slot:slot});
    const card=data.card;
    picks.push(card);
    el.innerHTML=cardMarkup(card);
    void el.offsetWidth;
    requestAnimationFrame(function(){
      el.classList.add('revealed');
    });
    el.setAttribute('aria-label',String(card.rank)+' '+String(card.suit));
    if(picks.length===4){
      spread.querySelectorAll('.playing-card').forEach(function(otherCard){
        otherCard.disabled=true;
      });
    }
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

    if slot < 0 or slot >= 16:
        return json_response({"ok": False, "error": "Carta inválida."}, state, 400)
    if len(state["picks"]) >= 4:
        return json_response({"ok": False, "error": "Esta sequência já foi concluída."}, state, 409)
    if any(item["slot"] == slot for item in state["picks"]):
        return json_response({"ok": False, "error": "Você já escolheu essa carta."}, state, 409)

    excluded = [item["rank"] + item["suit"] for item in state["picks"]]
    is_fourth_choice = len(state["picks"]) == 3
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

    if len(state["picks"]) == 4 and not state["round_forced"]:
        state["completed_attempts"] += 1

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