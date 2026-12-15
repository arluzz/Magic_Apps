# -*- coding: utf-8 -*-
"""
A Quarta Carta - Force | versão Flask
Compatível com Python 3.9.6

Instalação: python -m pip install flask
Execução:   python QuartaCarta_Flask.py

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
    <meta name="theme-color" content="#07130f">
    <title>A Quarta Carta · Force</title>
    <style>
        :root {
            color-scheme: dark;
            --bg: #07130f;
            --panel: rgba(10, 29, 22, .82);
            --line: rgba(210, 238, 221, .13);
            --muted: #9bb4a5;
            --white: #f4f7f3;
            --green: #a8e5bd;
            --green-dark: #174b35;
            --red: #d84c5c;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            min-height: 100vh;
            color: var(--white);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
            background:
                radial-gradient(ellipse at 50% -15%, rgba(47, 112, 75, .26), transparent 47%),
                radial-gradient(ellipse at 50% 110%, rgba(20, 73, 48, .25), transparent 52%),
                var(--bg);
            overflow-x: hidden;
        }
        .page { width: min(1120px, 100%); margin: 0 auto; padding: 32px 22px 40px; }
        header { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 28px; }
        .brand { display: flex; align-items: center; gap: 12px; }
        .brand-mark {
            display: grid; place-items: center; width: 42px; height: 42px;
            border: 1px solid rgba(168,229,189,.35); border-radius: 13px;
            color: var(--green); background: rgba(35, 95, 62, .23);
            font-family: Georgia, serif; font-size: 25px;
            box-shadow: 0 8px 28px rgba(0,0,0,.2);
        }
        .brand-name { font-size: 13px; font-weight: 750; letter-spacing: .15em; text-transform: uppercase; }
        .brand-sub { margin-top: 3px; color: var(--muted); font-size: 11px; letter-spacing: .08em; }
        .status-pill {
            display: inline-flex; align-items: center; gap: 8px; padding: 8px 11px;
            border: 1px solid var(--line); border-radius: 99px; color: #bdd2c4;
            background: rgba(255,255,255,.025); font-size: 11px; letter-spacing: .04em;
        }
        .status-dot { width: 6px; height: 6px; border-radius: 50%; background: #8bd9a6; box-shadow: 0 0 12px #8bd9a6; }
        .intro { text-align: center; margin: 34px auto 24px; }
        .eyebrow { color: var(--green); font-size: 10px; font-weight: 750; letter-spacing: .24em; text-transform: uppercase; }
        h1 { margin: 12px 0 9px; font-family: Georgia, "Times New Roman", serif; font-size: clamp(35px, 5vw, 54px); font-weight: 500; letter-spacing: -.035em; }
        .intro p { margin: 0; color: var(--muted); font-size: 14px; line-height: 1.6; }
        .table-wrap {
            position: relative; margin: 28px auto 0; padding: 28px 20px 25px;
            border: 1px solid rgba(180, 220, 194, .15); border-radius: 28px;
            background:
                radial-gradient(ellipse at 50% 42%, rgba(42, 105, 67, .42), transparent 70%),
                linear-gradient(145deg, rgba(23, 70, 47, .84), rgba(8, 37, 26, .94));
            box-shadow: inset 0 1px rgba(255,255,255,.055), 0 25px 80px rgba(0,0,0,.28);
            overflow: hidden;
        }
        .table-wrap:before, .table-wrap:after {
            content: ""; position: absolute; inset: 12px; border: 1px solid rgba(210,238,221,.055);
            border-radius: 19px; pointer-events: none;
        }
        .table-wrap:after { inset: 18px; border-color: rgba(210,238,221,.025); }
        .table-caption { position: relative; z-index: 1; display: flex; justify-content: space-between; gap: 12px; margin: 0 8px 20px; color: rgba(220,239,226,.62); font-size: 10px; letter-spacing: .14em; text-transform: uppercase; }
        .table-caption span:last-child { color: rgba(220,239,226,.4); }
        .spread {
            position: relative; z-index: 1; display: grid;
            grid-template-columns: repeat(4, minmax(62px, 88px));
            justify-content: center; align-items: center; gap: 19px 24px;
            min-height: 310px; padding: 8px 4px 20px;
            touch-action: pan-y;
        }
        .playing-card { width: 100%; aspect-ratio: 5 / 7; perspective: 900px; cursor: pointer; position: relative; outline: none; }
        .playing-card:focus-visible { filter: drop-shadow(0 0 9px rgba(168,229,189,.8)); }
        .playing-card .inner {
            position: absolute; inset: 0; transform-style: preserve-3d;
            transition: transform .55s cubic-bezier(.2,.75,.22,1);
            transform: rotateY(0deg); border-radius: 10px;
        }
        .playing-card.revealed .inner { transform: rotateY(180deg); }
        .face {
            position: absolute; inset: 0; overflow: hidden; border-radius: 10px;
            backface-visibility: hidden; -webkit-backface-visibility: hidden;
            box-shadow: 0 7px 15px rgba(0,0,0,.24), 0 1px 2px rgba(0,0,0,.35);
        }
        .back {
            border: 1px solid rgba(255,255,255,.75);
            background:
                repeating-linear-gradient(45deg, transparent 0 5px, rgba(255,255,255,.06) 5px 6px),
                repeating-linear-gradient(-45deg, transparent 0 5px, rgba(255,255,255,.05) 5px 6px),
                linear-gradient(145deg, #e7e9df, #c9d2c9);
            padding: 5px;
        }
        .back-pattern {
            display: grid; place-items: center; width: 100%; height: 100%; border-radius: 6px;
            border: 2px solid #234d3b; outline: 1px solid rgba(35,77,59,.55); outline-offset: -5px;
            background:
                repeating-linear-gradient(45deg, rgba(31,82,58,.95) 0 4px, rgba(44,105,72,.95) 4px 7px),
                #24583e;
            color: rgba(241,250,241,.9); font-family: Georgia,serif; font-size: 23px;
            text-shadow: 0 1px 2px rgba(0,0,0,.35);
        }
        .front {
            transform: rotateY(180deg); padding: 7px; color: #18231d;
            border: 1px solid #e7e8df; background: linear-gradient(145deg, #fffefa, #eeefe7);
        }
        .front.red { color: #c7354a; }
        .corner { position: absolute; top: 5px; left: 6px; display: flex; flex-direction: column; align-items: center; font-family: Georgia,serif; font-weight: 700; font-size: 15px; line-height: 1.02; }
        .corner.bottom { top: auto; left: auto; bottom: 5px; right: 6px; transform: rotate(180deg); }
        .corner .suit-small { font-size: 12px; }
        .center-suit { position: absolute; inset: 0; display: grid; place-items: center; font-family: Georgia,serif; font-size: clamp(29px, 4vw, 42px); }
        .center-rank { position: absolute; bottom: 7px; left: 0; right: 0; text-align: center; color: rgba(24,35,29,.42); font-size: 8px; font-weight: 800; letter-spacing: .12em; }
        .playing-card:hover:not(.revealed) { z-index: 4; }
        .playing-card:hover:not(.revealed) .inner { transform: translateY(-7px) rotateY(0) rotateZ(0deg); }
        .playing-card.revealed { cursor: default; }
        .playing-card.revealed .inner { filter: drop-shadow(0 10px 15px rgba(0,0,0,.18)); }
        .playing-card.revealed .front { box-shadow: 0 12px 23px rgba(0,0,0,.32); }
        .progress-row { position: relative; z-index: 1; display: flex; align-items: center; justify-content: center; gap: 9px; margin: 13px 0 0; }
        .progress-step { width: 27px; height: 3px; border-radius: 9px; background: rgba(221,239,226,.18); transition: background .2s, box-shadow .2s; }
        .progress-step.done { background: var(--green); box-shadow: 0 0 10px rgba(168,229,189,.4); }
        .result-area { min-height: 75px; display: grid; place-items: center; text-align: center; margin-top: 20px; }
        .result-title { color: #e8f3eb; font-family: Georgia,serif; font-size: 20px; }
        .result-sub { margin-top: 5px; color: #a8c0b1; font-size: 12px; }
        .result-note { color: #a8c0b1; font-size: 12px; }
        .actions { display: flex; justify-content: center; gap: 10px; margin-top: 4px; }
        button { font: inherit; }
        .btn {
            display: inline-flex; align-items: center; justify-content: center; gap: 8px;
            min-height: 42px; padding: 0 17px; border: 1px solid rgba(190,230,204,.24);
            border-radius: 12px; color: #eaf4ed; background: rgba(255,255,255,.045);
            cursor: pointer; font-size: 12px; font-weight: 650; transition: .2s ease;
        }
        .btn:hover { border-color: rgba(190,230,204,.48); background: rgba(255,255,255,.085); transform: translateY(-1px); }
        .btn.primary { color: #092015; border-color: #a8e5bd; background: #a8e5bd; box-shadow: 0 8px 22px rgba(92,177,122,.16); }
        .btn.primary:hover { background: #c0f0ce; }
        .btn[hidden] { display: none; }
        .footnote { margin: 24px auto 0; text-align: center; color: rgba(177,202,185,.42); font-size: 10px; letter-spacing: .04em; }
        .toast {
            position: fixed; z-index: 20; left: 50%; bottom: 25px; transform: translate(-50%, 15px);
            opacity: 0; pointer-events: none; padding: 11px 15px; border-radius: 11px;
            border: 1px solid rgba(210,238,221,.16); background: #10251b; color: #e8f3eb;
            box-shadow: 0 12px 35px rgba(0,0,0,.35); font-size: 12px; transition: .22s ease;
        }
        .toast.show { opacity: 1; transform: translate(-50%, 0); }
        .modal-backdrop { position: fixed; z-index: 30; inset: 0; display: grid; place-items: center; padding: 18px; background: rgba(0,0,0,.66); backdrop-filter: blur(9px); }
        .modal-backdrop[hidden] { display: none; }
        .modal {
            width: min(420px, 100%); padding: 25px; border: 1px solid rgba(191,226,203,.18);
            border-radius: 20px; background: linear-gradient(150deg, #142b20, #0b1c14);
            box-shadow: 0 25px 90px rgba(0,0,0,.5);
        }
        .modal-kicker { color: var(--green); font-size: 9px; font-weight: 800; letter-spacing: .2em; text-transform: uppercase; }
        .modal h2 { margin: 9px 0 7px; font-family: Georgia,serif; font-size: 27px; font-weight: 500; }
        .modal p { margin: 0; color: #a8c0b1; font-size: 12px; line-height: 1.6; }
        .field { margin: 22px 0 18px; }
        .field label { display: block; margin-bottom: 9px; color: #dcebe0; font-size: 11px; font-weight: 700; }
        .field input { width: 100%; height: 45px; padding: 0 13px; outline: none; color: white; border: 1px solid rgba(190,230,204,.2); border-radius: 10px; background: rgba(0,0,0,.22); font: inherit; font-size: 14px; }
        .field input:focus { border-color: rgba(168,229,189,.7); box-shadow: 0 0 0 3px rgba(168,229,189,.08); }
        .field small { display: block; margin-top: 8px; color: #839f8e; font-size: 10px; }
        .modal-actions { display: flex; justify-content: flex-end; gap: 8px; }
        @media (max-width: 560px) {
            .page { padding: 23px 12px 28px; }
            header { margin-bottom: 12px; }
            .status-pill { font-size: 9px; padding: 7px 9px; }
            .intro { margin: 29px auto 19px; }
            .table-wrap { padding: 22px 8px 18px; border-radius: 21px; }
            .table-caption { margin: 0 10px 15px; font-size: 8px; }
            .spread { grid-template-columns: repeat(4, minmax(50px, 67px)); gap: 15px 12px; min-height: 260px; padding: 4px 1px 14px; }
            .face { border-radius: 8px; }
            .playing-card .inner { border-radius: 8px; }
            .front { padding: 5px; }
            .corner { top: 4px; left: 5px; font-size: 12px; }
            .corner .suit-small { font-size: 10px; }
            .corner.bottom { top: auto; left: auto; bottom: 4px; right: 5px; }
            .center-suit { font-size: 30px; }
            .center-rank { font-size: 6px; bottom: 5px; }
        }
        @media (prefers-reduced-motion: reduce) { *, *:before, *:after { transition-duration: .01ms !important; animation-duration: .01ms !important; } }
    </style>
</head>
<body>
<div class="page">
    <header>
        <div class="brand">
            <div class="brand-mark">Q</div>
            <div><div class="brand-name">Quarta Carta</div><div class="brand-sub">CARD EXPERIENCE · FORCE</div></div>
        </div>
        <div class="status-pill"><span class="status-dot"></span> DECK READY</div>
    </header>

    <section class="intro">
        <div class="eyebrow">A experiência começa aqui</div>
        <h1>Escolha suas cartas.</h1>
        <p>Toque em quatro cartas diferentes para revelar sua sequência.</p>
    </section>

    <main class="table-wrap" id="tableArea">
        <div class="table-caption"><span>Baralho embaralhado</span><span>Escolha 4 cartas</span></div>
        <div class="spread" id="spread" aria-label="Cartas espalhadas"></div>
        <div class="progress-row" id="progress" aria-label="Progresso da escolha">
            <span class="progress-step"></span><span class="progress-step"></span>
            <span class="progress-step"></span><span class="progress-step"></span>
        </div>
        <div class="result-area" id="resultArea" aria-live="polite">
            <div><div class="result-title" id="resultTitle">Sua sequência está pronta.</div><div class="result-sub" id="resultSub">Escolha a primeira carta para começar.</div></div>
        </div>
        <div class="actions"><button class="btn primary" id="nextButton" hidden>Nova tentativa <span aria-hidden="true">↻</span></button></div>
    </main>

    <div class="footnote">Uma experiência de cartas no navegador.</div>
</div>

<div class="toast" id="toast" role="status"></div>

<div class="modal-backdrop" id="settingsModal" hidden>
    <section class="modal" role="dialog" aria-modal="true" aria-labelledby="settingsTitle">
        <div class="modal-kicker">Painel de configuração</div>
        <h2 id="settingsTitle">Configurações</h2>
        <p>Defina quantas tentativas completas serão aleatórias antes da sequência especial.</p>
        <div class="field">
            <label for="randomAttempts">Tentativas aleatórias antes de forçar</label>
            <input id="randomAttempts" type="number" min="0" max="999" step="1" value="{{ state.random_attempts }}">
            <small>0 = a primeira tentativa já pode ter a carta especial na quarta escolha.</small>
        </div>
        <div class="modal-actions">
            <button class="btn" id="cancelSettings">Cancelar</button>
            <button class="btn primary" id="saveSettings">Salvar configuração</button>
        </div>
    </section>
</div>

<script>
    const INITIAL_PICKS = {{ state.picks|tojson }};
    const INITIAL_STATE = {
        randomAttempts: {{ state.random_attempts|int }},
        completedAttempts: {{ state.completed_attempts|int }},
        forcedUntil: {{ state.forced_until|int }}
    };
    const CARD_COUNT = 16;
    const spread = document.getElementById('spread');
    const progress = document.getElementById('progress');
    const resultTitle = document.getElementById('resultTitle');
    const resultSub = document.getElementById('resultSub');
    const nextButton = document.getElementById('nextButton');
    const modal = document.getElementById('settingsModal');
    const attemptsInput = document.getElementById('randomAttempts');
    const toast = document.getElementById('toast');

    let picks = Array.isArray(INITIAL_PICKS) ? [...INITIAL_PICKS] : [];
    let busy = false;
    let rightSwipes = 0;
    let suppressClick = false;
    let pointerStart = null;
    let toastTimer = null;

    function cardMarkup(card) {
        const colorClass = card.color === 'red' ? 'red' : '';
        return `
            <div class="inner">
                <div class="face back"><div class="back-pattern">✦</div></div>
                <div class="face front ${colorClass}">
                    <div class="corner"><span>${card.rank}</span><span class="suit-small">${card.suit}</span></div>
                    <div class="center-suit">${card.suit}</div>
                    <div class="center-rank">${card.rank} DE ${String(card.suit_name || '').toUpperCase()}</div>
                    <div class="corner bottom"><span>${card.rank}</span><span class="suit-small">${card.suit}</span></div>
                </div>
            </div>`;
    }

    function createBoard() {
        spread.innerHTML = '';
        for (let slot = 0; slot < CARD_COUNT; slot++) {
            const card = document.createElement('button');
            card.type = 'button';
            card.className = 'playing-card';
            card.dataset.slot = String(slot);
            card.setAttribute('aria-label', `Carta ${slot + 1}, ainda virada para baixo`);
            const rotation = (Math.random() * 10 - 5).toFixed(2);
            const dx = (Math.random() * 10 - 5).toFixed(1);
            const dy = (Math.random() * 10 - 5).toFixed(1);
            card.style.setProperty('--rot', `${rotation}deg`);
            card.style.setProperty('--dx', `${dx}px`);
            card.style.setProperty('--dy', `${dy}px`);
            card.style.transform = `translate(${dx}px, ${dy}px) rotate(${rotation}deg)`;
            card.innerHTML = cardMarkup({rank: 'A', suit: '♠', suit_name: 'Espadas', color: 'black'});
            card.addEventListener('click', () => chooseCard(slot));
            spread.appendChild(card);
        }
        restorePicks();
        updateProgress();
    }

    function restorePicks() {
        picks.forEach(item => {
            const cardElement = spread.querySelector(`[data-slot="${item.slot}"]`);
            if (!cardElement) return;
            cardElement.innerHTML = cardMarkup(item);
            cardElement.classList.add('revealed');
            cardElement.disabled = true;
            cardElement.setAttribute('aria-label', `${item.rank} de ${item.suit_name}`);
        });
        if (picks.length >= 4) showRoundComplete();
        else if (picks.length > 0) {
            resultTitle.textContent = `${picks.length} de 4 cartas reveladas`;
            resultSub.textContent = 'Continue escolhendo cartas diferentes.';
        }
    }

    function updateProgress() {
        [...progress.children].forEach((step, index) => step.classList.toggle('done', index < picks.length));
    }

    function notify(message) {
        toast.textContent = message;
        toast.classList.add('show');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('show'), 2400);
    }

    async function postJSON(url, body) {
        const response = await fetch(url, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            credentials: 'same-origin',
            body: JSON.stringify(body || {})
        });
        const data = await response.json();
        if (!response.ok || !data.ok) throw new Error(data.error || 'Não foi possível concluir a ação.');
        return data;
    }

    async function chooseCard(slot) {
        if (busy || picks.length >= 4) return;
        if (picks.some(item => item.slot === slot)) return;
        const cardElement = spread.querySelector(`[data-slot="${slot}"]`);
        if (!cardElement || cardElement.disabled) return;

        busy = true;
        cardElement.disabled = true;
        try {
            const data = await postJSON('/api/choose', {slot});
            const item = data.card;
            picks.push(item);
            cardElement.innerHTML = cardMarkup(item);
            cardElement.classList.add('revealed');
            cardElement.setAttribute('aria-label', `${item.rank} de ${item.suit_name}`);
            updateProgress();

            if (picks.length < 4) {
                resultTitle.textContent = `${picks.length} de 4 cartas reveladas`;
                resultSub.textContent = 'Escolha mais uma carta.';
            } else {
                showRoundComplete();
                if (data.forced) notify('Sequência especial concluída.');
            }
        } catch (error) {
            cardElement.disabled = false;
            notify(error.message);
        } finally {
            busy = false;
        }
    }

    function showRoundComplete() {
        const special = picks.length === 4 && picks[3].forced;
        resultTitle.textContent = 'Sequência concluída.';
        resultSub.textContent = special ? 'Quatro cartas reveladas.' : 'As quatro cartas foram reveladas.';
        nextButton.hidden = false;
        [...spread.querySelectorAll('.playing-card')].forEach(el => { if (!el.classList.contains('revealed')) el.disabled = true; });
    }

    nextButton.addEventListener('click', async () => {
        if (busy) return;
        busy = true;
        nextButton.disabled = true;
        try {
            await postJSON('/api/new-round', {});
            picks = [];
            createBoard();
            resultTitle.textContent = 'Sua sequência está pronta.';
            resultSub.textContent = 'Escolha a primeira carta para começar.';
            nextButton.hidden = true;
        } catch (error) {
            notify(error.message);
        } finally {
            nextButton.disabled = false;
            busy = false;
        }
    });

    function openSettings() {
        attemptsInput.value = String(INITIAL_STATE.randomAttempts);
        modal.hidden = false;
        setTimeout(() => attemptsInput.focus(), 30);
    }
    function closeSettings() { modal.hidden = true; }
    document.getElementById('cancelSettings').addEventListener('click', closeSettings);
    modal.addEventListener('click', event => { if (event.target === modal) closeSettings(); });
    document.addEventListener('keydown', event => { if (event.key === 'Escape' && !modal.hidden) closeSettings(); });

    document.getElementById('saveSettings').addEventListener('click', async () => {
        const amount = Number.parseInt(attemptsInput.value, 10);
        if (!Number.isInteger(amount) || amount < 0 || amount > 999) {
            notify('Digite um número entre 0 e 999.');
            return;
        }
        const button = document.getElementById('saveSettings');
        button.disabled = true;
        try {
            const data = await postJSON('/api/settings', {random_attempts: amount});
            INITIAL_STATE.randomAttempts = data.random_attempts;
            INITIAL_STATE.completedAttempts = 0;
            picks = [];
            createBoard();
            resultTitle.textContent = 'Configuração salva.';
            resultSub.textContent = 'A próxima sequência começará com cartas aleatórias.';
            nextButton.hidden = true;
            closeSettings();
            notify('Configurações atualizadas.');
        } catch (error) {
            notify(error.message);
        } finally {
            button.disabled = false;
        }
    });

    // Quatro gestos horizontais para a direita em cima da área das cartas abrem as configs.
    spread.addEventListener('pointerdown', event => {
        if (event.pointerType === 'mouse' && event.button !== 0) return;
        if (!event.target.closest('.playing-card')) return;
        pointerStart = {x: event.clientX, y: event.clientY};
    });
    spread.addEventListener('pointerup', event => {
        if (!pointerStart) return;
        const dx = event.clientX - pointerStart.x;
        const dy = event.clientY - pointerStart.y;
        pointerStart = null;
        if (dx > 55 && Math.abs(dy) < 85) {
            suppressClick = true;
            rightSwipes += 1;
            if (rightSwipes >= 4) {
                rightSwipes = 0;
                openSettings();
            }
            setTimeout(() => { suppressClick = false; }, 100);
        }
    });
    spread.addEventListener('pointercancel', () => { pointerStart = null; });
    spread.addEventListener('click', event => {
        if (suppressClick) {
            event.stopPropagation();
            event.preventDefault();
        }
    }, true);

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