# -*- coding: utf-8 -*-

import hmac
import json
import os
import struct
import zlib
from functools import lru_cache
from html import escape

from flask import Flask, Response, jsonify, request

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, "config.json")
ADMIN_KEY = os.environ.get("ADMIN_KEY", "1234")

DEFAULT_CONFIG = {
    "forced_movie": "Shrek",
    "digits": 2,  # 1 ou 2
    "auto_scroll": False,  # rolar sozinho até o filme forçado
    "password_force": False,  # exigir entrada numérica na tela de bloqueio
    "note_type": "movies",  # movies, cards ou force
    # Ordem de numeração: 1 = primeiro da lista, 2 = segundo...
    "numbered": ["youtube", "spotify", "tiktok", "settings", "brave",
                 "chatgpt", "telegramx", "instagram", "whatsapp", "phone"],
    # Layout das abas (a última aba tem o Bloco de notas)
    "pages": [
        ["playstore", "youtube", "spotify", "tiktok", "files", "settings", "brave", "chatgpt", "pinterest"],
        ["telegramx", "claude", "instagram", "whatsapp", "maps", "gmail", "drive", "calendar", "chrome", "phone"],
        ["notes", "stopwatch"],
    ],
    "movies": [
        "Titanic", "Avatar", "Vingadores: Ultimato", "O Rei Leão", "Matrix",
        "Forrest Gump", "Gladiador", "Homem-Aranha",
        "Batman: O Cavaleiro das Trevas", "O Poderoso Chefão", "Pulp Fiction",
        "Clube da Luta", "Jurassic Park", "De Volta para o Futuro",
        "Star Wars", "Indiana Jones", "O Senhor dos Anéis", "Harry Potter",
        "Piratas do Caribe", "Toy Story", "Procurando Nemo", "Os Incríveis",
        "Up: Altas Aventuras", "Divertida Mente", "Frozen", "Moana", "Encanto",
        "Carros", "Ratatouille", "WALL-E", "Monstros S.A.", "Madagascar",
        "Kung Fu Panda", "Como Treinar o seu Dragão", "A Era do Gelo",
        "Meu Malvado Favorito", "Aladdin", "A Bela e a Fera",
        "A Pequena Sereia", "Mulan", "Tarzan", "Pocahontas", "Coringa",
        "Interestelar", "A Origem", "O Show de Truman", "Cidade de Deus",
        "Tropa de Elite", "Central do Brasil", "O Auto da Compadecida",
        "Ainda Estou Aqui", "Parasita", "Oppenheimer", "Barbie",
        "Top Gun: Maverick", "Velozes e Furiosos", "Missão: Impossível",
        "John Wick", "Duro de Matar", "Rambo", "Rocky",
        "O Exterminador do Futuro", "Alien", "Predador", "Blade Runner",
        "Mad Max: Estrada da Fúria", "Esqueceram de Mim",
        "Todo Mundo em Pânico", "As Branquelas", "Gente Grande",
        "Débi & Lóide", "O Máskara", "Todo Poderoso", "Click",
        "Querido John", "Diário de uma Paixão", "A Culpa É das Estrelas",
        "Dirty Dancing", "Ghost", "Uma Linda Mulher", "O Diabo Veste Prada",
        "Meninas Malvadas", "Mamma Mia!", "La La Land", "Bohemian Rhapsody",
        "O Rei do Show", "Um Sonho de Liberdade", "A Lista de Schindler",
        "O Resgate do Soldado Ryan", "Cães de Aluguel", "Django Livre",
        "Bastardos Inglórios", "Kill Bill", "O Silêncio dos Inocentes",
        "Seven", "Ilha do Medo", "O Iluminado", "It: A Coisa",
        "Invocação do Mal", "Pânico", "Tubarão", "Os Goonies", "E.T.",
        "Gravidade", "Perdido em Marte", "Duna", "O Lobo de Wall Street",
        "Whiplash", "Cisne Negro", "Ford vs Ferrari", "Que Horas Ela Volta?",
    ],
}


def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                cfg.update(json.load(f))
        except (ValueError, OSError):
            pass
    if cfg.get("note_type") not in ("movies", "cards", "force"):
        cfg["note_type"] = "movies"
    return cfg


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- PWA ----
@lru_cache(maxsize=4)
def make_icon(size):
    """Ícone PNG gerado só com a biblioteca padrão (sem Pillow)."""
    c = size / 2.0
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            t = (x * 0.55 + y * 0.45) / size
            r = 12 + 230 * t ** 2.2
            g = 10 + 90 * t ** 2.8
            b = 10 + 30 * t ** 3
            d = (((x - c) ** 2 + (y - c) ** 2) ** 0.5) / size
            ring = max(0.0, min(1.0, (0.03 - abs(d - 0.2)) / 0.006))
            dot = max(0.0, min(1.0, (0.07 - d) / 0.006))
            a = max(ring, dot)
            raw += bytes((int(r + (245 - r) * a), int(g + (245 - g) * a),
                          int(b + (245 - b) * a)))

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
            chunk(b"IEND", b""))


@app.route("/icon-<int:size>.png")
def icon(size):
    return Response(make_icon(192 if size < 300 else 512), mimetype="image/png")


@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": "Digital Force Bag", "short_name": "DFB", "start_url": "/",
        "display": "standalone", "orientation": "portrait",
        "background_color": "#0b0908", "theme_color": "#0b0908",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png",
             "purpose": "any maskable"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png",
             "purpose": "any maskable"},
        ],
    })


SW_JS = r"""
const CACHE_NAME = 'dfb-v110-dark-notes-keyboard-fix';
const NOTES_LOGO_URL = 'https://play-lh.googleusercontent.com/VUmyYmxyoYYx8UFXOre1d-9__jMcf66yVKUInCw2Mfj2JJ9H_urA92Ga57Tu6J9ikCBG1kFlNX1vmo2HNOwUWg';
const SETTINGS_ICON_URL = 'https://user.uploads.dev/file/aa159e4552c7eedf02632aeb193cd81c.png';
const FILES_ICON_URL = 'https://user.uploads.dev/file/3649ea191a08df63364bd36607ac7672.png';
const MERCADO_PAGO_ICON_URL = 'https://eu-images.contentstack.com/v3/assets/blt7dacf616844cf077/blt05344ad284ee955c/68387c29ad26d4654d83ba32/Mercado_Pago_1280.jpg';
const REMOTE_ASSET_URLS = [NOTES_LOGO_URL, SETTINGS_ICON_URL, FILES_ICON_URL, MERCADO_PAGO_ICON_URL];
const CORE_URLS = ['/', '/manifest.json', '/icon-192.png', '/icon-512.png', '/api/config'];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    // The app shell is required for installation; optional data/icons are best effort.
    await cache.add('/');
    // Cache the Notes logo on first successful connection. Drive and Maps are inline SVGs.
    await Promise.all(REMOTE_ASSET_URLS.map(async assetUrl => {
      try {
        const assetRequest = new Request(assetUrl, {mode: 'no-cors'});
        const assetResponse = await fetch(assetRequest);
        if (assetResponse && (assetResponse.ok || assetResponse.type === 'opaque')) {
          await cache.put(assetUrl, assetResponse);
        }
      } catch (_) {}
    }));
    await Promise.all(CORE_URLS.filter(url => url !== '/').map(async url => {
      try {
        const response = await fetch(url, {cache: 'reload'});
        if (response && response.ok) await cache.put(url, response);
      } catch (_) {}
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => (key.startsWith('motorola-force-') || key.startsWith('dfb-')) && key !== CACHE_NAME)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (REMOTE_ASSET_URLS.indexOf(url.href) !== -1) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const cached = await cache.match(url.href);
      if (cached) return cached;
      try {
        const response = await fetch(request);
        if (response && (response.ok || response.type === 'opaque')) {
          await cache.put(url.href, response.clone());
        }
        return response;
      } catch (_) {
        return cached || Response.error();
      }
    })());
    return;
  }
  if (url.origin !== self.location.origin || url.pathname.startsWith('/admin') || url.pathname === '/sw.js') return;

  if (request.mode === 'navigate' || url.pathname === '/') {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      try {
        const response = await fetch(request);
        if (response && response.ok) await cache.put('/', response.clone());
        return response;
      } catch (_) {
        return (await cache.match('/')) || Response.error();
      }
    })());
    return;
  }

  if (url.pathname === '/api/config') {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      try {
        const response = await fetch(request);
        if (response && response.ok) await cache.put('/api/config', response.clone());
        return response;
      } catch (_) {
        return (await cache.match('/api/config')) || new Response('{}', {
          headers: {'Content-Type': 'application/json'}
        });
      }
    })());
    return;
  }

  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    const cached = await cache.match(request);
    if (cached) return cached;
    try {
      const response = await fetch(request);
      if (response && response.ok) await cache.put(request, response.clone());
      return response;
    } catch (_) {
      return cached || Response.error();
    }
  })());
});
"""


@app.route("/sw.js")
def sw():
    resp = Response(SW_JS, mimetype="application/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["Service-Worker-Allowed"] = "/"
    return resp


@app.route("/api/config")
def api_config():
    resp = jsonify(load_config())
    resp.headers["Cache-Control"] = "no-store"
    return resp


# -------------------------------------------------------------- Admin ----
ADMIN_HTML = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin</title>
<style>body{font-family:system-ui,sans-serif;background:#111;color:#eee;max-width:520px;margin:24px auto;padding:0 16px}
input,select,textarea,button{width:100%;padding:12px;margin:6px 0 16px;border-radius:10px;border:1px solid #444;background:#1c1c1e;color:#fff;font-size:16px}
button{background:#ff6a1f;border:0;font-weight:600}label{font-size:14px;color:#aaa}.ok{color:#5ddc7a}



/* V7: refinamento de interação e superfícies nativas */
.notes-app{background:#111214!important;color:#e8e9ed!important}
.notes-toolbar{height:calc(62px + env(safe-area-inset-top));padding-left:12px;padding-right:12px;background:#111214!important;border-bottom:1px solid rgba(255,255,255,.045)!important}
.notes-toolbar-title{font-size:19px!important;font-weight:600!important;letter-spacing:-.2px}
.notes-icon-btn{width:42px;height:42px;border-radius:50%;color:#c8cbd2!important}
.notes-icon-btn:active{background:#303238!important}
.notes-scroll{padding:14px 18px calc(env(safe-area-inset-bottom) + 90px)!important}
.notes-heading{font-size:23px!important;line-height:30px!important;font-weight:600!important;margin:8px 2px 17px!important;letter-spacing:-.3px!important}
.notes-search{height:48px!important;margin-bottom:23px!important;border-radius:26px!important;background:#24262b!important;border:1px solid #303238!important;padding:0 15px!important}
.notes-search input{font-size:14px!important}
.notes-section-label{font-size:12px!important;text-transform:uppercase;letter-spacing:.65px!important;color:#969aa4!important;margin:0 4px 9px!important}
.note-card{border-radius:12px!important;padding:15px 16px 13px!important;background:#1b1d21!important;border:1px solid #2b2e35!important;box-shadow:0 1px 2px rgba(0,0,0,.22)!important}
.note-card-title{font-size:16px!important;line-height:22px!important;font-weight:600!important;margin-bottom:5px!important}
.note-card-preview{font-size:13px!important;line-height:19px!important;color:#aeb2bb!important;-webkit-line-clamp:4!important}
.note-card-meta{margin-top:11px!important;font-size:11px!important;color:#858b96!important}
.note-card-pin{margin-left:auto;color:#d5a27a;font-size:12px;font-weight:600}
.notes-fab{right:19px!important;bottom:calc(env(safe-area-inset-bottom) + 22px)!important;width:54px!important;height:54px!important;border-radius:17px!important;background:#d5a27a!important;color:#20150f!important}
.note-editor{background:#111214!important;color:#e8e9ed!important}
.editor-toolbar{height:calc(62px + env(safe-area-inset-top));padding-left:10px!important;padding-right:12px!important;background:#111214!important;border-bottom:1px solid #292c32!important}
.editor-content{padding:20px 20px calc(env(safe-area-inset-bottom) + 100px)!important;background:#111214!important}
.editor-title{font-size:24px!important;line-height:32px!important;font-weight:600!important;color:#f0f1f4!important;margin-bottom:9px!important}
.editor-meta{font-size:11px!important;color:#8f949e!important;margin-bottom:22px!important}
.editor-lines{font-size:15px!important;line-height:1.75!important;color:#d6d8de!important;min-height:55vh!important}
.editor-lines div{min-height:25px!important;line-height:25px!important}
.editor-bottom{height:calc(62px + env(safe-area-inset-bottom))!important;padding-bottom:calc(env(safe-area-inset-bottom) + 3px)!important;background:rgba(25,26,30,.98)!important;border-top:1px solid #2a2d34!important}
.editor-tool{width:46px!important;height:44px!important;border-radius:13px!important;color:#c2c6cf!important}
.editor-tool:active{background:#30333a!important}
.editor-info{font-size:10px!important;color:#858b96!important}
.editor-save{height:34px!important;padding:0 14px!important;border-radius:18px!important;background:#35281f!important;color:#e7bb97!important}
.notes-menu-layer{position:absolute;inset:0;z-index:90;background:rgba(0,0,0,.28)}
.notes-menu{position:absolute;right:12px;top:calc(env(safe-area-inset-top) + 58px);min-width:190px;padding:6px;border:1px solid #393c44;border-radius:13px;background:#25272d;box-shadow:0 12px 32px rgba(0,0,0,.42)}
.notes-menu button{display:flex;align-items:center;gap:12px;width:100%;min-height:46px;padding:0 12px;border-radius:9px;background:transparent;color:#eceef2;text-align:left;font-size:14px}
.notes-menu button:active{background:#393c44}
.notes-menu .danger{color:#ff8b80}
.note-image-picker{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}
.stopwatch-tabs{gap:0!important;justify-content:space-around!important;padding:0 12px!important}
.stopwatch-tabs button{height:100%;min-width:0;flex:1;position:relative;border:0;background:transparent;color:#969ba5;font-size:11px;font-weight:600;letter-spacing:.45px}
.stopwatch-tabs button.selected{color:#e3b18c}
.stopwatch-tabs button.selected:after{content:"";position:absolute;left:20%;right:20%;bottom:0;height:3px;border-radius:3px 3px 0 0;background:#d5a27a}
.sw-record-count{width:100%;max-width:340px;margin:0 auto 8px;color:#9297a1;font-size:11px;letter-spacing:.35px;text-transform:uppercase}
.sw-lap{gap:8px!important}
.sw-lap span:first-child{flex:1}
.sw-lap .sw-lap-type{color:#d5a27a!important;font-weight:500}
.clock-panel{flex:1;min-height:0;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#101114;padding:24px}
.clock-time{font-size:clamp(54px,16vw,78px);font-weight:300;letter-spacing:-3px;color:#f1f2f5;font-variant-numeric:tabular-nums}
.clock-date{margin-top:8px;color:#9da2ac;font-size:15px}
.alarm-panel{flex:1;min-height:0;overflow:auto;padding:22px 20px;background:#101114;color:#eceef2}
.alarm-form{display:flex;align-items:center;gap:10px;margin-bottom:20px}
.alarm-form input{min-width:0;flex:1;height:48px;padding:0 13px;border:1px solid #363941;border-radius:12px;background:#202228;color:#fff;color-scheme:dark}
.alarm-add{height:46px;padding:0 17px;border-radius:23px;background:#d5a27a;color:#21160f;font-size:13px;font-weight:600}
.alarm-row{display:flex;align-items:center;gap:12px;padding:14px 4px;border-bottom:1px solid #303238}
.alarm-row b{font-size:25px;font-weight:400;font-variant-numeric:tabular-nums}
.alarm-row small{display:block;color:#969ba5;font-size:11px;margin-top:3px}
.alarm-row input{margin-left:auto;accent-color:#d5a27a;width:18px;height:18px}




/* Ajuste de gesto: ambas as camadas ocupam exatamente a mesma área do visualizador.
   A transição fica sob controle do JavaScript para não atrasar o arrasto do dedo. */
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 position:absolute!important;inset:0!important;left:0!important;top:0!important;
 width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;
 margin:0!important;object-fit:contain!important;object-position:center!important;
 transform:translate3d(0,0,0);transition:none;
 backface-visibility:hidden!important;will-change:transform,opacity!important;
 pointer-events:none!important;
}
.photos-viewer img#photosViewerImage{z-index:1!important;opacity:1}
.photos-viewer img#photosViewerNextImage{z-index:2!important;opacity:0}
.photos-avatar:after{
 background:#34a853!important;
 border-color:#111214!important;
}


/* V58 — Override final: textos/superfícies neutros; amarelo vivo só em SVGs. */
#overlay.notes-overlay-mode .notes-app,
#overlay.notes-overlay-mode .note-editor{
 background:#000!important;
 color:#f1f1f1!important;
}
#overlay.notes-overlay-mode .notes-toolbar,
#overlay.notes-overlay-mode .editor-toolbar,
#overlay.notes-overlay-mode .editor-bottom{
 background:#050505!important;
 border-color:#242424!important;
}
#overlay.notes-overlay-mode .notes-toolbar-title,
#overlay.notes-overlay-mode .notes-heading,
#overlay.notes-overlay-mode .note-card-title,
#overlay.notes-overlay-mode .note-card-preview,
#overlay.notes-overlay-mode .note-card-meta,
#overlay.notes-overlay-mode .note-card-date,
#overlay.notes-overlay-mode .note-card-pin,
#overlay.notes-overlay-mode .editor-title,
#overlay.notes-overlay-mode .editor-meta,
#overlay.notes-overlay-mode .editor-lines,
#overlay.notes-overlay-mode .editor-info,
#overlay.notes-overlay-mode .editor-save,
#overlay.notes-overlay-mode .notes-menu button,
#overlay.notes-overlay-mode .notes-empty,
#overlay.notes-overlay-mode .editor-tool.format-text{
 color:#f1f1f1!important;
}
#overlay.notes-overlay-mode .notes-search{
 background:#111!important;
 border:1px solid #292929!important;
 color:#aaa!important;
}
#overlay.notes-overlay-mode #noteCards .note-card{
 background:#101010!important;
 border:1px solid #292929!important;
 border-left:2px solid #292929!important;
}
#overlay.notes-overlay-mode .notes-fab,
#overlay.notes-overlay-mode .editor-save{
 background:#242424!important;
 border:1px solid #303030!important;
}
#overlay.notes-overlay-mode .notes-icon-btn,
#overlay.notes-overlay-mode .editor-tool{
 color:#bdbdbd!important;
}
#overlay.notes-overlay-mode .notes-icon-btn svg,
#overlay.notes-overlay-mode .notes-search svg,
#overlay.notes-overlay-mode .notes-fab svg,
#overlay.notes-overlay-mode .editor-tool svg{
 color:#ffdf00!important;
 stroke:#ffdf00!important;
}
#overlay.notes-overlay-mode .notes-icon-btn svg [fill]:not([fill="none"]),
#overlay.notes-overlay-mode .notes-search svg [fill]:not([fill="none"]),
#overlay.notes-overlay-mode .notes-fab svg [fill]:not([fill="none"]),
#overlay.notes-overlay-mode .editor-tool svg [fill]:not([fill="none"]){
 fill:#ffdf00!important;
}
#overlay.notes-overlay-mode .notes-icon-btn:active,
#overlay.notes-overlay-mode .editor-tool:active{
 background:#222!important;
}
#overlay.notes-overlay-mode .editor-lines:focus{caret-color:#f1f1f1!important}
#overlay.notes-overlay-mode .editor-tool-separator{background:#303030!important}
#overlay.notes-overlay-mode .notes-menu{
 background:#171717!important;
 border:1px solid #303030!important;
}


/* V59 — botão flutuante para criar notas e espaço para a lista não ficar coberta. */
#overlay.notes-overlay-mode .notes-scroll{
 padding-bottom:calc(env(safe-area-inset-bottom) + 112px)!important;
}
#overlay.notes-overlay-mode .notes-fab{
 position:absolute!important;z-index:5!important;display:grid!important;place-items:center!important;
 width:56px!important;height:56px!important;right:20px!important;
 bottom:calc(env(safe-area-inset-bottom) + 50px)!important;padding:0!important;
 border:1px solid #303030!important;border-radius:17px!important;
 background:#242424!important;color:#ffdf00!important;
 box-shadow:0 4px 18px rgba(0,0,0,.45)!important;cursor:pointer!important;
}
#overlay.notes-overlay-mode .notes-fab svg{
 width:26px!important;height:26px!important;stroke:#ffdf00!important;
 stroke-width:2.5!important;stroke-linecap:round!important;stroke-linejoin:round!important;
}
#overlay.notes-overlay-mode .notes-fab:active{transform:scale(.95)!important}

</style></head>
<body><h2>Filme forçado</h2>__MSG__
<form method="post" action="/admin"><input type="hidden" name="key" value="__KEY__">
<label>Filme que aparece na posição escolhida</label><input name="forced_movie" value="__FORCED__">
<label>Quantidade de dígitos selecionados</label>
<select name="digits"><option value="1" __S1__>1 dígito (1 a 9)</option><option value="2" __S2__>2 dígitos (11 a 99)</option></select>
<label>Nota exibida no aplicativo Notas (somente uma por vez)</label>
<select name="note_type">
<option value="movies" __NOTE_MOVIES__>Filmes (100 posições)</option>
<option value="cards" __NOTE_CARDS__>Baralho (52 cartas)</option>
<option value="force" __NOTE_FORCE__>Numeros (10 dígitos)</option>
</select>
<label><input type="checkbox" name="auto_scroll" style="width:auto;margin:0 8px 0 0" __AUTO__>Rolar sozinho até o filme</label><br>
<label><input type="checkbox" name="password_force" style="width:auto;margin:0 8px 0 0" __PASSWORD_FORCE__>Password Force (tela de bloqueio com senha numérica)</label><br><br>
<button>Salvar</button></form></body></html>'''


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not hmac.compare_digest(request.values.get("key", ""), ADMIN_KEY):
        return Response("Acesso negado. Use /admin?key=SUA_CHAVE", 403)
    cfg = load_config()
    msg = ""
    if request.method == "POST":
        cfg["forced_movie"] = request.form.get("forced_movie", "").strip() or cfg["forced_movie"]
        try:
            d = int(request.form.get("digits", "2"))
        except ValueError:
            d = 2
        cfg["digits"] = max(1, min(2, d))
        note_type = request.form.get("note_type", "movies").strip().lower()
        if note_type not in ("movies", "cards", "force"):
            note_type = "movies"
        cfg["note_type"] = note_type
        cfg["auto_scroll"] = "auto_scroll" in request.form
        cfg["password_force"] = "password_force" in request.form
        save_config(cfg)
        msg = '<p class="ok">Salvo!</p>'
    html = (ADMIN_HTML.replace("__MSG__", msg)
            .replace("__KEY__", escape(request.values.get("key", ""), True))
            .replace("__FORCED__", escape(cfg["forced_movie"], True))
            .replace("__S1__", "selected" if cfg["digits"] == 1 else "")
            .replace("__S2__", "selected" if cfg["digits"] != 1 else "")
            .replace("__NOTE_MOVIES__", "selected" if cfg.get("note_type", "movies") == "movies" else "")
            .replace("__NOTE_CARDS__", "selected" if cfg.get("note_type", "movies") == "cards" else "")
            .replace("__NOTE_FORCE__", "selected" if cfg.get("note_type", "movies") == "force" else "")
            .replace("__AUTO__", "checked" if cfg["auto_scroll"] else "")
            .replace("__PASSWORD_FORCE__", "checked" if cfg.get("password_force", False) else ""))
    return Response(html, mimetype="text/html")


# ---------------------------------------------------------- Interface ----
INDEX_HTML = r'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<meta name="theme-color" content="#0b0908">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/icon-192.png">
<title>Digital Force Bag</title>
<style>
:root{color-scheme:dark;--bg:#0b0908;--ink:#f4eee8;--muted:#c4b4a7;--accent:#d5a27a;--surface:rgba(43,32,26,.76);--icon:clamp(56px,15.3vw,62px)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{width:100%;height:100%;margin:0;overflow:hidden;background:#090807;font-family:Roboto,system-ui,"Segoe UI",Arial,sans-serif;overscroll-behavior:none}
body{display:flex;align-items:center;justify-content:center}
button,input{font:inherit}
button{border:0;cursor:pointer}
.app{border:0;padding:0;background:transparent;color:inherit;font:inherit}
.phone{position:relative;width:min(430px,calc((100dvh - 44px)*.46137));height:min(932px,calc(100dvh - 44px));aspect-ratio:430/932;overflow:hidden;background:#100d0b;border-radius:44px;box-shadow:0 0 0 1px rgba(255,255,255,.12),0 28px 90px rgba(0,0,0,.72)}
@media(max-width:600px),(pointer:coarse){body{display:block;background:#0b0908}.phone{width:100vw;height:100dvh;max-height:none;aspect-ratio:auto;border-radius:0;box-shadow:none}}
.screen{position:absolute;inset:0;overflow:hidden;isolation:isolate;background:#0b0908;color:var(--ink)}
.wallpaper{position:absolute;inset:0;z-index:-2;overflow:hidden;background:#030303;background-image:radial-gradient(48% 38% at 71% 45%,rgba(238,49,5,.20),transparent 72%),linear-gradient(180deg,#020202 0%,#050302 60%,#020202 100%)}
.wallpaper:before{content:"";position:absolute;inset:0;clip-path:polygon(100% 8%,100% 68%,57% 63%,72% 33%);background:linear-gradient(112deg,#280602 0%,#6d1005 23%,#ef3105 48%,#a52207 71%,#260704 100%);filter:blur(.4px)}
.wallpaper:after{content:"";position:absolute;inset:0;clip-path:polygon(0 55%,58% 63%,100% 74%,100% 100%,0 100%);background:linear-gradient(147deg,#050302 0%,#160703 38%,#4a1707 52%,#100602 73%,#020202 100%);opacity:.96}
.home{position:absolute;inset:0;display:flex;flex-direction:column;padding:0 17px calc(env(safe-area-inset-bottom) + 18px);transition:opacity .2s,transform .28s cubic-bezier(.2,.8,.2,1)}
.home.hidden{opacity:0;transform:scale(1.035);pointer-events:none}
.home-head{flex:none;padding:calc(env(safe-area-inset-top) + 30px) 5px 0}
.searchbar{height:52px;flex:none;margin:0;padding:0 16px;display:flex;align-items:center;gap:12px;border:1px solid rgba(255,255,255,.035);border-radius:28px;background:rgba(56,58,60,.94);-webkit-backdrop-filter:blur(22px) saturate(1.08);backdrop-filter:blur(22px) saturate(1.08);box-shadow:0 7px 20px rgba(0,0,0,.24);color:#e8eaed;transition:opacity .28s ease,transform .28s ease}
.searchbar .glogo{width:25px;height:25px;flex:none}
.searchbar input{width:100%;min-width:0;outline:0;border:0;background:transparent;color:#f0e5db;font-size:14px;font-weight:400;user-select:text;-webkit-user-select:text}
.searchbar input::placeholder{color:transparent;opacity:0}
.search-tools{display:flex;align-items:center;gap:14px;color:#e1e3e5;flex:none}
.search-tools svg{width:21px;height:21px}
.pager{position:relative;z-index:2;flex:1;min-height:0;margin:21px -2px 0;overflow:hidden;touch-action:pan-y;user-select:none;-webkit-user-select:none}
.track{height:100%;display:flex;align-items:flex-start;will-change:transform;transform:translate3d(0,0,0);backface-visibility:hidden;-webkit-backface-visibility:hidden;transition:transform 300ms cubic-bezier(.22,.61,.36,1)}
.page{position:relative;width:100%;height:100%;flex:0 0 100%;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-auto-rows:clamp(96px,11.7vh,108px);align-content:start;justify-items:center;column-gap:0;row-gap:0;padding:10px 0 0}
.page[data-page="0"]{padding-top:134px}
.page[data-page="0"] .searchbar{position:absolute;top:50px;left:0;right:0;width:100%;margin:0}
.page[data-page="1"]{padding-top:10px}
.page[data-page="2"]{grid-template-columns:repeat(2,minmax(0,1fr));padding-left:22%;padding-right:22%}
.app{width:100%;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:3px;cursor:pointer;touch-action:pan-y;position:relative;outline:none}
.app:active .app-icon{transform:scale(.91);filter:brightness(.88)}
.app[data-id="playstore"] .app-icon{width:var(--icon);height:var(--icon);border-radius:15px}
@media(max-height:720px){.page[data-page="0"]{padding-top:119px}.page[data-page="0"] .searchbar{top:45px;height:48px}}
.app-icon{width:var(--icon);height:var(--icon);display:grid;place-items:center;overflow:hidden;border-radius:15px;box-shadow:0 2px 5px rgba(0,0,0,.25),inset 0 0 0 1px rgba(255,255,255,.08);transition:transform .16s ease,filter .16s ease;will-change:transform}
.app-icon svg{display:block;width:100%;height:100%}
.app[data-id="mercadopago"] .app-icon{background:#fff!important}
.app-icon .mercadopago-app-logo{display:block;width:100%;height:100%;padding:0;object-fit:contain;border-radius:15px;background:#fff!important}
.app-label{width:100%;padding:0 1px;text-align:center;font-size:11px;line-height:14px;font-weight:500;letter-spacing:-.1px;color:#f5f5fb;text-shadow:0 1px 4px rgba(0,0,0,.72);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.page-indicators{position:absolute;left:0;right:0;bottom:calc(env(safe-area-inset-bottom) + 159px);z-index:5;display:flex;justify-content:center;align-items:center;gap:9px;height:18px}
.page-indicators button{width:6px;height:6px;border-radius:50%;padding:0;background:rgba(255,255,255,.42);transition:all .2s}
.page-indicators button.active{width:6px;border-radius:50%;background:#fff}
.home-dock{position:absolute;left:0;right:0;bottom:calc(env(safe-area-inset-bottom) + 65px);z-index:4;display:flex;justify-content:center;align-items:center}
.home-dock .app{width:auto;gap:0}
.home-dock .app-icon{width:var(--icon);height:var(--icon);border-radius:15px}
.home-dock .app-label{display:none}
.snackbar{position:absolute;left:50%;bottom:calc(env(safe-area-inset-bottom) + 38px);z-index:60;transform:translate(-50%,14px);opacity:0;pointer-events:none;padding:12px 18px;border-radius:30px;background:#382a22;color:#f5e9de;font-size:13px;white-space:nowrap;box-shadow:0 7px 24px rgba(0,0,0,.25);transition:opacity .2s,transform .2s}
.snackbar.show{opacity:1;transform:translate(-50%,0)}
/* Janela de aplicativos */
.overlay{position:absolute;inset:0;z-index:20;background:#111214;color:#202127;opacity:0;transform:scale(.94);transform-origin:center;pointer-events:none;transition:opacity .2s ease,transform .28s cubic-bezier(.2,.8,.2,1)}
.overlay.show{opacity:1;transform:scale(1);pointer-events:auto}
.generic-app{position:absolute;inset:0;display:flex;flex-direction:column;background:#f4f3f8;color:#242630}
.generic-toolbar{height:calc(64px + env(safe-area-inset-top));flex:none;display:flex;align-items:center;gap:18px;padding:env(safe-area-inset-top) 21px 0;font-size:18px;font-weight:500}
.generic-toolbar button{width:38px;height:38px;display:grid;place-items:center;border-radius:50%;background:transparent;color:#343844}
.generic-toolbar svg{width:23px;height:23px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.generic-center{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding-bottom:65px}
.generic-center .app-icon{width:90px;height:90px;border-radius:26px}
.generic-center--brave .app-icon{width:96px;height:96px;border-radius:28px}
.generic-center strong{font-size:22px;font-weight:500}
/* Notas - interface Material / Motorola */
.notes-app{position:absolute;inset:0;display:flex;flex-direction:column;background:#f6f1e9;color:#27231f;color-scheme:light;--note-accent:#a96b35;--note-line:#e7ded2;--note-muted:#777067;}
.notes-toolbar{height:calc(64px + env(safe-area-inset-top));flex:none;padding:env(safe-area-inset-top) 14px 0;display:flex;align-items:center;justify-content:space-between;background:#f6f1e9}
.notes-actions{display:flex;align-items:center;gap:5px}
.notes-icon-btn{width:44px;height:44px;display:grid;place-items:center;border-radius:50%;background:transparent;color:#454953}
.notes-icon-btn:active{background:#e8e7e2}
.notes-icon-btn svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.notes-toolbar-title{font-size:18px;font-weight:500;letter-spacing:0;color:#292d36}
.notes-scroll{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;scrollbar-width:none;padding:10px 20px calc(env(safe-area-inset-bottom) + 30px);}
.notes-scroll::-webkit-scrollbar{display:none}
.notes-heading{margin:10px 3px 18px;font-size:28px;line-height:36px;letter-spacing:-.45px;font-weight:600;color:#222630}
.notes-search{height:50px;margin:0 0 25px;padding:0 16px;display:flex;align-items:center;gap:12px;border-radius:15px;background:#ece4d9;color:#6d6258}
.notes-search svg{width:20px;height:20px;flex:none;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round}
.notes-search input{width:100%;min-width:0;border:0;outline:0;background:transparent;color:#343842;font-size:14px;user-select:text;-webkit-user-select:text}
.notes-search input::placeholder{color:#777c85}
.notes-section-label{margin:0 4px 10px;font-size:13px;font-weight:600;letter-spacing:.25px;color:#777b82}
.note-card{position:relative;overflow:hidden;padding:17px 17px 15px;border:1px solid rgba(55,61,74,.07);border-radius:14px;background:#fffdf7;box-shadow:0 1px 3px rgba(33,36,44,.055);cursor:pointer}
.note-card:active{background:#f0efe9}
.note-card-title{font-size:17px;font-weight:600;line-height:23px;color:#282c35;margin-bottom:7px}
.note-card-preview{font-size:13px;line-height:20px;color:#686e77;white-space:pre-line;overflow:hidden;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical}
.note-card-meta{display:flex;align-items:center;gap:7px;margin-top:12px;font-size:11px;color:#8a8d94}
.note-card-meta svg{width:14px;height:14px;stroke:#858a94;fill:none;stroke-width:1.8}
.notes-empty{padding:42px 10px;text-align:center;color:#777c86;font-size:14px}
.notes-fab{position:absolute;right:23px;bottom:calc(env(safe-area-inset-bottom) + 24px);width:57px;height:57px;border-radius:18px;background:#f1d5ad;color:#75451f;display:grid;place-items:center;box-shadow:0 5px 14px rgba(116,75,37,.18)}
.notes-fab:active{transform:scale(.96)}
.notes-fab svg{width:25px;height:25px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round}
/* Editor da nota */
.note-editor{position:absolute;inset:0;display:flex;flex-direction:column;background:#fffefa;color:#292d35;color-scheme:light}
.editor-toolbar{height:calc(64px + env(safe-area-inset-top));flex:none;padding:env(safe-area-inset-top) 12px 0;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid rgba(50,55,65,.06);background:#fffefa}
.editor-toolbar .left,.editor-toolbar .right{display:flex;align-items:center;gap:3px}
.editor-toolbar .notes-icon-btn{color:#515762}
.editor-save{padding:0 12px;height:36px;border-radius:18px;background:#f1dfc9;color:#86552e;font-size:13px;font-weight:600}
.editor-content{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:25px 23px calc(env(safe-area-inset-bottom) + 100px);scrollbar-width:none}
.editor-content::-webkit-scrollbar{display:none}
.editor-title{width:100%;margin:0 0 7px;padding:0;border:0;outline:0;overflow:hidden;background:transparent;color:#252a33;font-family:inherit;font-size:26px;line-height:35px;font-weight:600;letter-spacing:-.35px;user-select:text;-webkit-user-select:text}
.editor-meta{font-size:11px;line-height:18px;color:#8b8e95;margin-bottom:19px}
.editor-lines{font-size:15px;line-height:1.72;color:#363a43;word-break:break-word;user-select:text;-webkit-user-select:text;outline:0;min-height:55vh;white-space:normal}
.editor-lines div{min-height:25px;line-height:25px}
.editor-lines:focus{caret-color:#a66c3d}
.editor-bottom{position:absolute;left:0;right:0;bottom:0;height:calc(65px + env(safe-area-inset-bottom));padding:0 18px calc(env(safe-area-inset-bottom) + 5px);display:flex;align-items:center;justify-content:space-around;border-top:1px solid #eeece6;background:rgba(255,254,250,.96);-webkit-backdrop-filter:blur(20px);backdrop-filter:blur(20px)}
.editor-tool{width:44px;height:42px;border-radius:12px;background:transparent;color:#666c76;display:grid;place-items:center}
.editor-tool:active{background:#efeee8}
.editor-tool svg{width:21px;height:21px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.editor-info{font-size:11px;color:#8b8e95}

/* Cronômetro - tela do app Relógio Android */
.stopwatch-app{position:absolute;inset:0;display:flex;flex-direction:column;background:#f3f0e9;color:#292a2d;color-scheme:light}
.stopwatch-toolbar{height:calc(64px + env(safe-area-inset-top));flex:none;padding:env(safe-area-inset-top) 14px 0;display:flex;align-items:center;gap:14px;border-bottom:1px solid rgba(44,48,54,.07)}
.stopwatch-toolbar .notes-icon-btn{color:#444950}
.stopwatch-toolbar-title{font-size:18px;font-weight:500;letter-spacing:.1px}
.stopwatch-tabs{height:48px;display:flex;justify-content:center;align-items:center;gap:30px;border-bottom:1px solid #e2ded6;color:#77736c;font-size:13px;font-weight:600;letter-spacing:.5px}
.stopwatch-tabs span{height:100%;display:flex;align-items:center;position:relative}
.stopwatch-tabs .selected{color:#8b5b33}
.stopwatch-tabs .selected:after{content:"";position:absolute;left:0;right:0;bottom:0;height:3px;border-radius:3px 3px 0 0;background:#a66c3d}
.stopwatch-main{flex:1;min-height:0;display:flex;flex-direction:column;align-items:center;padding:clamp(28px,7vh,58px) 24px 20px;overflow:auto}
.stopwatch-face{width:min(64vw,250px);aspect-ratio:1;border-radius:50%;display:grid;place-items:center;position:relative;margin:0 auto 35px;background:radial-gradient(circle at 32% 25%,#fff 0%,#f5f2eb 60%,#e6e0d5 100%);box-shadow:inset 0 1px 3px rgba(255,255,255,.95),0 5px 22px rgba(55,47,37,.08)}
.stopwatch-face:before{content:"";position:absolute;inset:9px;border-radius:50%;border:1px solid rgba(117,105,88,.17)}
.stopwatch-face:after{content:"";position:absolute;inset:18px;border-radius:50%;border:1px dashed rgba(117,105,88,.18)}
.stopwatch-readout{position:relative;z-index:1;font-family:"Roboto Flex",Roboto,monospace;font-size:clamp(34px,9vw,48px);font-weight:400;letter-spacing:-1.8px;color:#31343a;font-variant-numeric:tabular-nums;white-space:nowrap}
.stopwatch-subreadout{position:relative;z-index:1;margin-top:5px;text-align:center;font-size:11px;letter-spacing:1.8px;font-weight:600;color:#928b80}
.stopwatch-controls{width:100%;max-width:340px;display:grid;grid-template-columns:1fr 1.2fr 1fr;gap:12px;margin-top:auto;padding:24px 0 18px}
.sw-button{height:54px;border-radius:28px;background:#e5e1d8;color:#5d5a54;font-size:14px;font-weight:600;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.sw-button.primary{background:#a76c3d;color:#fff;box-shadow:0 4px 12px rgba(133,82,43,.20)}
.sw-button:disabled{opacity:.42}
.sw-button:active{transform:scale(.97)}
.stopwatch-laps{width:100%;max-width:340px;display:flex;flex-direction:column;gap:0;margin:4px auto 12px}
.sw-lap{display:flex;justify-content:space-between;align-items:center;padding:11px 4px;border-top:1px solid #e1ddd5;color:#55534e;font-size:13px;font-variant-numeric:tabular-nums}
.sw-lap b{font-weight:600;color:#34363a}
.sw-empty{padding:10px 0 0;color:#99948a;font-size:12px;text-align:center}

/* Google Fotos: layout inspirado no app Android, com navegação inferior */
.photos-app{position:absolute;inset:0;display:flex;flex-direction:column;background:#111214;color:#e8eaed;color-scheme:dark;font-family:Roboto,"Arial",sans-serif;overflow:hidden}
.photos-toolbar{height:76px;flex:none;padding:env(safe-area-inset-top) 19px 0;display:flex;align-items:center;gap:20px;background:#111214}
.photos-back{width:40px;height:40px;flex:none;display:grid;place-items:center;border:0;border-radius:50%;background:transparent;color:#e8eaed;cursor:pointer}
.photos-back:active{background:#303136}
.photos-back svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2.1;stroke-linecap:round;stroke-linejoin:round}


.photos-toolbar-action{width:40px;height:40px;display:grid;place-items:center;border-radius:50%;background:transparent;color:#dfe1e5}
.photos-toolbar-action:active,.photos-chip:active,.photos-nav button:active{background:#303136}
.photos-toolbar-action svg{width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.photos-avatar{width:40px;height:40px;border-radius:50%;background:#6474c7;color:#fff;display:grid;place-items:center;font-size:17px;position:relative}
.photos-avatar:after{content:"";position:absolute;right:-1px;bottom:-1px;width:15px;height:15px;border-radius:50%;background:#25262a;border:1px solid #111214}
.photos-shortcuts{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:7px 19px 22px;flex:none}
.photos-chip{height:52px;border:1px solid #45464a;border-radius:28px;display:flex;align-items:center;gap:17px;padding:0 17px;background:transparent;color:#e4e5e8;font-size:14px;text-align:left;min-width:0;overflow:hidden}
.photos-chip svg{width:21px;height:21px;flex:none;fill:none;stroke:#e4e5e8;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.photos-chip-thumb{width:32px;height:32px;flex:none;border-radius:50%;object-fit:cover;background:#292b30}
.photos-chip span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* Troca de aba: somente o conteúdo sobe suavemente; navegação fica imóvel. */
.photos-content{
 flex:1;min-height:0;overflow:auto;padding:7px 19px 18px;scrollbar-width:none;
 animation:photosContentRise .21s cubic-bezier(.2,.72,.25,1) both;
}
@keyframes photosContentRise{
 from{opacity:0;transform:translate3d(0,10px,0)}
 to{opacity:1;transform:translate3d(0,0,0)}
}
/* Os quatro atalhos inferiores nunca participam das transições de conteúdo. */
.photos-nav,.photos-nav button,.photos-nav .photos-nav-icon{
 animation:none!important;transition:none!important;transform:none!important;
}
.photos-content::-webkit-scrollbar{display:none}
.photos-albums{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px;row-gap:27px;align-content:start}
.photos-album{min-width:0;text-align:left;background:transparent;color:#e8eaed;padding:0;display:flex;flex-direction:column;align-items:stretch}
.photos-album-cover{width:100%;aspect-ratio:1/1;border-radius:27px;overflow:hidden;background:#25272b;display:block}
.photos-album-cover img{width:100%;height:100%;object-fit:cover;display:block}
.photos-album-placeholder{width:100%;height:100%;display:grid;place-items:center;color:#777d87;background:linear-gradient(145deg,#25272b,#17191d)}
.photos-album-placeholder svg{width:38px;height:38px;fill:none;stroke:currentColor;stroke-width:1.5}
.photos-album-name{font-size:16px;font-weight:400;margin:11px 9px 4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.photos-album-count{font-size:14px;color:#c3c6cc;margin:0 9px}
.photos-empty{grid-column:1/-1;min-height:42vh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:25px;text-align:center;color:#aeb2ba}
.photos-empty svg{width:54px;height:54px;margin-bottom:16px;stroke:#9aa0aa;fill:none;stroke-width:1.5}
.photos-empty b{margin-bottom:7px;color:#e4e6eb;font-size:16px;font-weight:500}
.photos-empty span{max-width:280px;font-size:13px;line-height:1.55}
.photos-create-action{margin-top:18px;padding:12px 20px;border-radius:22px;background:#d3e3fd;color:#18263a;font-size:14px;font-weight:600}
.photos-nav{height:76px;flex:none;display:grid;grid-template-columns:repeat(4,1fr);align-items:center;padding:4px 5px calc(env(safe-area-inset-bottom) + 2px);background:#202124;border-top:1px solid #292a2d}
.photos-nav button{height:64px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;background:transparent;color:#c4c7ce;font-size:12px;font-weight:500;border-radius:22px}
.photos-nav-icon{width:50px;height:30px;border-radius:18px;display:grid;place-items:center}
.photos-nav-icon svg{width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.photos-nav button.active{color:#e8eaed}
.photos-nav button.active .photos-nav-icon{background:#414247;color:#e8eaed}
.photos-viewer{position:absolute;inset:0;z-index:8;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#050506;touch-action:pan-y;user-select:none;-webkit-user-select:none}
.photos-viewer[hidden]{display:none}
.photos-viewer img{display:block;max-width:100%;max-height:calc(100% - 100px);object-fit:contain}
.photos-viewer-bar{position:absolute;top:env(safe-area-inset-top);left:0;right:0;height:58px;display:flex;align-items:center;padding:0 14px}
.photos-viewer-bar button{width:42px;height:42px;border-radius:50%;background:rgba(40,42,48,.8);color:#fff;font-size:25px}
.photos-viewer-name{max-width:70%;margin-left:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#eee;font-size:13px}

.wallpaper-input{position:fixed;left:-9999px;top:-9999px;width:1px;height:1px;opacity:0}

/* Pop-up discreto */
.toast{position:absolute;left:50%;bottom:calc(env(safe-area-inset-bottom) + 84px);z-index:70;transform:translate(-50%,14px);opacity:0;pointer-events:none;padding:11px 17px;border-radius:24px;background:#30333a;color:#fff;font-size:12px;white-space:nowrap;transition:opacity .18s,transform .18s;box-shadow:0 5px 20px rgba(0,0,0,.2)}
.toast.show{opacity:1;transform:translate(-50%,0)}
@media(max-height:720px){.home-head{padding-top:8px}.searchbar{margin-top:45px;height:48px}.pager{margin-top:20px}.page{grid-auto-rows:clamp(82px,11.5vh,98px);padding-top:8px}.app-icon{border-radius:13px}.app{gap:2px}.app-label{font-size:10px}.page-indicators{bottom:calc(env(safe-area-inset-bottom) + 132px)}.home-dock{bottom:calc(env(safe-area-inset-bottom) + 50px)}}
@media(min-width:601px) and (pointer:fine){.home{padding-bottom:16px}.home-head{padding-top:10px}.app-icon{width:60px;height:60px}.page{grid-auto-rows:102px}.home-dock .app-icon{width:var(--icon);height:var(--icon);border-radius:15px}}
/* Ajustes solicitados: tema escuro nativo para Notas e Relógio */
.notes-app{
 background:#101114!important;color:#e9eaee!important;color-scheme:dark!important;
 --note-accent:#d5a27a;--note-line:#303238;--note-muted:#9a9da5;
}
.notes-toolbar{background:#101114!important;border-bottom:1px solid #292b30;color:#f1f2f5}
.notes-icon-btn{color:#d4d6dc!important}
.notes-icon-btn:active{background:#292b31!important}
.notes-toolbar-title{color:#f1f2f5!important}
.notes-heading{color:#f1f2f5!important}
.notes-search{background:#24262b!important;color:#a4a8b1!important;border:1px solid #303239}
.notes-search input{color:#f0f1f4!important}
.notes-search input::placeholder{color:#969ba5!important}
.notes-section-label{color:#a5a8b0!important}
.note-card{background:#1d1f24!important;border:1px solid #303239!important;box-shadow:0 2px 8px rgba(0,0,0,.2)!important}
.note-card:active{background:#292c32!important}
.note-card-title{color:#f0f1f4!important}
.note-card-preview{color:#b5b8c0!important}
.note-card-meta,.note-card-meta svg{color:#8e939d!important;stroke:#8e939d!important}
.notes-empty{color:#999ea8!important}
.notes-fab{background:#d5a27a!important;color:#20150f!important;box-shadow:0 5px 16px rgba(0,0,0,.34)!important}
.note-editor{background:#101114!important;color:#eceef2!important;color-scheme:dark!important}
.editor-toolbar{background:#101114!important;border-bottom:1px solid #292b30!important}
.editor-toolbar .notes-icon-btn{color:#d7d9df!important}
.editor-save{display:inline-flex!important;align-items:center!important;justify-content:center!important;visibility:visible!important;opacity:1!important;min-width:78px!important;background:#3b2b22!important;color:#edc29f!important;position:relative!important;z-index:5!important}
.editor-content{background:#101114!important}
.editor-title{color:#f0f1f4!important}
.editor-meta{color:#9297a1!important}
.editor-lines{color:#d9dbe1!important}
.editor-lines:focus{caret-color:#d5a27a!important}
.editor-bottom{background:rgba(24,25,29,.97)!important;border-top:1px solid #303238!important}
.editor-tool{color:#b5b8c0!important}
.editor-tool:active{background:#303238!important}
.editor-info{color:#8f949e!important}
.stopwatch-app{background:#101114!important;color:#eceef2!important;color-scheme:dark!important}
.stopwatch-toolbar{background:#101114!important;border-bottom:1px solid #292b30!important}
.stopwatch-toolbar .notes-icon-btn{color:#d4d7de!important}
.stopwatch-toolbar-title{color:#f1f2f5!important}
.stopwatch-tabs{background:#15171b!important;border-bottom:1px solid #303239!important;color:#969ba5!important}
.stopwatch-tabs .selected{color:#e3b18c!important}
.stopwatch-tabs .selected:after{background:#d5a27a!important}
.stopwatch-main{background:#101114!important}
.stopwatch-face{width:100%!important;max-width:350px!important;aspect-ratio:auto!important;min-height:170px;margin:24px auto 22px!important;border-radius:0!important;background:transparent!important;box-shadow:none!important}
.stopwatch-face:before,.stopwatch-face:after{display:none!important}
.stopwatch-readout{font-size:clamp(48px,14vw,68px)!important;letter-spacing:-2.2px!important;color:#f3f4f6!important;font-variant-numeric:tabular-nums}
.stopwatch-subreadout{color:#9297a1!important;letter-spacing:1.2px!important}
.stopwatch-laps{border-top:1px solid #303238!important}
.sw-lap{border-top:1px solid #303238!important;color:#aeb2bb!important}
.sw-lap b{color:#eceef2!important}
.sw-empty{color:#858b96!important}
.sw-button{background:#292c32!important;color:#d8dbe1!important;box-shadow:none!important;border:1px solid #383b43}
.sw-button.primary{background:#d5a27a!important;color:#21160f!important;box-shadow:0 3px 12px rgba(0,0,0,.25)!important;border:0}
.sw-button:disabled{background:#222429!important;color:#747a84!important;opacity:1!important;border-color:#2d3036!important}
@media(max-height:720px){.home-head{padding-top:calc(env(safe-area-inset-top) + 20px)!important}}

/* V11 — reconstrução visual do app Relógio: Material escuro, sem estilos herdados */
.stopwatch-app{
 position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;
 overflow:hidden!important;background:#101114!important;color:#f0f1f4!important;
 color-scheme:dark!important;font-family:Roboto,"Segoe UI",system-ui,sans-serif!important;
}
.stopwatch-toolbar{
 height:calc(68px + env(safe-area-inset-top))!important;min-height:calc(68px + env(safe-area-inset-top))!important;
 flex:none!important;padding:env(safe-area-inset-top) 16px 0!important;display:flex!important;
 align-items:center!important;gap:14px!important;background:#101114!important;
 border-bottom:1px solid #292c33!important;
}
.stopwatch-toolbar .notes-icon-btn{
 width:42px!important;height:42px!important;flex:none!important;display:grid!important;place-items:center!important;
 border-radius:50%!important;background:transparent!important;color:#d5a27a!important;
}
.stopwatch-toolbar .notes-icon-btn:active{background:#292c32!important}
.stopwatch-toolbar .notes-icon-btn svg{width:23px!important;height:23px!important}
.stopwatch-toolbar-title{font-size:20px!important;font-weight:600!important;letter-spacing:-.25px!important;color:#f2f0ed!important}
.stopwatch-tabs{
 height:54px!important;min-height:54px!important;flex:none!important;display:grid!important;
 grid-template-columns:repeat(3,minmax(0,1fr))!important;align-items:stretch!important;
 gap:0!important;padding:0 12px!important;background:#15171b!important;
 border-bottom:1px solid #2b2e35!important;color:#969ba5!important;
}
.stopwatch-tabs button{
 position:relative!important;display:flex!important;align-items:center!important;justify-content:center!important;
 min-width:0!important;height:54px!important;margin:0!important;padding:0 4px!important;
 border:0!important;border-radius:0!important;background:transparent!important;color:#9297a1!important;
 font-size:11px!important;line-height:1!important;font-weight:700!important;letter-spacing:.65px!important;
}
.stopwatch-tabs button.selected{color:#e3b18c!important}
.stopwatch-tabs button.selected:after{
 content:""!important;position:absolute!important;left:22%!important;right:22%!important;bottom:0!important;
 height:3px!important;border-radius:3px 3px 0 0!important;background:#d5a27a!important;
}
.stopwatch-main{
 flex:1!important;min-height:0!important;width:100%!important;overflow-y:auto!important;overflow-x:hidden!important;
 display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:flex-start!important;
 padding:clamp(12px,3.2vh,28px) 22px calc(env(safe-area-inset-bottom) + 14px)!important;
 background:radial-gradient(ellipse at 50% 27%,rgba(213,162,122,.055),transparent 48%),#101114!important;
 scrollbar-width:thin!important;scrollbar-color:#3b3e46 transparent!important;
}
.stopwatch-face{
 position:relative!important;flex:none!important;display:grid!important;place-items:center!important;
 width:min(68vw,258px)!important;height:min(68vw,258px)!important;min-height:0!important;aspect-ratio:1/1!important;
 margin:12px auto 18px!important;border-radius:50%!important;overflow:hidden!important;
 background:
  radial-gradient(circle at 50% 45%,#1a1d23 0 65%,transparent 66%),
  repeating-conic-gradient(from -90deg,rgba(213,162,122,.48) 0deg 1deg,transparent 1deg 6deg),
  radial-gradient(circle,#242830 0%,#14161b 70%,#0d0f13 100%)!important;
 border:1px solid #41434a!important;
 box-shadow:inset 0 0 0 7px #15171c,inset 0 0 0 8px rgba(255,255,255,.035),0 12px 30px rgba(0,0,0,.30)!important;
}
.stopwatch-face:before{
 content:""!important;display:block!important;position:absolute!important;inset:17px!important;
 border:1px solid rgba(213,162,122,.20)!important;border-radius:50%!important;pointer-events:none!important;
}
.stopwatch-face:after{
 content:""!important;display:block!important;position:absolute!important;inset:26px!important;
 border:1px solid rgba(255,255,255,.035)!important;border-radius:50%!important;pointer-events:none!important;
}
.stopwatch-face>div{position:relative!important;z-index:2!important;width:100%!important;text-align:center!important;padding:0 5px!important}
.stopwatch-readout{
 display:block!important;color:#f5f1ed!important;font-family:Roboto,"Segoe UI",monospace!important;
 font-size:clamp(34px,9vw,43px)!important;line-height:1.12!important;font-weight:400!important;
 letter-spacing:-1.7px!important;font-variant-numeric:tabular-nums!important;white-space:nowrap!important;
 text-shadow:0 2px 14px rgba(0,0,0,.35)!important;
}
.stopwatch-subreadout{
 margin-top:9px!important;color:#b08a70!important;text-align:center!important;
 font-size:9px!important;line-height:1.2!important;font-weight:700!important;
 letter-spacing:1.35px!important;white-space:nowrap!important;
}
.sw-record-count{
 flex:none!important;width:100%!important;max-width:350px!important;margin:0 auto 8px!important;
 padding:0 2px 10px!important;border-bottom:1px solid #2c2f36!important;
 color:#9297a1!important;font-size:10px!important;line-height:16px!important;
 font-weight:600!important;letter-spacing:.5px!important;text-transform:uppercase!important;
}
.stopwatch-laps{
 flex:none!important;width:100%!important;max-width:350px!important;max-height:210px!important;
 overflow-y:auto!important;display:flex!important;flex-direction:column!important;gap:0!important;
 margin:0 auto 8px!important;border:0!important;scrollbar-width:thin!important;scrollbar-color:#3b3e46 transparent!important;
}
.sw-lap{
 min-height:45px!important;display:grid!important;grid-template-columns:minmax(0,1fr) auto auto!important;
 align-items:center!important;column-gap:16px!important;padding:0 3px!important;
 border-top:1px solid #2c2f36!important;color:#aeb2bb!important;
 font-size:12px!important;font-variant-numeric:tabular-nums!important;
}
.sw-lap-type{color:#d5a27a!important;font-size:12px!important;font-weight:600!important}
.sw-lap b{min-width:75px!important;text-align:right!important;color:#eceef2!important;font-size:12px!important;font-weight:600!important}
.sw-lap>span:last-child{min-width:68px!important;text-align:right!important;color:#9297a1!important;font-size:11px!important}
.sw-empty{
 padding:16px 6px!important;color:#858b96!important;text-align:center!important;font-size:12px!important;
}
.stopwatch-controls{
 flex:none!important;width:100%!important;max-width:320px!important;display:flex!important;
 align-items:center!important;justify-content:center!important;gap:22px!important;
 margin:auto auto 0!important;padding:15px 0 calc(env(safe-area-inset-bottom) + 8px)!important;
}
.sw-button{
 flex:none!important;width:66px!important;height:66px!important;min-width:66px!important;min-height:66px!important;
 display:flex!important;align-items:center!important;justify-content:center!important;padding:0 5px!important;
 border:1px solid #454951!important;border-radius:50%!important;background:#24272e!important;
 color:#e0e2e7!important;box-shadow:0 4px 12px rgba(0,0,0,.22)!important;
 font-size:11px!important;line-height:1.1!important;font-weight:600!important;letter-spacing:.1px!important;
 white-space:nowrap!important;transition:transform .12s,background .12s!important;
}
.sw-button:active{transform:scale(.95)!important;background:#30343c!important}
.sw-button.primary{
 width:78px!important;height:78px!important;min-width:78px!important;min-height:78px!important;
 border:0!important;background:linear-gradient(145deg,#e0b18d,#c88f67)!important;
 color:#21160f!important;box-shadow:0 7px 20px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.30)!important;
 font-size:12px!important;font-weight:700!important;
}
.sw-button.primary:active{background:#bd815a!important}
.sw-button:disabled{
 background:#1d2026!important;border-color:#30343c!important;color:#686e79!important;
 box-shadow:none!important;opacity:1!important;
}
.clock-panel{
 position:relative!important;flex:1!important;min-height:0!important;width:100%!important;
 display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;
 padding:28px 22px!important;overflow:hidden!important;
 background:radial-gradient(ellipse at 50% 42%,rgba(213,162,122,.09),transparent 54%),#101114!important;
}
.clock-panel:before{
 content:"HORA LOCAL"!important;display:block!important;position:absolute!important;top:28%!important;
 color:#a58a78!important;font-size:10px!important;font-weight:700!important;letter-spacing:2.4px!important;
}
.clock-time{
 margin-top:15px!important;color:#f3f0ec!important;font-size:clamp(58px,16vw,78px)!important;
 line-height:1!important;font-weight:300!important;letter-spacing:-3px!important;
 font-variant-numeric:tabular-nums!important;text-shadow:0 5px 24px rgba(0,0,0,.25)!important;
}
.clock-date{margin-top:15px!important;color:#a0a4ad!important;font-size:14px!important;line-height:20px!important;font-weight:400!important}
.alarm-panel{
 flex:1!important;min-height:0!important;width:100%!important;overflow:auto!important;
 padding:22px 20px calc(env(safe-area-inset-bottom) + 24px)!important;
 background:#101114!important;color:#eceef2!important;scrollbar-width:thin!important;
}
.alarm-form{display:flex!important;align-items:center!important;gap:10px!important;margin:0 0 22px!important;padding:12px!important;
 border:1px solid #30343c!important;border-radius:18px!important;background:#191b20!important}
.alarm-form input{
 flex:1!important;min-width:0!important;height:48px!important;padding:0 12px!important;
 border:1px solid #383c45!important;border-radius:12px!important;background:#24272e!important;
 color:#f0f1f4!important;color-scheme:dark!important;font-size:17px!important;
}
.alarm-add{height:44px!important;padding:0 17px!important;border-radius:22px!important;
 background:#d5a27a!important;color:#21160f!important;font-size:12px!important;font-weight:700!important}
.alarm-row{display:flex!important;align-items:center!important;gap:12px!important;min-height:68px!important;
 padding:12px 8px!important;border-bottom:1px solid #2e3138!important;color:#eceef2!important}
.alarm-row b{font-size:27px!important;line-height:32px!important;font-weight:400!important;font-variant-numeric:tabular-nums!important}
.alarm-row small{display:block!important;margin-top:3px!important;color:#9297a1!important;font-size:11px!important}
.alarm-row input{margin-left:auto!important;width:42px!important;height:24px!important;accent-color:#d5a27a!important}
@media(max-height:740px){
 .stopwatch-main{padding-top:8px!important;padding-bottom:8px!important}
 .stopwatch-face{width:min(57vw,205px)!important;height:min(57vw,205px)!important;margin:4px auto 12px!important}
 .stopwatch-readout{font-size:clamp(31px,8vw,38px)!important}
 .stopwatch-laps{max-height:145px!important}
 .sw-button{width:58px!important;height:58px!important;min-width:58px!important;min-height:58px!important}
 .sw-button.primary{width:70px!important;height:70px!important;min-width:70px!important;min-height:70px!important}
}

/* V16: notas com cartões mais espaçados e ícones vetoriais próprios */
#noteCards{
 display:flex!important;flex-direction:column!important;gap:15px!important;
 padding:0 0 calc(env(safe-area-inset-bottom) + 14px)!important;
}
.note-card{
 display:flex!important;align-items:flex-start!important;gap:13px!important;
 min-height:92px!important;margin:0!important;padding:15px 15px 14px!important;
 border-radius:15px!important;
}
.note-card-leading{
 flex:none!important;width:42px!important;height:42px!important;margin-top:1px!important;
 display:grid!important;place-items:center!important;border-radius:12px!important;
 background:#292c33!important;border:1px solid #3a3e47!important;
}
.note-card-leading svg{display:block!important;width:24px!important;height:24px!important;overflow:visible!important}
.note-card-main{flex:1!important;min-width:0!important}
.note-card-title{margin-bottom:5px!important;font-size:15px!important;line-height:21px!important}
.note-card-preview{font-family:Roboto,"Segoe UI Symbol",Arial,sans-serif!important;font-variant-emoji:text!important;
 font-size:12px!important;line-height:18px!important;letter-spacing:.02px!important}
.note-card-meta{margin-top:9px!important}
.playing-suit{
 display:inline-block!important;min-width:.72em!important;text-align:center!important;
 font-family:"Segoe UI Symbol","Noto Sans Symbols 2",serif!important;
 font-variant-emoji:text!important;font-size:1.18em!important;line-height:1!important;
 font-weight:600!important;vertical-align:-.04em!important;
}
.playing-suit.red{color:#ff7772!important}
.playing-suit.black{color:#d5d8df!important}
.editor-lines .playing-suit{font-size:1.12em!important}

/* V20 — notas em lista textual, sem ícones decorativos nos cartões */
#noteCards{
 display:flex!important;flex-direction:column!important;gap:11px!important;
 padding:0 0 calc(env(safe-area-inset-bottom) + 18px)!important;
}
#noteCards .note-card{
 display:block!important;position:relative!important;min-height:0!important;width:100%!important;
 margin:0!important;padding:16px 17px 14px!important;
 border:1px solid #30343c!important;border-radius:14px!important;
 background:linear-gradient(155deg,#202329 0%,#1a1c21 100%)!important;
 box-shadow:0 2px 7px rgba(0,0,0,.22)!important;
}
#noteCards .note-card:active{background:#292d34!important}
#noteCards .note-card-main{display:block!important;width:100%!important;min-width:0!important}
#noteCards .note-card-title{margin:0 0 6px!important;color:#f2f3f6!important;
 font-size:16px!important;line-height:22px!important;font-weight:600!important;letter-spacing:-.12px!important}
#noteCards .note-card-preview{display:-webkit-box!important;overflow:hidden!important;
 -webkit-box-orient:vertical!important;-webkit-line-clamp:2!important;
 color:#b7bbc4!important;font-size:13px!important;line-height:19px!important;
 font-weight:400!important;white-space:normal!important;overflow-wrap:anywhere!important}
#noteCards .note-card-meta{display:flex!important;align-items:center!important;gap:8px!important;
 margin-top:11px!important;color:#858b96!important;font-size:11px!important;line-height:15px!important}
#noteCards .note-card-pin{margin-left:auto!important;color:#d5a27a!important;font-size:11px!important}
#noteCards .note-card-leading{display:none!important}


/* V21: emoji coloridos como no Android/Motorola (Noto Color Emoji). */
.notes-app,.note-editor,.note-card-preview,.editor-lines,.photos-app,.generic-app{
 font-family:Roboto,"Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji",system-ui,sans-serif;
 font-variant-emoji:emoji;
}
.note-card-preview,.editor-lines{font-variant-emoji:emoji;font-family:Roboto,"Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji",sans-serif}

/* A entrada inicial do app já é feita pelo splash; manter a tela estável
   ao trocar de álbum/aba evita recriar a página com um salto de escala/posição. */
.photos-app{animation:none!important;will-change:auto}
.photos-album.album-pull-aside{
 animation:photosAlbumPullAside .19s cubic-bezier(.22,.72,.24,1) both;
 pointer-events:none!important;
}
@keyframes photosAlbumPullAside{
 from{opacity:1;transform:translate3d(0,0,0)}
 to{opacity:0;transform:translate3d(-46px,0,0)}
}
.photos-album.photo-tile .photos-album-cover{border-radius:3px;aspect-ratio:1/1;background:#202124;overflow:hidden}
.photos-album.photo-tile .photos-album-cover img{transition:transform .28s cubic-bezier(.2,.8,.2,1),opacity .2s ease}
.photos-album.photo-tile:active .photos-album-cover img{transform:scale(.97);opacity:.88}
.photos-viewer{animation:dfbViewerOpen .22s ease both}
@keyframes dfbViewerOpen{from{opacity:0}to{opacity:1}}
.photos-viewer img{transition:transform .28s cubic-bezier(.2,.8,.2,1),opacity .24s ease;backface-visibility:hidden}
.photos-viewer-name{display:none!important}

/* Fotos: movimento contínuo acompanha o dedo e usa duas camadas na troca. */
.photos-viewer{overflow:hidden!important;touch-action:pan-y!important}
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 position:absolute!important;left:50%!important;top:50%!important;
 max-width:100%!important;max-height:calc(100% - 100px)!important;
 width:auto!important;height:auto!important;object-fit:contain!important;
 transform:translate3d(-50%,-50%,0);opacity:1;
 transition:transform .34s cubic-bezier(.22,.61,.36,1),opacity .30s ease;
 backface-visibility:hidden!important;will-change:transform,opacity!important;
 pointer-events:none!important;
}
.photos-viewer img#photosViewerImage{z-index:1!important}
.photos-viewer img#photosViewerNextImage{z-index:2!important;opacity:0}

/* V24 — Notas: interface editorial Android, sem emojis de relógio/metadata. */
.notes-app,.note-editor{
 background:#101114!important;color:#e9ebf0!important;color-scheme:dark!important;
 font-family:Roboto,"Arial",sans-serif!important;font-variant-emoji:text!important;
}
.notes-toolbar{
 height:calc(66px + env(safe-area-inset-top))!important;min-height:calc(66px + env(safe-area-inset-top))!important;
 padding:env(safe-area-inset-top) 14px 0!important;background:#101114!important;
 border-bottom:1px solid #292c33!important;
}
.notes-toolbar-title{font-size:19px!important;font-weight:600!important;color:#f1f2f5!important;letter-spacing:-.2px!important}
.notes-icon-btn{width:42px!important;height:42px!important;color:#c9cdd5!important;border-radius:50%!important}
.notes-icon-btn svg{width:22px!important;height:22px!important}
.notes-scroll{
 padding:20px 18px calc(env(safe-area-inset-bottom) + 100px)!important;
 background:#101114!important;scroll-behavior:smooth!important;
}
.notes-heading{margin:6px 2px 18px!important;font-size:25px!important;line-height:32px!important;
 font-weight:600!important;letter-spacing:-.45px!important;color:#f2f3f6!important}
.notes-search{
 height:50px!important;margin:0 0 26px!important;padding:0 16px!important;
 display:flex!important;align-items:center!important;gap:12px!important;
 border-radius:16px!important;background:#24272d!important;border:1px solid #343840!important;
 color:#a9afb9!important;
}
.notes-search svg{width:20px!important;height:20px!important;stroke:#a9afb9!important;flex:none!important}
.notes-search input{font-family:Roboto,Arial,sans-serif!important;font-size:14px!important;color:#f0f1f4!important}
.notes-search input::placeholder{color:#9da3ad!important}
.notes-section-label{margin:0 3px 12px!important;color:#9ea4ae!important;font-size:12px!important;
 font-weight:600!important;letter-spacing:.55px!important;text-transform:uppercase!important}
#noteCards{display:flex!important;flex-direction:column!important;gap:12px!important;padding-bottom:22px!important}
#noteCards .note-card{
 display:block!important;min-height:0!important;width:100%!important;margin:0!important;
 padding:17px 17px 14px!important;border:1px solid #30343c!important;border-radius:13px!important;
 background:#1b1e24!important;box-shadow:0 1px 3px rgba(0,0,0,.18)!important;
}
#noteCards .note-card:active{background:#252930!important}
#noteCards .note-card-main{display:block!important;width:100%!important;min-width:0!important}
#noteCards .note-card-title{margin:0 0 7px!important;color:#f0f1f4!important;
 font-family:Roboto,Arial,sans-serif!important;font-size:16px!important;line-height:22px!important;
 font-weight:600!important;letter-spacing:-.1px!important}
#noteCards .note-card-preview{
 display:-webkit-box!important;overflow:hidden!important;-webkit-box-orient:vertical!important;-webkit-line-clamp:2!important;
 margin:0!important;color:#b4bac4!important;font-family:Roboto,Arial,sans-serif!important;
 font-size:13px!important;line-height:19px!important;font-weight:400!important;
 white-space:normal!important;overflow-wrap:anywhere!important;font-variant-emoji:text!important;
}
#noteCards .note-card-meta{
 display:flex!important;align-items:center!important;gap:8px!important;margin-top:12px!important;
 padding-top:9px!important;border-top:1px solid rgba(255,255,255,.055)!important;
 color:#858d99!important;font-family:Roboto,Arial,sans-serif!important;font-size:11px!important;
 line-height:15px!important;font-variant-numeric:tabular-nums!important;font-variant-emoji:text!important;
}
#noteCards .note-card-date{display:block!important;color:#9299a4!important;font-weight:400!important}
#noteCards .note-card-pin{margin-left:auto!important;color:#d5a27a!important;font-size:11px!important;font-weight:600!important}
#noteCards .note-card-leading{display:none!important}
.notes-fab{width:56px!important;height:56px!important;right:20px!important;
 bottom:calc(env(safe-area-inset-bottom) + 22px)!important;border-radius:17px!important;
 background:#d5a27a!important;color:#20150f!important;box-shadow:0 4px 13px rgba(0,0,0,.35)!important}
.note-editor{
 position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;
 overflow:hidden!important;background:#101114!important;color:#e9ebf0!important;
}
.editor-toolbar{
 height:calc(66px + env(safe-area-inset-top))!important;min-height:calc(66px + env(safe-area-inset-top))!important;
 flex:none!important;padding:env(safe-area-inset-top) 12px 0!important;
 display:flex!important;align-items:center!important;justify-content:space-between!important;
 background:#101114!important;border-bottom:1px solid #292c33!important;
}
.editor-toolbar .left,.editor-toolbar .right{display:flex!important;align-items:center!important;gap:3px!important}
.editor-save{height:35px!important;min-width:82px!important;padding:0 15px!important;border-radius:18px!important;
 background:#382a20!important;color:#e8bd9c!important;font-size:13px!important;font-weight:600!important}
.editor-content{
 flex:1!important;min-height:0!important;overflow:auto!important;overscroll-behavior:contain!important;
 padding:25px 22px calc(env(safe-area-inset-bottom) + 100px)!important;
 background:#101114!important;scrollbar-width:none!important;
}
.editor-content::-webkit-scrollbar{display:none!important}
.editor-title{
 display:block!important;width:100%!important;min-height:36px!important;margin:0 0 8px!important;padding:0!important;
 border:0!important;outline:0!important;background:transparent!important;color:#f3f4f7!important;
 font-family:Roboto,Arial,sans-serif!important;font-size:26px!important;line-height:35px!important;
 font-weight:600!important;letter-spacing:-.45px!important;overflow-wrap:anywhere!important;
 font-variant-emoji:text!important;
}
.editor-meta{
 display:flex!important;align-items:center!important;gap:6px!important;margin:0 0 23px!important;
 color:#858d99!important;font-family:Roboto,Arial,sans-serif!important;font-size:11px!important;
 line-height:16px!important;font-weight:400!important;font-variant-numeric:tabular-nums!important;
 font-variant-emoji:text!important;
}
.editor-meta-sep{color:#626a76!important}
.editor-lines{
 min-height:60vh!important;padding:0!important;outline:0!important;border:0!important;
 color:#d9dde4!important;background:transparent!important;
 font-family:Roboto,Arial,sans-serif!important;font-size:15px!important;line-height:1.78!important;
 font-weight:400!important;letter-spacing:.04px!important;white-space:normal!important;
 overflow-wrap:anywhere!important;font-variant-numeric:tabular-nums!important;font-variant-emoji:text!important;
}
.editor-lines div{min-height:26px!important;line-height:26px!important;margin:0!important;padding:0!important}
.editor-lines:focus{caret-color:#d5a27a!important}
.editor-bottom{
 height:calc(64px + env(safe-area-inset-bottom))!important;min-height:calc(64px + env(safe-area-inset-bottom))!important;
 padding:0 17px calc(env(safe-area-inset-bottom) + 4px)!important;
 background:rgba(24,26,30,.98)!important;border-top:1px solid #2b2f37!important;
 -webkit-backdrop-filter:blur(18px)!important;backdrop-filter:blur(18px)!important;
}
.editor-tool{width:44px!important;height:43px!important;border-radius:12px!important;color:#b9c0ca!important}
.editor-tool:active{background:#30343c!important}
.editor-info{color:#858d99!important;font-family:Roboto,Arial,sans-serif!important;font-size:10px!important}
.notes-empty{padding:48px 12px!important;color:#858d99!important;font-size:14px!important;text-align:center!important}




/* Bloco de Notas — visual nativo, sem cartões contornados ou folha dentro de folha. */
.app[data-id="notes"] .app-icon{background:#fff!important;overflow:hidden!important}
.app[data-id="notes"] .app-icon .notes-app-logo{display:block!important;width:100%!important;height:100%!important;object-fit:cover!important}

.app[data-id="files"] .app-icon{background:transparent!important;overflow:hidden!important;box-shadow:0 2px 5px rgba(0,0,0,.25)!important}
.app[data-id="files"] .app-icon .files-app-logo{display:block!important;width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:contain!important;object-position:center!important;border-radius:inherit!important;transform:scale(1.2)!important}
.app[data-id="settings"] .app-icon{background:#303a4b!important;overflow:hidden!important}
.app[data-id="settings"] .app-icon .settings-app-logo{display:block!important;width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:contain!important;object-position:center!important;border-radius:inherit!important}
.app-launch-splash .app-icon .settings-app-logo{display:block!important;width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:contain!important;object-position:center!important;border-radius:inherit!important;flex:none!important}
.app-launch-splash .app-icon .files-app-logo{display:block!important;width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:contain!important;object-position:center!important;border-radius:inherit!important;flex:none!important;transform:scale(1.2)!important}

.notes-app,
.note-editor{
 position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;
 overflow:hidden!important;background:#101216!important;color:#eceef2!important;color-scheme:dark!important;
 font-family:Roboto,"Segoe UI",system-ui,sans-serif!important;
}
.notes-toolbar,
.editor-toolbar{
 flex:none!important;display:flex!important;align-items:center!important;
 height:calc(60px + env(safe-area-inset-top))!important;
 min-height:calc(60px + env(safe-area-inset-top))!important;
 padding:env(safe-area-inset-top) 13px 0!important;
 background:#101216!important;border:0!important;
}
.notes-toolbar{justify-content:space-between!important}
.notes-toolbar-title{
 flex:1!important;display:block!important;margin:0!important;padding:0 8px!important;
 color:#f1f2f5!important;text-align:center!important;font-size:17px!important;
 line-height:1.2!important;font-weight:600!important;letter-spacing:0!important;
}
.notes-actions{display:flex!important;align-items:center!important;gap:2px!important;min-width:40px!important}
.notes-icon-btn{
 display:grid!important;place-items:center!important;width:40px!important;height:40px!important;
 padding:0!important;border:0!important;border-radius:50%!important;background:transparent!important;
 color:#c8cdd5!important;
}
.notes-icon-btn:active{background:#242830!important}
.notes-icon-btn svg{width:21px!important;height:21px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;stroke-linecap:round!important;stroke-linejoin:round!important}

.notes-scroll{
 flex:1!important;min-height:0!important;overflow:auto!important;overscroll-behavior:contain!important;
 padding:23px 20px calc(env(safe-area-inset-bottom) + 100px)!important;
 background:#101216!important;scrollbar-width:none!important;
}
.notes-scroll::-webkit-scrollbar{display:none!important}
.notes-heading{
 margin:2px 0 18px!important;padding:0!important;color:#f1f2f5!important;
 font-size:25px!important;line-height:1.25!important;font-weight:600!important;
 letter-spacing:-.45px!important;
}
.notes-search{
 display:flex!important;align-items:center!important;gap:10px!important;
 height:46px!important;margin:0 0 18px!important;padding:0 15px!important;
 border:0!important;border-radius:24px!important;background:#20242b!important;
 color:#9da5b1!important;box-shadow:none!important;
}
.notes-search svg{flex:none!important;width:18px!important;height:18px!important;stroke:currentColor!important}
.notes-search input{
 flex:1!important;min-width:0!important;border:0!important;outline:0!important;
 background:transparent!important;color:#eef0f4!important;font-family:inherit!important;font-size:14px!important;
}
.notes-search input::placeholder{color:#929aa6!important}
.notes-section-label{display:none!important}
#noteCards{
 display:flex!important;flex-direction:column!important;gap:0!important;width:100%!important;
 margin:0!important;padding:0 0 22px!important;overflow:visible!important;
 border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;
}
#noteCards .note-card{
 display:block!important;width:100%!important;min-height:0!important;margin:0!important;
 padding:15px 2px 14px!important;border:0!important;border-bottom:1px solid rgba(255,255,255,.075)!important;
 border-radius:0!important;background:transparent!important;box-shadow:none!important;text-align:left!important;
}
#noteCards .note-card:first-child{padding-top:7px!important}
#noteCards .note-card:last-child{border-bottom:0!important}
#noteCards .note-card:active{background:rgba(255,255,255,.035)!important}
#noteCards .note-card-main{display:block!important;width:100%!important;min-width:0!important}
#noteCards .note-card-title{
 margin:0 0 5px!important;color:#f0f1f4!important;font-family:inherit!important;
 font-size:16px!important;line-height:21px!important;font-weight:600!important;letter-spacing:0!important;
}
#noteCards .note-card-preview{
 display:-webkit-box!important;overflow:hidden!important;-webkit-box-orient:vertical!important;-webkit-line-clamp:2!important;
 margin:0!important;color:#afb6c1!important;font-family:inherit!important;font-size:13px!important;
 line-height:19px!important;font-weight:400!important;white-space:normal!important;overflow-wrap:anywhere!important;
}
#noteCards .note-card-meta{
 display:flex!important;align-items:center!important;gap:8px!important;margin-top:7px!important;padding:0!important;
 border:0!important;color:#838c99!important;font-size:10px!important;line-height:15px!important;
}
#noteCards .note-card-date{color:#89929e!important}
#noteCards .note-card-pin{margin-left:auto!important;color:#d5a27a!important;font-size:10px!important;font-weight:500!important}
.notes-empty{padding:34px 8px!important;color:#9099a6!important;font-size:13px!important;text-align:center!important}
.notes-fab{
 position:absolute!important;right:20px!important;bottom:calc(env(safe-area-inset-bottom) + 20px)!important;
 display:grid!important;place-items:center!important;width:54px!important;height:54px!important;
 border:0!important;border-radius:50%!important;background:#d5a27a!important;color:#21170f!important;
 box-shadow:0 3px 9px rgba(0,0,0,.24)!important;
}
.notes-fab:active{transform:scale(.96)!important}
.notes-fab svg{width:23px!important;height:23px!important;stroke:currentColor!important;stroke-width:2!important;stroke-linecap:round!important}

.editor-toolbar{justify-content:space-between!important}
.editor-toolbar .left,.editor-toolbar .right{display:flex!important;align-items:center!important;gap:3px!important}
.editor-toolbar .right{margin-left:auto!important}
.editor-header-action{width:38px!important;height:38px!important;color:#c5cbd4!important}
.editor-header-action svg{width:19px!important;height:19px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.editor-save{
 min-width:0!important;height:36px!important;padding:0 10px!important;margin-left:3px!important;
 border:0!important;border-radius:18px!important;background:transparent!important;color:#d5a27a!important;
 font-family:inherit!important;font-size:13px!important;font-weight:600!important;
}
.editor-save:active{background:#242830!important}
.editor-save[hidden]{display:none!important}
.editor-content{
 flex:1!important;min-height:0!important;overflow:auto!important;overscroll-behavior:contain!important;
 margin:0!important;padding:27px 22px calc(env(safe-area-inset-bottom) + 82px)!important;
 border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;
 scrollbar-width:none!important;
}
.editor-content::-webkit-scrollbar{display:none!important}
.editor-title{
 display:block!important;width:100%!important;min-height:32px!important;margin:0 0 8px!important;padding:0!important;
 border:0!important;outline:0!important;background:transparent!important;color:#f2f3f6!important;
 font-family:inherit!important;font-size:24px!important;line-height:1.3!important;font-weight:600!important;
 letter-spacing:-.35px!important;overflow-wrap:anywhere!important;
}
.editor-meta{
 display:flex!important;align-items:center!important;gap:6px!important;margin:0 0 23px!important;
 border:0!important;color:#858e9b!important;font-family:inherit!important;font-size:10px!important;line-height:15px!important;
}
.editor-meta-sep{color:#59616c!important}
.editor-lines{
 min-height:55vh!important;padding:0 0 35px!important;border:0!important;outline:0!important;
 background:transparent!important;color:#dce0e7!important;font-family:inherit!important;
 font-size:15px!important;line-height:1.78!important;font-weight:400!important;letter-spacing:0!important;
 white-space:normal!important;overflow-wrap:anywhere!important;user-select:text!important;-webkit-user-select:text!important;
}
.editor-lines div{min-height:26px!important;line-height:26px!important;margin:0!important;padding:0!important}
.editor-lines:focus{caret-color:#d5a27a!important}
.editor-lines ul,.editor-lines ol{margin:6px 0 8px!important;padding-left:25px!important}
.editor-lines li{min-height:24px!important;padding-left:2px!important;line-height:1.7!important}
.editor-lines blockquote{margin:8px 0!important;padding:2px 0 2px 12px!important;border:0!important;border-left:2px solid #7d6758!important;color:#aeb8c5!important}
.editor-lines img{display:block!important;max-width:100%!important;max-height:280px!important;object-fit:contain!important;border:0!important;border-radius:6px!important;margin:10px 0!important}
.editor-lines:empty:before{content:'Comece a escrever…';color:#7f8996!important}
.editor-bottom{
 position:absolute!important;left:0!important;right:0!important;bottom:0!important;
 display:flex!important;align-items:center!important;justify-content:flex-start!important;gap:4px!important;
 height:calc(58px + env(safe-area-inset-bottom))!important;min-height:calc(58px + env(safe-area-inset-bottom))!important;
 padding:0 13px calc(env(safe-area-inset-bottom) + 2px)!important;
 border:0!important;border-radius:0!important;background:#14171c!important;box-shadow:none!important;
 overflow-x:auto!important;overflow-y:hidden!important;scrollbar-width:none!important;-webkit-overflow-scrolling:touch!important;
}
.editor-bottom::-webkit-scrollbar{display:none!important}
.editor-bottom[hidden]{display:none!important}
.editor-tool{
 display:grid!important;place-items:center!important;flex:none!important;width:38px!important;height:38px!important;
 min-width:34px!important;padding:0!important;border:0!important;border-radius:8px!important;
 background:transparent!important;color:#b9c1cc!important;
}
.editor-tool:active{background:#282d35!important}
.editor-tool svg{width:19px!important;height:19px!important;stroke:currentColor!important;stroke-width:1.8!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.editor-format-group{display:flex!important;align-items:center!important;gap:1px!important;flex:none!important}
.editor-format-group .editor-tool{width:34px!important;min-width:34px!important;font-size:16px!important}
.editor-tool.format-text{font-family:Georgia,serif!important;font-size:17px!important;font-weight:700!important}
.editor-tool.format-text.italic{font-style:italic!important}
.editor-tool.format-text.underline{text-decoration:underline!important;text-underline-offset:3px!important}
.editor-tool-separator{width:1px!important;height:21px!important;flex:none!important;margin:0 3px!important;background:rgba(255,255,255,.09)!important}
.editor-info{margin-left:auto!important;color:#858e9a!important;font-family:inherit!important;font-size:10px!important;white-space:nowrap!important}
.note-image-picker{display:none!important}
.notes-menu-layer{background:rgba(0,0,0,.38)!important}
.notes-menu{
 min-width:190px!important;padding:5px!important;border:0!important;border-radius:13px!important;
 background:#252930!important;box-shadow:0 8px 24px rgba(0,0,0,.34)!important;
}
.notes-menu button{border:0!important;border-radius:9px!important;background:transparent!important;color:#edf0f4!important}
.notes-menu button:active{background:#343a44!important}
.notes-menu .danger{color:#ff8b80!important}
@media(max-height:720px){
 .notes-scroll{padding-top:15px!important}
 .editor-content{padding-top:20px!important}
 .editor-lines{min-height:48vh!important}
}
@media(max-width:380px){
 .editor-format-group .editor-tool{width:30px!important;min-width:30px!important}
 .editor-tool{width:34px!important;height:36px!important}
}

/* Transições do visualizador de fotos preservadas. */
.photos-viewer{overflow:hidden!important;touch-action:pan-y!important}
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 transition:transform 320ms cubic-bezier(.22,.61,.36,1),opacity 220ms ease;
 will-change:transform,opacity!important;pointer-events:none!important;
}
/* Transição de navegação nativa: a nota entra pela direita, sem fade/zoom de página. */
.note-editor{
 animation: noteEditorEnter 220ms cubic-bezier(.2,.8,.2,1) both!important;
 transform-origin:center!important;
 will-change:transform!important;
}
@keyframes noteEditorEnter{
 from{transform:translate3d(14px,0,0)}
 to{transform:translate3d(0,0,0)}
}
@media(prefers-reduced-motion:reduce){
 .note-editor{animation:none!important;will-change:auto!important}
}

/* Fotos: cada imagem é dimensionada pelas proporções naturais e ancorada
   no centro real do visualizador. O gesto soma somente um deslocamento X. */
.photos-viewer{
 display:block!important;position:absolute!important;inset:0!important;
 width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;
 overflow:hidden!important;background:#050506!important;touch-action:pan-y!important;
}
.photos-viewer[hidden]{display:none!important}
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 position:absolute!important;inset:auto!important;left:50%!important;top:50%!important;
 right:auto!important;bottom:auto!important;display:block!important;
 width:auto!important;height:auto!important;min-width:0!important;min-height:0!important;
 max-width:100%!important;max-height:calc(100% - 100px)!important;
 margin:0!important;padding:0!important;object-fit:contain!important;object-position:center center!important;
 transform:translate3d(0,0,0) translate(-50%,-50%);transform-origin:center center!important;
 transition:transform 300ms cubic-bezier(.22,.61,.36,1),opacity 220ms ease-out;
 backface-visibility:hidden!important;will-change:transform,opacity!important;pointer-events:none!important;
}
.photos-viewer img#photosViewerImage{z-index:1!important;opacity:1}
.photos-viewer img#photosViewerNextImage{z-index:2!important;opacity:0}
.photos-viewer-bar{z-index:5!important}

/* Controles nativos do visualizador de fotos. */
.photos-viewer{background:#050607!important;}
.photo-viewer-status{
 position:absolute!important;z-index:7!important;top:env(safe-area-inset-top)!important;left:0!important;right:0!important;
 height:27px!important;padding:3px 22px 0!important;display:flex!important;align-items:center!important;justify-content:space-between!important;
 color:#f5f5f5!important;font-size:12px!important;font-weight:600!important;letter-spacing:.1px!important;pointer-events:none!important;
}
.photo-viewer-status span{font-size:8px!important;letter-spacing:3px!important;opacity:.9!important}
.photos-viewer-bar{
 z-index:7!important;top:calc(env(safe-area-inset-top) + 25px)!important;height:62px!important;padding:0 15px!important;
 display:flex!important;align-items:center!important;gap:12px!important;
 background:linear-gradient(180deg,rgba(5,6,8,.72),rgba(5,6,8,.18))!important;
}
.photos-viewer-bar button{
 display:flex!important;align-items:center!important;justify-content:center!important;gap:8px!important;
 border:0!important;background:transparent!important;color:#f5f5f5!important;box-shadow:none!important;
}
.photos-viewer-bar .photo-viewer-back{width:42px!important;height:42px!important;flex:none!important;border-radius:50%!important}
.photos-viewer-bar .photo-viewer-back svg{width:24px!important;height:24px!important;fill:none!important;stroke:currentColor!important;stroke-width:2!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.photos-viewer-date-block{flex:1!important;min-width:0!important;display:flex!important;align-items:center!important;gap:7px!important;color:#f4f4f4!important;font-size:14px!important;white-space:nowrap!important}
.photos-viewer-date-block strong{font-size:14px!important;font-weight:600!important}
.photos-viewer-date-block>span{font-size:20px!important;color:#c8cbd0!important;line-height:1!important}
.photos-viewer-date-block time{font-size:12px!important;color:#c8cbd0!important;font-variant-numeric:tabular-nums!important}
.photos-viewer-bar .photo-viewer-share{height:40px!important;padding:0 7px!important;border-radius:20px!important;font-size:12px!important;font-weight:500!important;white-space:nowrap!important}
.photo-viewer-share svg{width:21px!important;height:21px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.photos-viewer-actions{
 position:absolute!important;z-index:8!important;left:0!important;right:0!important;bottom:calc(env(safe-area-inset-bottom) + 8px)!important;
 min-height:82px!important;padding:10px 8px 8px!important;display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;
 align-items:center!important;gap:3px!important;background:linear-gradient(0deg,rgba(8,9,11,.98),rgba(8,9,11,.82) 72%,rgba(8,9,11,0))!important;
}
.photos-viewer-actions button{
 min-width:0!important;height:66px!important;padding:4px 2px!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:6px!important;
 background:transparent!important;border:0!important;border-radius:12px!important;color:#f1f2f4!important;font-size:10px!important;line-height:13px!important;font-weight:500!important;white-space:nowrap!important;
}
.photos-viewer-actions button:active,.photos-viewer-bar button:active{background:rgba(255,255,255,.13)!important}
.photo-action-icon{width:28px!important;height:26px!important;display:grid!important;place-items:center!important}
.photo-action-icon svg{width:23px!important;height:23px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.photos-viewer img#photosViewerImage,.photos-viewer img#photosViewerNextImage{max-height:calc(100% - 205px)!important;max-width:calc(100% - 22px)!important}
@media(max-height:620px){
 .photos-viewer-actions{min-height:70px!important;bottom:calc(env(safe-area-inset-bottom) + 2px)!important}
 .photos-viewer-actions button{height:58px!important;gap:3px!important}
 .photos-viewer img#photosViewerImage,.photos-viewer img#photosViewerNextImage{max-height:calc(100% - 165px)!important}
}


/* Ajuste final do visualizador: enquadramento seguro, sem barra de status falsa. */
.photo-viewer-status{display:none!important}
.photos-viewer{
 --viewer-top-space:calc(env(safe-area-inset-top) + 74px);
 --viewer-bottom-space:calc(env(safe-area-inset-bottom) + 104px);
 background:#050607!important;
 overflow:hidden!important;
}
.photos-viewer-bar{
 top:env(safe-area-inset-top)!important;
 left:0!important;right:0!important;
 height:64px!important;min-height:64px!important;
 padding:0 14px!important;
 gap:10px!important;
 box-sizing:border-box!important;
 background:linear-gradient(180deg,rgba(5,6,8,.88),rgba(5,6,8,.28))!important;
}
.photos-viewer-date-block{
 flex:1 1 auto!important;
 min-width:0!important;
 display:flex!important;
 flex-wrap:wrap!important;
 align-content:center!important;
 align-items:baseline!important;
 column-gap:6px!important;
 row-gap:1px!important;
 white-space:normal!important;
 overflow:hidden!important;
}
.photos-viewer-date-block strong{
 display:block!important;
 color:#f4f4f4!important;
 font-size:14px!important;
 line-height:18px!important;
 font-weight:600!important;
 white-space:nowrap!important;
}
.photos-viewer-date-block>span{display:none!important}
.photos-viewer-date-block time{
 display:block!important;
 color:#c8cbd0!important;
 font-size:12px!important;
 line-height:16px!important;
 font-weight:400!important;
 white-space:nowrap!important;
}
.photos-viewer-bar .photo-viewer-share{
 flex:0 0 auto!important;
 max-width:116px!important;
 min-width:0!important;
 height:40px!important;
 padding:0 9px!important;
 font-size:12px!important;
}
.photos-viewer-actions{
 left:0!important;right:0!important;
 bottom:0!important;
 min-height:calc(82px + env(safe-area-inset-bottom))!important;
 padding:10px 8px calc(env(safe-area-inset-bottom) + 8px)!important;
 box-sizing:border-box!important;
 grid-template-columns:repeat(4,minmax(0,1fr))!important;
 gap:2px!important;
}
.photos-viewer-actions button{
 width:100%!important;
 min-width:0!important;
 height:62px!important;
 padding:3px 1px!important;
 gap:4px!important;
 font-size:10px!important;
 line-height:12px!important;
 white-space:normal!important;
 text-align:center!important;
 overflow-wrap:anywhere!important;
}
.photo-action-icon{flex:0 0 26px!important;width:26px!important;height:26px!important}
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 position:absolute!important;
 left:50%!important;
 top:calc(50% - 15px)!important;
 right:auto!important;bottom:auto!important;inset:auto!important;
 display:block!important;
 width:auto!important;height:auto!important;
 max-width:calc(100% - 24px)!important;
 max-height:calc(100% - var(--viewer-top-space) - var(--viewer-bottom-space))!important;
 margin:0!important;padding:0!important;
 object-fit:contain!important;object-position:center center!important;
 transform:translate3d(0,0,0) translate(-50%,-50%);
 transform-origin:center center!important;
}
@media(max-width:380px){
 .photos-viewer-bar{padding-left:10px!important;padding-right:10px!important;gap:7px!important}
 .photos-viewer-bar .photo-viewer-share{max-width:104px!important;padding:0 6px!important;font-size:11px!important}
 .photos-viewer-date-block strong{font-size:13px!important}
 .photos-viewer-date-block time{font-size:11px!important}
 .photos-viewer-actions{padding-left:4px!important;padding-right:4px!important;gap:0!important}
 .photos-viewer-actions button{font-size:9px!important}
}
@media(max-height:650px){
 .photos-viewer{--viewer-top-space:calc(env(safe-area-inset-top) + 66px);--viewer-bottom-space:calc(env(safe-area-inset-bottom) + 88px)}
 .photos-viewer img#photosViewerImage,.photos-viewer img#photosViewerNextImage{top:calc(50% - 11px)!important}
 .photos-viewer-actions{min-height:calc(70px + env(safe-area-inset-bottom))!important;padding-top:5px!important}
 .photos-viewer-actions button{height:56px!important}
}


/* Ajuste definitivo do enquadramento: cabeçalho, palco da imagem e ações
   ocupam linhas separadas. A foto é centralizada dentro do espaço realmente livre. */
.photos-viewer{
 display:grid!important;
 grid-template-columns:minmax(0,1fr)!important;
 grid-template-rows:calc(64px + env(safe-area-inset-top)) minmax(0,1fr) calc(82px + env(safe-area-inset-bottom))!important;
 align-items:stretch!important;justify-items:stretch!important;
 width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;
 overflow:hidden!important;box-sizing:border-box!important;background:#050607!important;
}
.photos-viewer[hidden]{display:none!important}
.photos-viewer-bar{
 position:relative!important;inset:auto!important;grid-row:1!important;grid-column:1!important;
 width:100%!important;height:calc(64px + env(safe-area-inset-top))!important;min-height:0!important;
 padding:env(safe-area-inset-top) 14px 0!important;margin:0!important;box-sizing:border-box!important;
 display:flex!important;align-items:center!important;gap:10px!important;z-index:5!important;
 background:linear-gradient(180deg,rgba(5,6,8,.92),rgba(5,6,8,.36))!important;
}
.photos-viewer-stage{
 position:relative!important;grid-row:2!important;grid-column:1!important;
 width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;
 overflow:hidden!important;touch-action:pan-y!important;contain:layout paint!important;
}
.photos-viewer img#photosViewerImage,
.photos-viewer img#photosViewerNextImage{
 position:absolute!important;left:50%!important;top:50%!important;right:auto!important;bottom:auto!important;inset:auto auto auto 50%!important;
 display:block!important;width:auto!important;height:auto!important;min-width:0!important;min-height:0!important;
 max-width:calc(100% - 24px)!important;max-height:calc(100% - 20px)!important;
 margin:0!important;padding:0!important;object-fit:contain!important;object-position:center center!important;
 transform:translate3d(0,0,0) translate(-50%,-50%);transform-origin:center center!important;
 transition:transform 300ms cubic-bezier(.22,.61,.36,1),opacity 220ms ease-out;
 backface-visibility:hidden!important;will-change:transform,opacity!important;pointer-events:none!important;
}
.photos-viewer img#photosViewerImage{z-index:1!important;opacity:1}
.photos-viewer img#photosViewerNextImage{z-index:2!important;opacity:0}
.photos-viewer-actions{
 position:relative!important;inset:auto!important;grid-row:3!important;grid-column:1!important;
 width:100%!important;height:calc(82px + env(safe-area-inset-bottom))!important;min-height:0!important;
 margin:0!important;padding:7px 8px env(safe-area-inset-bottom)!important;box-sizing:border-box!important;
 display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;align-items:center!important;gap:2px!important;
 z-index:6!important;background:linear-gradient(0deg,rgba(8,9,11,.99),rgba(8,9,11,.88))!important;
}
.photos-viewer-date-block,
.photos-viewer-date-block strong,
.photos-viewer-meta-line,
.photos-viewer-meta-line time,
.photos-viewer-meta-line span{
 font-family:Roboto,Arial,sans-serif!important;font-variant:normal!important;font-variant-emoji:text!important;
 font-variant-numeric:lining-nums tabular-nums!important;letter-spacing:normal!important;
}
.photos-viewer-date-block{display:flex!important;flex:1 1 auto!important;min-width:0!important;flex-direction:column!important;align-items:flex-start!important;justify-content:center!important;gap:2px!important;white-space:normal!important;overflow:hidden!important}
.photos-viewer-date-block strong{display:block!important;font-size:14px!important;line-height:18px!important;font-weight:600!important;color:#f4f4f4!important;white-space:nowrap!important}
.photos-viewer-meta-line{display:flex!important;align-items:center!important;gap:8px!important;min-width:0!important;color:#c8cbd0!important;font-size:12px!important;line-height:16px!important;white-space:nowrap!important}
.photos-viewer-meta-line time,.photos-viewer-meta-line span{display:inline-block!important;margin:0!important;padding:0!important;color:#c8cbd0!important;font-size:12px!important;line-height:16px!important;font-weight:400!important;white-space:nowrap!important}
.photos-viewer-actions button{font-family:Roboto,Arial,sans-serif!important;font-variant:normal!important;font-variant-emoji:text!important;font-variant-numeric:lining-nums tabular-nums!important}
@media(max-height:620px){
 .photos-viewer{grid-template-rows:calc(58px + env(safe-area-inset-top)) minmax(0,1fr) calc(72px + env(safe-area-inset-bottom))!important}
 .photos-viewer-bar{height:calc(58px + env(safe-area-inset-top))!important}
 .photos-viewer-actions{height:calc(72px + env(safe-area-inset-bottom))!important;padding-top:3px!important}
 .photos-viewer-actions button{height:56px!important}
}


/* Centralização final do visualizador: a imagem usa todo o palco como canvas.
   object-fit:contain centraliza o bitmap sem depender do tamanho intrínseco. */
.photos-viewer-stage{
 position:relative!important;
 display:block!important;
 width:100%!important;height:100%!important;
 min-width:0!important;min-height:0!important;
 overflow:hidden!important;
}
.photos-viewer-stage img#photosViewerImage,
.photos-viewer-stage img#photosViewerNextImage{
 position:absolute!important;
 inset:0!important;
 display:block!important;
 width:100%!important;height:100%!important;
 min-width:0!important;min-height:0!important;
 max-width:none!important;max-height:none!important;
 margin:0!important;padding:0!important;
 object-fit:contain!important;
 object-position:50% 50%!important;
 transform:translate3d(0,0,0)!important;
 transform-origin:50% 50%!important;
}
.photos-viewer-stage img#photosViewerImage{z-index:1!important;opacity:1}
.photos-viewer-stage img#photosViewerNextImage{z-index:2!important;opacity:0}
@media(prefers-reduced-motion:reduce){
 .photos-viewer-stage img#photosViewerImage,
 .photos-viewer-stage img#photosViewerNextImage{transition:none!important}
}

/* Compartilhar: largura natural para o rótulo não escapar do botão. */
.photos-viewer-bar .photo-viewer-share{
 width:clamp(104px,30vw,116px)!important;
 min-width:0!important;
 max-width:116px!important;
 flex:0 0 auto!important;
 display:flex!important;
 flex-direction:row!important;
 align-items:center!important;
 justify-content:center!important;
 gap:7px!important;
 padding:0 8px!important;
 box-sizing:border-box!important;
 overflow:hidden!important;
 white-space:nowrap!important;
}
.photos-viewer-bar .photo-viewer-share svg{
 flex:0 0 19px!important;
 width:19px!important;height:19px!important;
}
.photos-viewer-bar .photo-viewer-share span{
 display:block!important;
 min-width:0!important;
 overflow:hidden!important;
 text-overflow:clip!important;
 white-space:nowrap!important;
 font-size:11px!important;
 line-height:14px!important;
}
@media(max-width:350px){
 .photos-viewer-bar{gap:7px!important;padding-left:8px!important;padding-right:8px!important}
 .photos-viewer-bar .photo-viewer-share{width:104px!important;padding:0 6px!important;gap:5px!important}
 .photos-viewer-bar .photo-viewer-share span{font-size:10px!important}
}

/* Abertura dos aplicativos: ícone central por um instante, seguido da tela real. */
.app-launch-underlay{
 opacity:0!important;
 transition:opacity .22s cubic-bezier(.2,.75,.25,1)!important;
}
.app-launch-underlay.app-launch-ready{opacity:1!important}
.app-launch-splash{
 position:absolute;inset:0;z-index:1000;display:flex;flex-direction:column;
 align-items:center;justify-content:center;gap:15px;
 background:#0b0908;color:#f2f2f4;
 opacity:0;transform:translateZ(0);
 transition:opacity .19s ease,background-color .19s ease;
 pointer-events:auto;user-select:none;-webkit-user-select:none;
}
.app-launch-splash.is-visible{opacity:1}
.app-launch-splash[data-app="settings"] .app-icon{background:#303a4b!important}
.app-launch-splash[data-app="files"] .app-icon{background:transparent!important;box-shadow:0 8px 30px rgba(0,0,0,.24)!important}
.app-launch-splash .app-icon{
 width:88px!important;height:88px!important;min-width:88px!important;min-height:88px!important;
 border-radius:22px!important;opacity:0;transform:scale(.88);
 box-shadow:0 8px 30px rgba(0,0,0,.24),inset 0 0 0 1px rgba(255,255,255,.10)!important;
 transition:opacity .18s ease,transform .24s cubic-bezier(.2,.8,.2,1);
}
/* A logo do Bloco de Notas precisa preencher o contêiner do splash,
   assim como no ícone da tela inicial, sem aparecer ampliada/cortada. */
.app-launch-splash .app-icon .notes-app-logo{
 display:block!important;width:100%!important;height:100%!important;
 max-width:none!important;max-height:none!important;object-fit:cover!important;
 object-position:center!important;flex:none!important;
}
.app-launch-splash.is-visible .app-icon{opacity:1;transform:scale(1)}
.app-launch-name{
 max-width:76%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
 color:rgba(245,245,247,.88);font-size:14px;line-height:20px;font-weight:500;
 letter-spacing:.1px;opacity:0;transform:translateY(3px);
 transition:opacity .18s ease .035s,transform .2s ease .035s;
}
.app-launch-splash.is-visible .app-launch-name{opacity:1;transform:translateY(0)}
.app-launch-splash.is-leaving{opacity:0;transition:opacity .2s ease}
.app-launch-splash.is-leaving .app-icon{opacity:.9;transform:scale(.96)}
@media(prefers-reduced-motion:reduce){
 .app-launch-splash,.app-launch-splash .app-icon,.app-launch-name,.app-launch-underlay{transition:none!important}
}


/* Google Fotos — refinamento visual e linha do tempo */
.photos-toolbar{height:calc(70px + env(safe-area-inset-top));padding:env(safe-area-inset-top) 15px 0;gap:8px;background:#111214}



.photos-toolbar-action{width:38px;height:38px;color:#e3e5e8}
.photos-avatar{width:37px;height:37px;flex:none;border:1px solid rgba(255,255,255,.12);background:linear-gradient(145deg,#596f91,#35445d);font-size:15px;font-weight:500}
.photos-avatar:after{width:12px;height:12px;background:#34a853;border:2px solid #111214}
.photos-shortcuts{gap:8px;padding:4px 16px 17px}
.photos-chip{height:48px;gap:11px;padding:0 13px;border:1px solid #3b3e43;border-radius:16px;background:#1a1b1f;color:#e7e9ed;font-size:13px}
.photos-chip svg{width:19px;height:19px;stroke:#d9dce2}
.photos-chip-thumb{width:29px;height:29px}
.photos-content--timeline{padding:0 0 16px}
.photos-content--timeline .photos-day-section{margin:0 0 17px}
.photos-day-title{margin:13px 16px 9px;color:#e8eaed;font-size:15px;line-height:20px;font-weight:600;letter-spacing:.05px}
.photos-content--timeline .photos-grid,
.photos-content--search .photos-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:2px;row-gap:2px;align-content:start}
.photos-content--timeline .photos-album.photo-tile,
.photos-content--search .photos-album.photo-tile{position:relative;display:block;min-width:0;overflow:hidden;padding:0;border-radius:2px;background:#1b1d21}
.photos-content--timeline .photos-album-cover,
.photos-content--search .photos-album-cover{position:relative;width:100%;aspect-ratio:1/1;border-radius:2px;overflow:hidden;background:#202226}
.photos-content--timeline .photos-album-cover img,
.photos-content--search .photos-album-cover img{width:100%;height:100%;object-fit:cover;display:block}
.photos-content--timeline .photos-album-name{display:none}
.photos-content--search .photos-album-name{display:block;margin:7px 5px 9px;color:#d8dbe1;font-size:11px;line-height:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.photo-favorite-mark{position:absolute;top:6px;right:6px;width:23px;height:23px;display:grid;place-items:center;border-radius:50%;background:rgba(20,21,24,.62);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);color:#fff}
.photo-favorite-mark svg{width:13px;height:13px;fill:#fff;stroke:#fff;stroke-width:1.4}
.photos-content--albums{padding:8px 16px 20px}
.photos-content--albums .photos-albums{column-gap:12px;row-gap:21px}
.photos-content--albums .photos-album-cover{border-radius:16px;aspect-ratio:1.08/1}
.photos-content--albums .photos-album-name{margin:9px 2px 3px;font-size:14px;line-height:19px;font-weight:500}
.photos-content--albums .photos-album-count{margin:0 2px;font-size:12px;color:#9da2aa}
.photos-nav{height:75px;background:#191a1e;border-top:1px solid rgba(255,255,255,.035);box-shadow:0 -5px 18px rgba(0,0,0,.12)}
.photos-nav button{font-size:11px;font-weight:500}
.photos-nav-icon{width:48px;height:29px}
.photos-nav button.active .photos-nav-icon{background:#3c414a;color:#f2f4f7}
@media(max-width:370px){
 .photos-toolbar{gap:5px;padding-left:10px;padding-right:10px}


 .photos-toolbar-action{width:35px;height:35px}
 .photos-avatar{width:35px;height:35px}
 .photos-chip{padding:0 10px;gap:8px;font-size:12px}
}

/* Mantém as ações no canto direito após remover o título e a marca. */
.photos-back + .photos-toolbar-action{margin-left:auto}


/* Relógio — reconstrução das cinco abas com visual Android escuro */
.clock-app{background:#121212!important;color:#e8e8e8!important;color-scheme:dark!important;font-family:Roboto,"Segoe UI",Arial,sans-serif!important}
.clock-toolbar{height:calc(68px + env(safe-area-inset-top))!important;min-height:calc(68px + env(safe-area-inset-top))!important;flex:none!important;display:flex!important;align-items:center!important;justify-content:flex-start!important;gap:14px!important;padding:env(safe-area-inset-top) 16px 0 17px!important;background:#121212!important;border:0!important}
.clock-back-button{width:42px!important;height:42px!important;flex:none!important;display:grid!important;place-items:center!important;padding:0!important;border:0!important;border-radius:50%!important;background:transparent!important;color:#e2e2e2!important}
.clock-back-button:active{background:#303030!important}
.clock-back-button svg{width:24px!important;height:24px!important;fill:none!important;stroke:currentColor!important;stroke-width:2!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.clock-toolbar-title{min-width:0!important;color:#e5e5e5!important;font-size:22px!important;line-height:1.2!important;font-weight:400!important;letter-spacing:-.35px!important}
.clock-more-button{width:42px!important;height:42px!important;flex:none!important;display:grid!important;place-items:center!important;margin-left:auto!important;padding:0!important;border:0!important;border-radius:50%!important;background:transparent!important;color:#d1d1d1!important}
.clock-more-button:active{background:#2c2c2c!important}
.clock-more-button svg{width:24px!important;height:24px!important;fill:currentColor!important;stroke:none!important}
.clock-stage{position:relative!important;flex:1!important;min-height:0!important;overflow:auto!important;background:#121212!important;color:#e8e8e8!important;scrollbar-width:none!important}
.clock-stage::-webkit-scrollbar{display:none!important}
.clock-nav{height:calc(91px + env(safe-area-inset-bottom))!important;min-height:calc(91px + env(safe-area-inset-bottom))!important;flex:none!important;display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr))!important;align-items:center!important;padding:5px 4px calc(env(safe-area-inset-bottom) + 5px)!important;background:#202124!important;border-top:1px solid #242528!important}
.clock-nav-item{height:74px!important;min-width:0!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:5px!important;padding:0 2px!important;border:0!important;border-radius:0!important;background:transparent!important;color:#b7b7b7!important;overflow:hidden!important}
.clock-nav-icon{width:54px!important;height:38px!important;flex:none!important;display:grid!important;place-items:center!important;border-radius:22px!important;color:inherit!important;background:transparent!important;transition:background .12s ease!important}
.clock-nav-icon svg{width:25px!important;height:25px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.9!important;stroke-linecap:round!important;stroke-linejoin:round!important}
.clock-nav-label{display:block!important;width:100%!important;max-width:100%!important;overflow:hidden!important;text-overflow:ellipsis!important;white-space:nowrap!important;color:inherit!important;font-size:11px!important;line-height:15px!important;font-weight:500!important;letter-spacing:-.15px!important;text-align:center!important}
.clock-nav-item.selected{color:#eeeeee!important}
.clock-nav-item.selected .clock-nav-icon{background:#414247!important}
.clock-nav-item:active .clock-nav-icon{background:#36383c!important}
.clock-stopwatch-panel{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:flex-start!important;padding:0 22px 18px!important;overflow:hidden!important}
.clock-stopwatch-readout{width:100%!important;margin-top:clamp(66px,13vh,125px)!important;color:#eeeeee!important;font-size:clamp(76px,24vw,142px)!important;line-height:1!important;font-weight:300!important;letter-spacing:-4.5px!important;text-align:center!important;font-variant-numeric:tabular-nums!important;white-space:nowrap!important}
.clock-lap-list{width:100%!important;max-width:390px!important;max-height:24vh!important;margin-top:26px!important;overflow-x:hidden!important;overflow-y:auto!important;overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;touch-action:pan-y!important;scrollbar-width:none!important;-ms-overflow-style:none!important}
.clock-lap-list::-webkit-scrollbar{display:none!important;width:0!important;height:0!important;background:transparent!important}
.clock-lap-list::-webkit-scrollbar-thumb,.clock-lap-list::-webkit-scrollbar-track{display:none!important;background:transparent!important}
.clock-lap-row{min-height:40px!important;display:grid!important;grid-template-columns:1fr auto auto!important;align-items:center!important;gap:15px!important;border-top:1px solid #303030!important;color:#bdbdbd!important;font-size:13px!important;font-variant-numeric:tabular-nums!important}
.clock-lap-row b{font-weight:500!important;color:#f0f0f0!important}
.clock-lap-row span:last-child{min-width:64px!important;text-align:right!important;color:#999!important}
.clock-stopwatch-actions{width:min(100%,360px)!important;display:flex!important;flex-direction:column!important;align-items:center!important;gap:12px!important;margin:auto auto clamp(30px,7.5vh,88px)!important;padding-top:20px!important}
.clock-stopwatch-primary,.clock-stopwatch-reset{width:min(86%,330px)!important;height:66px!important;min-height:66px!important;border:0!important;border-radius:40px!important;font-size:19px!important;font-weight:500!important;letter-spacing:-.25px!important;box-shadow:none!important}
.clock-stopwatch-primary{background:#bdbdbd!important;color:#171717!important}
.clock-stopwatch-primary:active{background:#d0d0d0!important;transform:scale(.985)!important}
.clock-stopwatch-reset{background:#353535!important;color:#e3e3e3!important}
.clock-stopwatch-reset:active{background:#454545!important;transform:scale(.985)!important}
.clock-stopwatch-lap{height:36px!important;padding:0 18px!important;border:0!important;border-radius:18px!important;background:transparent!important;color:#bdbdbd!important;font-size:13px!important}
.clock-stopwatch-lap:disabled,.clock-stopwatch-reset:disabled{opacity:.45!important}
.clock-world-panel{display:flex!important;flex-direction:column!important;align-items:center!important;padding:0 25px 22px!important;overflow:hidden!important}
.clock-local-time{margin-top:clamp(65px,13vh,125px)!important;color:#ededed!important;font-size:clamp(78px,22vw,130px)!important;line-height:1!important;font-weight:300!important;letter-spacing:-4px!important;font-variant-numeric:tabular-nums!important;white-space:nowrap!important}
.clock-local-date{margin-top:22px!important;color:#d0d0d0!important;font-size:17px!important;line-height:24px!important;font-weight:400!important}
.clock-world-list{width:100%!important;max-width:440px!important;margin-top:auto!important;margin-bottom:auto!important;padding-top:34px!important}
.clock-empty-world{padding:22px 0!important;color:#dedede!important;font-size:27px!important;font-weight:400!important;text-align:center!important}
.clock-city-row{min-height:78px!important;display:flex!important;align-items:center!important;gap:12px!important;border-bottom:1px solid #303030!important}
.clock-city-copy{flex:1!important;min-width:0!important;display:flex!important;flex-direction:column!important;gap:4px!important}
.clock-city-copy strong{color:#eeeeee!important;font-size:16px!important;font-weight:500!important}
.clock-city-copy span{overflow:hidden!important;text-overflow:ellipsis!important;white-space:nowrap!important;color:#969696!important;font-size:12px!important}
.clock-city-time{color:#eeeeee!important;font-size:29px!important;font-weight:300!important;font-variant-numeric:tabular-nums!important}
.clock-city-remove{width:32px!important;height:32px!important;border:0!important;border-radius:50%!important;background:transparent!important;color:#9c9c9c!important;font-size:24px!important}
.clock-world-add{position:absolute!important;right:25px!important;bottom:26px!important;width:min(22vw,100px)!important;height:min(22vw,100px)!important;display:grid!important;place-items:center!important;border:0!important;border-radius:30px!important;background:#a1a1a1!important;color:#111!important;font-size:48px!important;font-weight:300!important;box-shadow:none!important}
.clock-world-add:active{background:#bcbcbc!important;transform:scale(.97)!important}
.clock-picker-backdrop{position:absolute!important;inset:0!important;z-index:25!important;display:flex!important;align-items:center!important;justify-content:center!important;padding:24px!important;background:rgba(0,0,0,.58)!important}
.clock-picker-card{width:100%!important;max-width:360px!important;padding:23px!important;border:1px solid #3b3b3b!important;border-radius:22px!important;background:#242424!important;box-shadow:0 14px 40px rgba(0,0,0,.5)!important}
.clock-picker-card h2{margin:0 0 18px!important;color:#f0f0f0!important;font-size:20px!important;font-weight:500!important}
.clock-picker-card select{width:100%!important;height:50px!important;padding:0 13px!important;border:1px solid #484848!important;border-radius:12px!important;background:#303030!important;color:#f2f2f2!important;font:inherit!important;color-scheme:dark!important}
.clock-picker-actions{display:flex!important;justify-content:flex-end!important;gap:10px!important;margin-top:20px!important}
.clock-picker-actions button{height:42px!important;padding:0 16px!important;border:0!important;border-radius:22px!important;background:transparent!important;color:#ddd!important;font-size:14px!important}
.clock-picker-actions button.primary{background:#bdbdbd!important;color:#151515!important}
.clock-alarm-panel{padding:22px 24px 30px!important}
.clock-section-heading{margin:4px 0 17px!important;color:#e8e8e8!important;font-size:17px!important;font-weight:500!important}
.clock-alarm-form{display:flex!important;align-items:center!important;gap:10px!important;padding:12px!important;margin-bottom:20px!important;border:1px solid #333!important;border-radius:18px!important;background:#1b1b1b!important}
.clock-alarm-form input{flex:1!important;min-width:0!important;height:48px!important;padding:0 12px!important;border:1px solid #414141!important;border-radius:12px!important;background:#292929!important;color:#f3f3f3!important;color-scheme:dark!important;font-size:18px!important}
.clock-small-action{height:46px!important;flex:none!important;padding:0 17px!important;border:0!important;border-radius:24px!important;background:#bdbdbd!important;color:#171717!important;font-size:14px!important;font-weight:500!important}
.clock-alarm-row{min-height:76px!important;display:grid!important;grid-template-columns:1fr auto!important;grid-template-rows:auto auto!important;align-content:center!important;column-gap:12px!important;padding:13px 5px!important;border-bottom:1px solid #303030!important}
.clock-alarm-time{grid-column:1!important;grid-row:1!important;color:#f0f0f0!important;font-size:28px!important;font-weight:300!important;font-variant-numeric:tabular-nums!important}
.clock-alarm-meta{grid-column:1!important;grid-row:2!important;margin-top:2px!important;color:#999!important;font-size:12px!important}
.clock-alarm-row input{grid-column:2!important;grid-row:1/3!important;justify-self:end!important;width:42px!important;height:24px!important;accent-color:#bdbdbd!important}
.clock-empty-state{padding:34px 8px!important;color:#aaa!important;text-align:center!important;font-size:14px!important}
.clock-timer-panel{display:flex!important;flex-direction:column!important;align-items:center!important;padding:0 24px 36px!important}
.clock-timer-readout{margin-top:clamp(80px,17vh,155px)!important;color:#ededed!important;font-size:clamp(76px,18vw,112px)!important;line-height:1!important;font-weight:300!important;letter-spacing:-4px!important;font-variant-numeric:tabular-nums!important}
.clock-timer-caption{margin-top:15px!important;color:#969696!important;font-size:11px!important;font-weight:600!important;letter-spacing:1.8px!important}
.clock-timer-setup{width:100%!important;max-width:340px!important;display:flex!important;align-items:flex-end!important;gap:10px!important;margin-top:auto!important;padding-bottom:clamp(35px,8vh,90px)!important}
.clock-timer-setup label{flex:1!important;display:flex!important;flex-direction:column!important;gap:7px!important;color:#aaa!important;font-size:12px!important}
.clock-timer-setup input{width:100%!important;height:50px!important;padding:0 12px!important;border:1px solid #444!important;border-radius:12px!important;background:#242424!important;color:#f2f2f2!important;font-size:18px!important;color-scheme:dark!important}
.clock-timer-setup .clock-small-action{height:50px!important;padding:0 13px!important;white-space:nowrap!important}
.clock-timer-actions{width:100%!important;max-width:340px!important;display:flex!important;align-items:center!important;justify-content:center!important;gap:10px!important;margin-top:auto!important;padding-bottom:clamp(40px,9vh,100px)!important}
.clock-timer-actions button{height:56px!important;padding:0 17px!important;border:0!important;border-radius:30px!important;font-size:14px!important;font-weight:500!important}
.clock-timer-primary{background:#bdbdbd!important;color:#171717!important;min-width:120px!important}
.clock-timer-secondary{background:#353535!important;color:#e4e4e4!important}
.clock-sleep-panel{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:flex-start!important;padding:clamp(24px,5vh,52px) 23px 25px!important;text-align:center!important}
.clock-sleep-panel h1{max-width:480px!important;margin:0!important;color:#e9e9e9!important;font-size:clamp(22px,5.1vw,30px)!important;line-height:1.34!important;font-weight:400!important;letter-spacing:-.35px!important}
.clock-sleep-panel p{max-width:460px!important;margin:clamp(27px,5vh,52px) 0 0!important;color:#b8b8b8!important;font-size:clamp(15px,3.7vw,19px)!important;line-height:1.48!important;font-weight:400!important}
.clock-sleep-art{width:min(88%,420px)!important;max-height:34vh!important;flex:none!important;margin:clamp(34px,7vh,76px) auto 25px!important;color:#d6d6d6!important}
.clock-sleep-start{width:140px!important;height:58px!important;min-height:58px!important;margin:clamp(10px,3vh,28px) auto 0!important;border:0!important;border-radius:32px!important;background:#f1f1f1!important;color:#171717!important;font-size:17px!important;font-weight:400!important}
.clock-sleep-start:active{background:#d8d8d8!important;transform:scale(.98)!important}
.clock-sleep-cancel{height:42px!important;margin-top:10px!important;padding:0 18px!important;border:0!important;border-radius:22px!important;background:transparent!important;color:#bbb!important;font-size:14px!important}
.clock-sleep-times{width:100%!important;max-width:340px!important;display:grid!important;grid-template-columns:1fr 1fr!important;gap:12px!important;margin-top:32px!important;text-align:left!important}
.clock-sleep-times label{display:flex!important;flex-direction:column!important;gap:8px!important;color:#aaa!important;font-size:13px!important}
.clock-sleep-times input{width:100%!important;height:52px!important;padding:0 12px!important;border:1px solid #454545!important;border-radius:13px!important;background:#252525!important;color:#f1f1f1!important;font-size:18px!important;color-scheme:dark!important}
.clock-sleep-summary{display:grid!important;grid-template-columns:1fr 1fr!important;gap:8px 20px!important;width:100%!important;max-width:320px!important;margin:0 auto!important;text-align:center!important}
.clock-sleep-summary span{color:#999!important;font-size:13px!important}
.clock-sleep-summary strong{color:#eee!important;font-size:24px!important;font-weight:400!important}
.clock-menu-layer{position:absolute!important;inset:0!important;z-index:30!important;background:transparent!important}
.clock-menu-card{position:absolute!important;right:12px!important;top:calc(env(safe-area-inset-top) + 54px)!important;min-width:190px!important;padding:7px!important;border:1px solid #414141!important;border-radius:13px!important;background:#292929!important;box-shadow:0 12px 30px rgba(0,0,0,.45)!important}
.clock-menu-card button{width:100%!important;min-height:46px!important;padding:0 13px!important;border:0!important;border-radius:8px!important;background:transparent!important;color:#eee!important;text-align:left!important;font-size:14px!important}
.clock-menu-card button:active{background:#3b3b3b!important}
@media(max-height:740px){
 .clock-stopwatch-readout,.clock-local-time{margin-top:clamp(34px,7vh,65px)!important;font-size:clamp(62px,15vw,88px)!important}
 .clock-stopwatch-actions{margin-bottom:22px!important;gap:9px!important}
 .clock-stopwatch-primary,.clock-stopwatch-reset{height:56px!important;min-height:56px!important}
 .clock-world-add{width:66px!important;height:66px!important;border-radius:23px!important;font-size:38px!important}
 .clock-sleep-panel{padding-top:18px!important}
 .clock-sleep-panel p{margin-top:20px!important}
 .clock-sleep-art{max-height:27vh!important;margin:22px auto 12px!important}
 .clock-sleep-start{height:52px!important;min-height:52px!important;margin-top:10px!important}
}
@media(max-width:380px){
 .clock-nav-label{font-size:10px!important}
 .clock-stopwatch-readout{letter-spacing:-3.4px!important}
 .clock-stopwatch-primary,.clock-stopwatch-reset{width:90%!important}
 .clock-timer-setup{gap:7px!important}
 .clock-timer-setup .clock-small-action{padding:0 10px!important;font-size:12px!important}
}


/* V50: Datas do app Fotos sempre usam glifos de texto, nunca apresentação emoji.
   O app inteiro herda font-variant-emoji:emoji; esta exceção corrige os cabeçalhos. */
.photos-app .photos-day-title,
.photos-app #photoViewerDate,
.photos-app .photos-viewer-date-block strong {
  font-family:Roboto,Arial,sans-serif!important;
  font-variant:normal!important;
  font-variant-emoji:text!important;
  font-variant-numeric:lining-nums tabular-nums!important;
  font-feature-settings:"tnum" 1!important;
}

/* V52: Ao tocar na foto, esmaece os controles; Voltar permanece sempre visível. */
.photos-viewer .photos-viewer-date-block,
.photos-viewer .photo-viewer-share,
.photos-viewer .photos-viewer-actions {
  opacity:1;
  transition:opacity .24s cubic-bezier(.2,.8,.2,1)!important;
}
.photos-viewer.controls-hidden .photos-viewer-date-block,
.photos-viewer.controls-hidden .photo-viewer-share,
.photos-viewer.controls-hidden .photos-viewer-actions {
  opacity:0!important;
  pointer-events:none!important;
}
.photos-viewer.controls-hidden .photo-viewer-back {
  opacity:1!important;
  pointer-events:auto!important;
}

/* Tela de entrada: wallpaper independente, com sombra suave e controles próprios. */
.force-lock{position:absolute!important;inset:0!important;z-index:1200!important;isolation:isolate!important;overflow:hidden!important;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:calc(env(safe-area-inset-top) + 34px) 22px calc(env(safe-area-inset-bottom) + 24px);background:#0b0908!important;background-image:none!important;color:#fff;text-align:center;opacity:1;backdrop-filter:none!important;-webkit-backdrop-filter:none!important}
@keyframes dfbForceUnlock{0%{opacity:1;transform:translate3d(0,0,0) scale(1)}55%{opacity:.76;transform:translate3d(0,-3px,0) scale(1.015)}100%{opacity:0;transform:translate3d(0,-8px,0) scale(1.035)}}
.force-lock.is-unlocking{animation:dfbForceUnlock .48s cubic-bezier(.2,.72,.25,1) forwards!important;will-change:opacity,transform!important;pointer-events:none!important}
@media(prefers-reduced-motion:reduce){.force-lock.is-unlocking{animation-duration:.12s!important}}
.force-lock[hidden]{display:none!important}
#screen.force-lock-active #home{display:none!important;visibility:hidden!important;opacity:0!important;pointer-events:none!important}
#screen.force-lock-active > .wallpaper{visibility:hidden!important}
.force-lock-wallpaper{position:absolute!important;inset:0!important;z-index:0!important;display:block!important;width:100%!important;height:100%!important;visibility:visible!important;opacity:1!important;pointer-events:none!important}
.force-lock-dim{position:absolute!important;inset:0!important;z-index:1!important;background:rgba(0,0,0,.56)!important;pointer-events:none!important;transition:background .18s ease}
.force-lock.keyboard-active .force-lock-dim{background:rgba(0,0,0,.68)!important}
.force-lock-top-lock,.force-lock-prompt,.force-lock-clock,.force-lock-date,.force-lock-entry,.force-lock-emergency{position:relative!important;z-index:2!important}
.force-lock-top-lock{position:absolute!important;left:50%!important;top:calc(env(safe-area-inset-top) + 42px)!important;transform:translateX(-50%)!important;order:1!important;width:auto;height:auto;display:grid;place-items:center;margin:0!important;border:0!important;border-radius:0!important;background:none!important;background-color:transparent!important;background-image:none!important;box-shadow:none!important;color:#fff}
.force-lock-top-lock::before,.force-lock-top-lock::after{content:none!important;display:none!important}
.force-lock-top-lock svg{width:29px;height:29px;display:block;background:transparent!important;background-color:transparent!important;box-shadow:none!important}
.force-lock-prompt{position:absolute!important;left:50%!important;top:calc(env(safe-area-inset-top) + 94px)!important;transform:translateX(-50%)!important;order:2!important;margin:0!important;color:rgba(255,255,255,.92);font-size:14px;font-weight:500;letter-spacing:.15px;text-shadow:0 2px 12px rgba(0,0,0,.48);white-space:nowrap!important}
.force-lock-clock{order:3!important;margin-top:clamp(34px,7vh,58px);font-size:clamp(50px,13vw,66px);line-height:1;font-weight:300;letter-spacing:-2.5px;font-variant-numeric:tabular-nums;color:#fff;text-shadow:0 3px 18px rgba(0,0,0,.48)}
.force-lock-date{order:4!important;margin-top:9px;color:rgba(255,255,255,.86);font-size:13px;font-weight:400;text-shadow:0 2px 10px rgba(0,0,0,.5)}
.force-lock-clock,.force-lock-date{display:none!important}
.force-lock-entry{position:absolute!important;left:50%!important;top:calc(43% - var(--force-lock-keyboard-shift,0px))!important;transform:translate(-50%,-50%)!important;transition:top .24s cubic-bezier(.2,.8,.2,1)!important;will-change:top;order:5!important;width:min(260px,78vw)!important;margin:0!important;display:flex;flex-direction:column;align-items:center}
.force-lock-form{width:100%;margin:0;padding:0;display:block;background:transparent;border:0;box-shadow:none}
.force-lock-field{position:relative;width:100%;height:54px;border:1px solid rgba(255,255,255,.17)!important;border-radius:28px!important;background:rgba(255,255,255,.085)!important;box-shadow:0 6px 18px rgba(0,0,0,.20),inset 0 1px 0 rgba(255,255,255,.075)!important;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);overflow:hidden!important;clip-path:inset(0 round 28px)}
#forceLock #forceLockForm input#forceLockCode{appearance:none!important;-webkit-appearance:none!important;display:block!important;box-sizing:border-box!important;width:100%!important;height:54px!important;min-height:54px!important;margin:0!important;padding:0 20px!important;border:0!important;border-radius:28px!important;-webkit-border-radius:28px!important;clip-path:inset(0 round 28px)!important;outline:0!important;background:transparent!important;background-color:transparent!important;background-image:none!important;box-shadow:none!important;color:#fff!important;font-size:16px!important;letter-spacing:2px;text-align:left;caret-color:#fff;color-scheme:dark}
#forceLock #forceLockForm input#forceLockCode:focus{border:0!important;background:transparent!important}
#forceLock #forceLockForm input#forceLockCode::-ms-reveal{display:none}
.force-lock-eye{position:absolute;right:7px;top:7px;width:40px;height:40px;margin:0!important;display:grid;place-items:center;padding:0;border:0;border-radius:50%;background:transparent;color:rgba(255,255,255,.90);cursor:pointer}
.force-lock-eye:active{background:rgba(255,255,255,.12)}
.force-lock-eye svg{width:21px;height:21px;display:block}
.force-lock-emergency{position:absolute!important;left:50%!important;top:auto!important;bottom:calc(env(safe-area-inset-bottom) + 24px)!important;transform:translateX(-50%)!important;order:6!important;min-width:104px;height:32px;margin:0!important;padding:0 16px;border:0!important;border-radius:9999px;background:rgba(12,11,10,.84)!important;color:rgba(255,255,255,.90);font-size:11px;font-weight:500;letter-spacing:.1px;box-shadow:0 3px 12px rgba(0,0,0,.24)}
.force-lock-emergency:active{background:rgba(8,7,6,.96)!important}

/* V53 — Notas: papel mineral quente e navegação com movimento de app nativo. */
.notes-app,
.note-editor{
 background:#efede7!important;
 color:#292d33!important;
 color-scheme:light!important;
}
.notes-toolbar,
.editor-toolbar{
 background:#f4f1ea!important;
 border-bottom:1px solid #e2ddd3!important;
}
.notes-toolbar-title{color:#30343a!important}
.notes-icon-btn,
.editor-toolbar .notes-icon-btn{color:#666c73!important}
.notes-icon-btn:active,
.editor-tool:active{background:#e7e2d9!important}
.notes-scroll,
.editor-content{background:#efede7!important}
.notes-heading{color:#292e35!important}
.notes-search{
 background:#e4e0d7!important;
 border:1px solid #ddd8ce!important;
 color:#77766f!important;
 box-shadow:inset 0 1px 1px rgba(44,39,31,.025)!important;
}
.notes-search svg{stroke:#77766f!important}
.notes-search input{color:#30343a!important}
.notes-search input::placeholder{color:#89877f!important}
#noteCards{
 display:flex!important;
 flex-direction:column!important;
 gap:10px!important;
 padding:0 0 24px!important;
 background:transparent!important;
}
#noteCards .note-card{
 display:block!important;
 margin:0!important;
 padding:16px 16px 14px!important;
 border:1px solid #e2ddd3!important;
 border-radius:15px!important;
 background:#f8f6f0!important;
 box-shadow:0 2px 8px rgba(47,42,33,.045)!important;
 transition:transform .16s cubic-bezier(.2,.8,.2,1),background .16s ease!important;
}
#noteCards .note-card:active{
 transform:scale(.992)!important;
 background:#f0ece3!important;
}
#noteCards .note-card-title{color:#30343a!important}
#noteCards .note-card-preview{color:#686e75!important}
#noteCards .note-card-meta{
 color:#8a8982!important;
 border-color:#e9e4da!important;
}
#noteCards .note-card-date{color:#89877f!important}
#noteCards .note-card-pin{color:#9b6d4c!important}
.notes-empty{color:#777970!important}
.notes-fab{
 background:#b88763!important;
 color:#fffaf3!important;
 box-shadow:0 4px 12px rgba(94,65,43,.20)!important;
}
.note-editor{background:#efede7!important}
.editor-toolbar{background:#f4f1ea!important}
.editor-toolbar .notes-icon-btn{color:#656b73!important}
.editor-save{
 background:#e9ddcd!important;
 color:#805b3d!important;
}
.editor-save:active{background:#dfcfbc!important}
.editor-content{background:#efede7!important}
.editor-title{color:#2b3037!important}
.editor-meta{color:#89877f!important}
.editor-meta-sep{color:#b0a99d!important}
.editor-lines{color:#41464d!important}
.editor-lines:focus{caret-color:#9b6d4c!important}
.editor-lines:empty:before{color:#9b988f!important}
.editor-bottom{
 background:#f6f3ec!important;
 border-top:1px solid #e1dcd2!important;
 box-shadow:0 -3px 12px rgba(50,43,33,.035)!important;
}
.editor-tool{color:#686e75!important}
.editor-tool:active{background:#e7e2d9!important}
.editor-tool-separator{background:rgba(69,62,50,.14)!important}
.notes-menu-layer{background:rgba(37,34,29,.24)!important}
.notes-menu{
 background:#f8f5ee!important;
 border:1px solid #e2ddd3!important;
 box-shadow:0 10px 28px rgba(41,37,30,.16)!important;
}
.notes-menu button{color:#34383e!important}
.notes-menu button:active{background:#ece7dd!important}
.notes-menu .danger{color:#b44d43!important}

/* Entrada em eixo Z: aproximação curta e fluida, sem filtro ou blur animado. */
.note-editor{
 animation:noteEditorEnter 300ms cubic-bezier(.16,1,.3,1) both!important;
 transform-origin:50% 72%!important;
 backface-visibility:hidden!important;
}
@keyframes noteEditorEnter{
 from{opacity:.88;transform:translate3d(0,14px,0) scale(.985)}
 68%{opacity:1;transform:translate3d(0,-1px,0) scale(1.001)}
 to{opacity:1;transform:translate3d(0,0,0) scale(1)}
}
@media(prefers-reduced-motion:reduce){
 .note-editor{animation:none!important}
 #noteCards .note-card{transition:none!important}
}

/* A lista permanece montada sob o editor durante a transição de retorno. */
.notes-return-underlay{position:absolute!important;inset:0!important;z-index:0!important;overflow:hidden!important;background:#000!important}
.notes-return-underlay>.notes-app{z-index:0!important}
.note-editor{z-index:2!important;}

/* V54 — Preto profundo para o Notas, com superfícies em grafite. */
.notes-app,
.note-editor{background:#000!important;color:#f2f2f2!important;color-scheme:dark!important}
.notes-toolbar,.editor-toolbar{background:#050505!important;border-bottom:1px solid #1b1b1b!important}
.notes-toolbar-title,.notes-heading{color:#f3f3f3!important}
.notes-icon-btn,.editor-toolbar .notes-icon-btn{color:#c7c7c7!important}
.notes-icon-btn:active,.editor-tool:active{background:#222!important}
.notes-scroll,.editor-content{background:#000!important}
.notes-search{background:#151515!important;border:1px solid #282828!important;color:#a9a9a9!important;box-shadow:none!important}
.notes-search svg{stroke:#a9a9a9!important}
.notes-search input{color:#f0f0f0!important}
.notes-search input::placeholder{color:#858585!important}
#noteCards .note-card{background:#111!important;border:1px solid #252525!important;box-shadow:0 2px 8px rgba(0,0,0,.28)!important}
#noteCards .note-card:active{background:#1b1b1b!important}
#noteCards .note-card-title{color:#f1f1f1!important}
#noteCards .note-card-preview{color:#b8b8b8!important}
#noteCards .note-card-meta{color:#888!important;border-color:#242424!important}
#noteCards .note-card-date{color:#858585!important}
#noteCards .note-card-pin{color:#c18c67!important}
.notes-empty{color:#898989!important}
.notes-fab{background:#b88763!important;color:#fffaf3!important;box-shadow:0 4px 12px rgba(0,0,0,.38)!important}
.note-editor{background:#000!important}
.editor-toolbar{background:#050505!important}
.editor-toolbar .notes-icon-btn{color:#c7c7c7!important}
.editor-save{background:#29211b!important;color:#e3b995!important}
.editor-save:active{background:#3a2d23!important}
.editor-content{background:#000!important}
.editor-title{color:#f3f3f3!important}
.editor-meta{color:#858585!important}
.editor-meta-sep{color:#5c5c5c!important}
.editor-lines{color:#d7d7d7!important}
.editor-lines:focus{caret-color:#d5a27a!important}
.editor-lines:empty:before{color:#747474!important}
.editor-bottom{background:#080808!important;border-top:1px solid #202020!important;box-shadow:0 -3px 12px rgba(0,0,0,.32)!important}
.editor-tool{color:#bdbdbd!important}
.editor-tool:active{background:#242424!important}
.editor-tool-separator{background:rgba(255,255,255,.13)!important}
.notes-menu-layer{background:rgba(0,0,0,.58)!important}
.notes-menu{background:#171717!important;border:1px solid #303030!important;box-shadow:0 10px 28px rgba(0,0,0,.48)!important}
.notes-menu button{color:#ededed!important}
.notes-menu button:active{background:#292929!important}
.notes-menu .danger{color:#ff8b80!important}

/* Saída da nota: movimento inverso da abertura, sem blur. */
.note-editor.is-closing{animation:noteEditorExit 230ms cubic-bezier(.4,0,.2,1) both!important;will-change:transform,opacity!important;pointer-events:none!important}
@keyframes noteEditorExit{
 from{opacity:1;transform:translate3d(0,0,0) scale(1)}
 to{opacity:0;transform:translate3d(0,12px,0) scale(.985)}
}
@media(prefers-reduced-motion:reduce){
 .note-editor.is-closing{animation:none!important;will-change:auto!important}
}

/* V56 — O container das Notas também é preto, sem flash cinza na saída. */
#overlay.notes-overlay-mode{background:#000!important;color:#f2f2f2!important}
.notes-return-underlay{
 position:absolute!important;inset:0!important;z-index:1!important;
 display:block!important;overflow:hidden!important;background:#000!important;
 opacity:1!important;transform:none!important;
}
.notes-return-underlay>.notes-app{
 position:absolute!important;inset:0!important;z-index:1!important;
 background:#000!important;
}
.note-editor{z-index:2!important;background:#000!important}
.note-editor.is-closing{animation:none!important}

/* V57 — Amarelo forte somente nos desenhos dos ícones SVG. */
.notes-app,
.note-editor{
 --notes-yellow:#ffdf00;
 background:#000!important;
 color:#f2f2f2!important;
 color-scheme:dark!important;
}
.notes-toolbar,.editor-toolbar{
 background:#050505!important;
 border-bottom:1px solid #202020!important;
}
.notes-toolbar-title,.notes-heading{color:#f1f1f1!important}
.notes-icon-btn,.editor-toolbar .notes-icon-btn{color:#c7c7c7!important}
.notes-icon-btn svg,
.editor-toolbar .notes-icon-btn svg,
.notes-search svg,
.notes-fab svg,
.editor-tool svg{
 color:#ffdf00!important;
 stroke:#ffdf00!important;
}
.notes-icon-btn svg [fill]:not([fill="none"]),
.editor-toolbar .notes-icon-btn svg [fill]:not([fill="none"]),
.notes-search svg [fill]:not([fill="none"]),
.notes-fab svg [fill]:not([fill="none"]),
.editor-tool svg [fill]:not([fill="none"]){
 fill:#ffdf00!important;
}
.notes-icon-btn:active,
.editor-tool:active{background:#222!important}
.notes-search{
 background:#111!important;
 border:1px solid #292929!important;
 color:#a9a9a9!important;
 box-shadow:none!important;
}
.notes-search input{color:#f1f1f1!important}
.notes-search input::placeholder{color:#888!important}
#noteCards .note-card{
 background:#101010!important;
 border:1px solid #292929!important;
 border-left:2px solid #292929!important;
 box-shadow:0 2px 9px rgba(0,0,0,.3)!important;
}
#noteCards .note-card:active{background:#191919!important}
#noteCards .note-card-title{color:#f2f0e7!important}
#noteCards .note-card-preview{color:#b9b9b9!important}
#noteCards .note-card-meta{color:#898989!important;border-color:#292929!important}
#noteCards .note-card-date{color:#888!important}
#noteCards .note-card-pin{color:#999!important}
.notes-empty{color:#858585!important}
.notes-fab{
 background:#171717!important;
 color:#c7c7c7!important;
 border:1px solid #303030!important;
 box-shadow:0 4px 14px rgba(0,0,0,.32)!important;
}
.note-editor{background:#000!important}
.editor-toolbar{background:#050505!important}
.editor-toolbar .notes-icon-btn{color:#c7c7c7!important}
.editor-save{
 background:#242424!important;
 color:#f0f0f0!important;
 box-shadow:none!important;
}
.editor-save:active{background:#333!important}
.editor-content{background:#000!important}
.editor-title{color:#f5f5f5!important}
.editor-meta{color:#858585!important}
.editor-meta-sep{color:#5d5d5d!important}
.editor-lines{color:#dedede!important}
.editor-lines:focus{caret-color:#f2f2f2!important}
.editor-lines:empty:before{color:#777!important}
.editor-bottom{
 background:#080808!important;
 border-top:1px solid #242424!important;
 box-shadow:0 -3px 12px rgba(0,0,0,.34)!important;
}
.editor-tool{color:#bdbdbd!important}
.editor-tool.format-text,
.editor-format-group .editor-tool{color:#c8c8c8!important}
.editor-tool-separator{background:rgba(255,255,255,.13)!important}
.editor-format-group .editor-tool:focus-visible,
.editor-tool:focus-visible,
.notes-icon-btn:focus-visible{
 outline:1px solid #777!important;
 outline-offset:2px!important;
}
.notes-menu-layer{background:rgba(0,0,0,.62)!important}
.notes-menu{
 background:#171717!important;
 border:1px solid #303030!important;
 box-shadow:0 10px 28px rgba(0,0,0,.5)!important;
}
.notes-menu button{color:#eee!important}
.notes-menu button:active{background:#292929!important}
.notes-menu .danger{color:#ff8b80!important}


/* V92 — refinamento visual e posicionamento da tela Digitar senha. */
#forceLock .force-lock-top-lock{
 transform:translateX(-50%) scale(1.10)!important;
 transform-origin:center center!important;
}
#forceLock .force-lock-top-lock svg{width:27px!important;height:27px!important}
#forceLock .force-lock-prompt{
 transform:translateX(-50%) scale(1.08)!important;
 transform-origin:center center!important;
 font-size:14.5px!important;
}
#forceLock .force-lock-entry{
 top:45%!important;
 width:min(306px,82vw)!important;
 transform:translate3d(-50%,calc(-50% - var(--force-lock-keyboard-shift,0px)),0) scale(1.16)!important;
 transform-origin:center center!important;
 transition:transform .28s cubic-bezier(.22,.61,.36,1)!important;
 will-change:transform!important;
}
#forceLock.keyboard-active .force-lock-entry{transition:none!important}
#forceLock .force-lock-field{
 height:48px!important;
 border:1px solid rgba(255,255,255,.16)!important;
 border-radius:24px!important;
 background:rgba(255,255,255,.16)!important;
 box-shadow:0 3px 10px rgba(0,0,0,.10)!important;
 backdrop-filter:blur(5px)!important;
 -webkit-backdrop-filter:blur(5px)!important;
 clip-path:inset(0 round 24px)!important;
}
#forceLock #forceLockForm input#forceLockCode{
 height:48px!important;
 min-height:48px!important;
 border-radius:24px!important;
 -webkit-border-radius:24px!important;
 clip-path:inset(0 round 24px)!important;
 font-size:17px!important;
}
#forceLock .force-lock-field:focus-within{
 border-color:rgba(255,255,255,.20)!important;
 background:rgba(255,255,255,.18)!important;
}
#forceLock .force-lock-emergency,
#forceLock.keyboard-active .force-lock-emergency{
 position:relative!important;
 left:auto!important;top:auto!important;right:auto!important;bottom:auto!important;
 transform:none!important;align-self:center!important;
 display:inline-flex!important;align-items:center!important;justify-content:center!important;
 min-width:104px!important;height:32px!important;margin:17px 0 0!important;padding:0 16px!important;
 border:1px solid rgba(255,255,255,.16)!important;border-radius:9999px!important;
 background:rgba(255,255,255,.14)!important;color:rgba(255,255,255,.98)!important;
 box-shadow:0 3px 9px rgba(0,0,0,.10)!important;
 backdrop-filter:blur(5px)!important;-webkit-backdrop-filter:blur(5px)!important;
 transition:background .18s ease!important;
}
#forceLock .force-lock-emergency:active{background:rgba(255,255,255,.19)!important}

/* V95 — mais respiro para Emergência com o teclado e pequenos ajustes no campo. */
#forceLock .force-lock-prompt{
 top:calc(env(safe-area-inset-top) + 100px)!important;
}
#forceLock .force-lock-entry{
 width:min(286px,78vw)!important;
 transform:translate3d(-50%,calc(-50% - var(--force-lock-keyboard-shift,0px)),0) scale(1.12)!important;
}
#forceLock .force-lock-field{
 border-color:rgba(255,255,255,.17)!important;
 background:rgba(255,255,255,.15)!important;
}
#forceLock .force-lock-field:focus-within{
 border-color:rgba(255,255,255,.20)!important;
 background:rgba(255,255,255,.17)!important;
}
#forceLock .force-lock-emergency{
 margin-top:21px!important;
 border-color:rgba(255,255,255,.18)!important;
 background:rgba(255,255,255,.15)!important;
}
#forceLock.keyboard-active .force-lock-emergency{
 margin-top:46px!important;
 transform:translateY(14px)!important;
}
#forceLock .force-lock-emergency:active{
 background:rgba(255,255,255,.20)!important;
}

/* V97 — campo mais estreito e entrada ligeiramente mais baixa. */
#forceLock .force-lock-entry{
 transform:translate3d(-50%,calc(-50% - var(--force-lock-keyboard-shift,0px) + 7px),0) scale(1.12)!important;
}
#forceLock .force-lock-form{
 width:92%!important;
}
#forceLock.keyboard-active .force-lock-emergency{
 margin-top:49px!important;
 transform:translateY(18px)!important;
}

/* V99 — redução mais evidente da caixa visível do campo. */
#forceLock .force-lock-form{
 width:100%!important;
}
#forceLock #forceLockForm .force-lock-field{
 display:block!important;
 width:68%!important;
 max-width:none!important;
 margin-left:auto!important;
 margin-right:auto!important;
 box-sizing:border-box!important;
 flex:none!important;
}
#forceLock #forceLockForm input#forceLockCode{
 display:block!important;
 width:100%!important;
 max-width:100%!important;
 box-sizing:border-box!important;
}

/* V100 — reduz a largura do grupo que determina a caixa do campo. */
#forceLock .force-lock-entry{
 width:min(230px,64vw)!important;
}
#forceLock .force-lock-form{
 display:block!important;
 width:100%!important;
}
#forceLock #forceLockForm .force-lock-field{
 display:block!important;
 width:100%!important;
 max-width:100%!important;
 margin-left:0!important;
 margin-right:0!important;
 box-sizing:border-box!important;
}
#forceLock #forceLockForm input#forceLockCode{
 width:100%!important;
 max-width:100%!important;
 box-sizing:border-box!important;
}

/* V101 — afasta mais o botão Emergência do input enquanto o teclado está aberto. */
#forceLock.keyboard-active .force-lock-emergency{
 margin-top:68px!important;
 transform:translateY(24px)!important;
}

/* V102 — campo um pouco mais largo; Emergência fica no rodapé até tocar no input. */
#forceLock .force-lock-entry{
 width:min(246px,68vw)!important;
}
#forceLock > .force-lock-emergency{
 position:absolute!important;
 left:50%!important;
 top:auto!important;
 right:auto!important;
 bottom:calc(env(safe-area-inset-bottom) + 30px)!important;
 transform:translateX(-50%)!important;
 margin:0!important;
 border:1px solid rgba(255,255,255,.12)!important;
 background:rgba(12,11,10,.68)!important;
 color:rgba(255,255,255,.84)!important;
 box-shadow:0 3px 12px rgba(0,0,0,.24)!important;
}
#forceLock.keyboard-active .force-lock-entry > .force-lock-emergency{
 position:relative!important;
 left:auto!important;
 top:auto!important;
 right:auto!important;
 bottom:auto!important;
 align-self:center!important;
 margin:86px 0 0!important;
 transform:none!important;
 border:1px solid rgba(255,255,255,.14)!important;
 background:rgba(255,255,255,.09)!important;
 color:rgba(255,255,255,.90)!important;
}

/* V103 — Emergência não acompanha o input: fica na parte inferior visível, acima do teclado. */
#forceLock.keyboard-active > .force-lock-emergency{
 position:absolute!important;
 left:50%!important;
 top:var(--force-lock-emergency-top,calc(100% - 72px))!important;
 right:auto!important;
 bottom:auto!important;
 transform:translateX(-50%)!important;
 margin:0!important;
 z-index:5!important;
}

/* V105 — senha mascarada visualmente sem usar input type=password,
   para que o teclado não ofereça integração com gerenciadores de senhas. */
#forceLock #forceLockForm .force-lock-field{
 display:flex!important;align-items:center!important;gap:7px!important;
 padding:0 8px 0 14px!important;overflow:hidden!important;
}
#forceLock #forceLockForm input#forceLockCode{
 flex:1 1 0!important;width:0!important;min-width:0!important;max-width:none!important;
 height:46px!important;min-height:46px!important;padding:0 4px!important;
 border:0!important;outline:0!important;background:transparent!important;
 color:#fff!important;-webkit-text-security:disc!important;text-security:disc!important;
}
#forceLock #forceLockForm input#forceLockCode[data-visible="true"]{
 -webkit-text-security:none!important;text-security:none!important;
}
#forceLock #forceLockForm button#forceLockToggle{
 flex:none!important;display:grid!important;place-items:center!important;
 width:38px!important;height:38px!important;min-width:38px!important;min-height:38px!important;
 margin:0!important;padding:0!important;border:0!important;border-radius:50%!important;
 background:transparent!important;color:rgba(255,255,255,.90)!important;
 box-shadow:none!important;cursor:pointer!important;touch-action:manipulation!important;
}
#forceLock #forceLockForm button#forceLockToggle:active{
 background:rgba(255,255,255,.12)!important;
}
#forceLock #forceLockForm button#forceLockToggle svg{
 display:block!important;width:20px!important;height:20px!important;
 fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;
 stroke-linecap:round!important;stroke-linejoin:round!important;
}
#forceLock #forceLockForm button#forceLockToggle:focus-visible{
 outline:1px solid rgba(255,255,255,.65)!important;outline-offset:2px!important;
}

/* V106 — Bloco de Notas simples e neutro, com aparência de aplicativo nativo. */
#overlay.notes-overlay-mode{
 background:#f7f7f5!important;color:#252525!important;
}
#overlay.notes-overlay-mode .notes-app,
#overlay.notes-overlay-mode .note-editor{
 background:#fafaf8!important;color:#252525!important;
 color-scheme:light!important;
 font-family:Roboto,"Segoe UI",system-ui,sans-serif!important;
 box-shadow:none!important;filter:none!important;
 animation:none!important;
}
#overlay.notes-overlay-mode .notes-toolbar,
#overlay.notes-overlay-mode .editor-toolbar{
 background:#fafaf8!important;
 border:0!important;border-bottom:1px solid #e8e8e5!important;
 box-shadow:none!important;
}
#overlay.notes-overlay-mode .notes-toolbar-title{
 color:#303030!important;font-size:17px!important;font-weight:500!important;
 letter-spacing:0!important;
}
#overlay.notes-overlay-mode .notes-icon-btn,
#overlay.notes-overlay-mode .editor-header-action,
#overlay.notes-overlay-mode .editor-tool{
 color:#5f6368!important;background:transparent!important;
}
#overlay.notes-overlay-mode .notes-icon-btn:active,
#overlay.notes-overlay-mode .editor-tool:active{
 background:#eeeeeb!important;
}
#overlay.notes-overlay-mode .notes-icon-btn svg,
#overlay.notes-overlay-mode .editor-header-action svg,
#overlay.notes-overlay-mode .notes-search svg,
#overlay.notes-overlay-mode .editor-tool svg,
#overlay.notes-overlay-mode .notes-fab svg{
 color:currentColor!important;stroke:currentColor!important;fill:none!important;
}
#overlay.notes-overlay-mode .notes-scroll{
 background:#fafaf8!important;
 padding:22px 20px calc(env(safe-area-inset-bottom) + 100px)!important;
}
#overlay.notes-overlay-mode .notes-heading{
 color:#242424!important;font-size:24px!important;font-weight:600!important;
 letter-spacing:-.25px!important;margin:2px 0 18px!important;
}
#overlay.notes-overlay-mode .notes-search{
 height:44px!important;margin:0 0 17px!important;padding:0 14px!important;
 border:0!important;border-radius:12px!important;background:#eeeeec!important;
 color:#737373!important;box-shadow:none!important;
}
#overlay.notes-overlay-mode .notes-search input{
 color:#292929!important;font-size:14px!important;
}
#overlay.notes-overlay-mode .notes-search input::placeholder{
 color:#888!important;
}
#overlay.notes-overlay-mode .notes-section-label{display:none!important}
#overlay.notes-overlay-mode #noteCards{
 display:flex!important;flex-direction:column!important;gap:0!important;
 background:transparent!important;border:0!important;border-radius:0!important;
 box-shadow:none!important;padding:0 0 20px!important;
}
#overlay.notes-overlay-mode #noteCards .note-card{
 display:block!important;width:100%!important;min-height:0!important;
 margin:0!important;padding:14px 2px 13px!important;
 border:0!important;border-bottom:1px solid #e7e7e4!important;
 border-radius:0!important;background:transparent!important;
 box-shadow:none!important;text-align:left!important;
}
#overlay.notes-overlay-mode #noteCards .note-card:first-child{padding-top:5px!important}
#overlay.notes-overlay-mode #noteCards .note-card:last-child{border-bottom:0!important}
#overlay.notes-overlay-mode #noteCards .note-card:active{
 background:#f0f0ed!important;transform:none!important;
}
#overlay.notes-overlay-mode #noteCards .note-card-title{
 color:#292929!important;font-size:16px!important;line-height:21px!important;
 font-weight:600!important;letter-spacing:0!important;margin:0 0 4px!important;
}
#overlay.notes-overlay-mode #noteCards .note-card-preview{
 color:#686868!important;font-size:13px!important;line-height:19px!important;
 font-weight:400!important;
}
#overlay.notes-overlay-mode #noteCards .note-card-meta{
 color:#929292!important;font-size:10px!important;margin-top:6px!important;
}
#overlay.notes-overlay-mode #noteCards .note-card-date{color:#929292!important}
#overlay.notes-overlay-mode #noteCards .note-card-pin{
 color:#737373!important;font-size:10px!important;font-weight:500!important;
}
#overlay.notes-overlay-mode .notes-empty{
 color:#858585!important;font-size:13px!important;padding:36px 8px!important;
}
#overlay.notes-overlay-mode .notes-fab{
 right:20px!important;bottom:calc(env(safe-area-inset-bottom) + 22px)!important;
 width:52px!important;height:52px!important;border:0!important;border-radius:50%!important;
 background:#e8e9e7!important;color:#3e4142!important;
 box-shadow:0 2px 6px rgba(0,0,0,.12)!important;
}
#overlay.notes-overlay-mode .notes-fab svg{
 width:22px!important;height:22px!important;stroke-width:2!important;
}
#overlay.notes-overlay-mode .editor-toolbar{
 justify-content:space-between!important;
}
#overlay.notes-overlay-mode .editor-save{
 height:36px!important;min-width:0!important;padding:0 10px!important;
 border:0!important;border-radius:8px!important;background:transparent!important;
 color:#555!important;font-size:14px!important;font-weight:500!important;
 box-shadow:none!important;
}
#overlay.notes-overlay-mode .editor-save:active{background:#eeeeeb!important}
#overlay.notes-overlay-mode .editor-content{
 background:#fff!important;padding:25px 22px calc(env(safe-area-inset-bottom) + 84px)!important;
}
#overlay.notes-overlay-mode .editor-title{
 color:#292929!important;font-size:24px!important;line-height:1.3!important;
 font-weight:600!important;letter-spacing:-.25px!important;margin:0 0 8px!important;
}
#overlay.notes-overlay-mode .editor-meta{
 color:#929292!important;font-size:11px!important;margin:0 0 19px!important;
}
#overlay.notes-overlay-mode .editor-meta-sep{color:#b5b5b5!important}
#overlay.notes-overlay-mode .editor-lines{
 color:#363636!important;font-size:16px!important;line-height:1.65!important;
 font-weight:400!important;letter-spacing:0!important;
}
#overlay.notes-overlay-mode .editor-lines:focus{caret-color:#555!important}
#overlay.notes-overlay-mode .editor-lines:empty:before{color:#a0a0a0!important}
#overlay.notes-overlay-mode .editor-bottom{
 background:#fafaf8!important;border-top:1px solid #e8e8e5!important;
 box-shadow:none!important;backdrop-filter:none!important;
}
#overlay.notes-overlay-mode .editor-tool{
 color:#666!important;background:transparent!important;
}
#overlay.notes-overlay-mode .editor-tool-separator{background:#dededb!important}
#overlay.notes-overlay-mode .editor-info{color:#888!important}
#overlay.notes-overlay-mode .notes-menu-layer{background:rgba(0,0,0,.18)!important}
#overlay.notes-overlay-mode .notes-menu{
 background:#fff!important;border:1px solid #e8e8e8!important;
 border-radius:12px!important;box-shadow:0 4px 16px rgba(0,0,0,.12)!important;
}
#overlay.notes-overlay-mode .notes-menu button{color:#333!important}
#overlay.notes-overlay-mode .notes-menu button:active{background:#f1f1ef!important}
#overlay.notes-overlay-mode .notes-menu .danger{color:#a34840!important}
#overlay.notes-overlay-mode .note-editor.is-closing,
#overlay.notes-overlay-mode .note-editor{animation:none!important}

/* V107 — Notas: interface branca, direta e sem decoração de tema. */
#overlay.notes-overlay-mode .dfb-real-notes,
#overlay.notes-overlay-mode .dfb-real-notes-editor{
 position:absolute!important;inset:0!important;
 display:flex!important;flex-direction:column!important;
 overflow:hidden!important;background:#fff!important;color:#252525!important;
 color-scheme:light!important;font-family:Roboto,"Segoe UI",system-ui,sans-serif!important;
 box-shadow:none!important;filter:none!important;animation:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-toolbar,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-toolbar{
 flex:none!important;display:flex!important;align-items:center!important;
 min-height:calc(58px + env(safe-area-inset-top))!important;
 height:calc(58px + env(safe-area-inset-top))!important;
 padding:env(safe-area-inset-top) 14px 0!important;
 background:#fff!important;border:0!important;border-bottom:1px solid #ededed!important;
 box-shadow:none!important;backdrop-filter:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-toolbar{justify-content:flex-start!important}
#overlay.notes-overlay-mode .dfb-real-notes .notes-toolbar-title{
 flex:1!important;margin:0!important;padding:0 10px!important;
 text-align:left!important;color:#292929!important;
 font-size:18px!important;line-height:1.2!important;font-weight:500!important;
 letter-spacing:0!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-header-action{
 display:grid!important;place-items:center!important;flex:none!important;
 width:40px!important;height:40px!important;margin:0!important;padding:0!important;
 border:0!important;border-radius:50%!important;background:transparent!important;
 color:#555!important;box-shadow:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn svg,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn svg,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-header-action svg{
 width:21px!important;height:21px!important;
 fill:none!important;stroke:currentColor!important;stroke-width:1.8!important;
 stroke-linecap:round!important;stroke-linejoin:round!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn:active,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn:active{
 background:#f0f0f0!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-scroll{
 flex:1!important;min-height:0!important;overflow:auto!important;
 padding:16px 18px calc(env(safe-area-inset-bottom) + 96px)!important;
 background:#fff!important;scrollbar-width:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-scroll::-webkit-scrollbar{display:none!important}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search{
 display:flex!important;align-items:center!important;gap:10px!important;
 height:44px!important;margin:0 0 14px!important;padding:0 13px!important;
 border:0!important;border-radius:9px!important;background:#f1f1f1!important;
 color:#777!important;box-shadow:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search svg{
 flex:none!important;width:18px!important;height:18px!important;
 color:#777!important;stroke:currentColor!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search input{
 flex:1!important;min-width:0!important;border:0!important;outline:0!important;
 background:transparent!important;color:#292929!important;
 font:400 14px Roboto,"Segoe UI",system-ui,sans-serif!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search input::placeholder{color:#888!important}
#overlay.notes-overlay-mode .dfb-real-notes .notes-section-label{display:none!important}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards{
 display:flex!important;flex-direction:column!important;gap:0!important;
 width:100%!important;margin:0!important;padding:0 0 18px!important;
 border:0!important;border-radius:0!important;background:#fff!important;
 box-shadow:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card{
 display:block!important;width:100%!important;min-height:0!important;
 margin:0!important;padding:14px 2px 13px!important;
 border:0!important;border-bottom:1px solid #ededed!important;
 border-radius:0!important;background:#fff!important;box-shadow:none!important;
 text-align:left!important;transform:none!important;transition:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card:first-child{padding-top:8px!important}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card:last-child{border-bottom:0!important}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card:active{background:#f7f7f7!important}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-main{
 display:block!important;width:100%!important;min-width:0!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-title{
 margin:0 0 4px!important;color:#222!important;
 font-size:16px!important;line-height:21px!important;font-weight:600!important;
 letter-spacing:0!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-preview{
 display:-webkit-box!important;overflow:hidden!important;
 -webkit-box-orient:vertical!important;-webkit-line-clamp:2!important;
 margin:0!important;color:#666!important;font-size:13px!important;
 line-height:19px!important;font-weight:400!important;
 white-space:normal!important;overflow-wrap:anywhere!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-meta{
 display:flex!important;align-items:center!important;gap:7px!important;
 margin-top:6px!important;padding:0!important;border:0!important;
 color:#999!important;font-size:10px!important;line-height:15px!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-date{color:#999!important}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-pin{
 margin-left:auto!important;color:#777!important;font-size:10px!important;
 font-weight:400!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-empty{
 padding:34px 8px!important;color:#888!important;
 font-size:13px!important;text-align:center!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-fab{
 position:absolute!important;right:20px!important;
 bottom:calc(env(safe-area-inset-bottom) + 20px)!important;
 z-index:5!important;display:grid!important;place-items:center!important;
 width:52px!important;height:52px!important;padding:0!important;
 border:1px solid #e7e7e7!important;border-radius:50%!important;
 background:#f4f4f4!important;color:#444!important;
 box-shadow:0 2px 5px rgba(0,0,0,.10)!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-fab svg{
 width:22px!important;height:22px!important;stroke:currentColor!important;
 stroke-width:2!important;stroke-linecap:round!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-toolbar{justify-content:space-between!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-content{
 flex:1!important;min-height:0!important;overflow:auto!important;
 padding:23px 20px calc(env(safe-area-inset-bottom) + 82px)!important;
 background:#fff!important;border:0!important;border-radius:0!important;
 box-shadow:none!important;scrollbar-width:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-title{
 display:block!important;width:100%!important;min-height:32px!important;
 margin:0 0 8px!important;padding:0!important;border:0!important;outline:0!important;
 background:transparent!important;color:#222!important;
 font:600 25px/1.3 Roboto,"Segoe UI",system-ui,sans-serif!important;
 letter-spacing:-.2px!important;overflow-wrap:anywhere!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-meta{
 display:flex!important;align-items:center!important;gap:6px!important;
 margin:0 0 20px!important;color:#999!important;
 font-size:11px!important;line-height:16px!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-meta-sep{color:#bbb!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines{
 min-height:55vh!important;padding:0 0 30px!important;
 border:0!important;outline:0!important;background:transparent!important;
 color:#333!important;font:400 16px/1.7 Roboto,"Segoe UI",system-ui,sans-serif!important;
 letter-spacing:0!important;overflow-wrap:anywhere!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines:focus{caret-color:#444!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines:empty:before{color:#aaa!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-save{
 min-width:0!important;height:36px!important;padding:0 10px!important;margin-left:3px!important;
 border:0!important;border-radius:7px!important;background:transparent!important;
 color:#444!important;font-size:14px!important;font-weight:500!important;
 box-shadow:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-save:active{background:#f0f0f0!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-save[hidden]{display:none!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-bottom{
 position:absolute!important;left:0!important;right:0!important;bottom:0!important;
 display:flex!important;align-items:center!important;justify-content:flex-start!important;
 padding:0 16px calc(env(safe-area-inset-bottom) + 4px)!important;
 background:#fff!important;border-top:1px solid #ededed!important;
 box-shadow:none!important;backdrop-filter:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool{
 width:42px!important;height:42px!important;border:0!important;
 border-radius:8px!important;background:transparent!important;color:#666!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool svg{
 width:20px!important;height:20px!important;stroke:currentColor!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool-separator{background:#e2e2e2!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-info{color:#888!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu-layer{background:rgba(0,0,0,.16)!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu{
 background:#fff!important;border:1px solid #e8e8e8!important;
 border-radius:10px!important;box-shadow:0 3px 12px rgba(0,0,0,.12)!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu button{color:#333!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu button:active{background:#f4f4f4!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu .danger{color:#a34840!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .note-editor,
#overlay.notes-overlay-mode .dfb-real-notes-editor{animation:none!important;filter:none!important}

/* V107 — área editável sem formulário para evitar sugestões de preenchimento do Android. */
#forceLock #forceLockForm .force-lock-field{
 display:flex!important;align-items:center!important;gap:7px!important;
 padding:0 8px 0 14px!important;overflow:hidden!important;
}
#forceLock #forceLockForm .force-lock-code-surface{
 flex:1 1 0!important;display:block!important;width:0!important;min-width:0!important;
 max-width:none!important;height:46px!important;min-height:46px!important;
 margin:0!important;padding:12px 4px!important;border:0!important;outline:0!important;
 background:transparent!important;color:#fff!important;caret-color:#fff!important;
 text-align:left!important;white-space:nowrap!important;overflow:hidden!important;
 overflow-wrap:normal!important;letter-spacing:2px!important;
 -webkit-text-security:disc!important;text-security:disc!important;
 user-select:text!important;-webkit-user-select:text!important;
}
#forceLock #forceLockForm .force-lock-code-surface[data-visible="true"]{
 -webkit-text-security:none!important;text-security:none!important;
}
#forceLock #forceLockForm .force-lock-code-surface:focus{
 border:0!important;outline:0!important;background:transparent!important;
}
#forceLock #forceLockForm .force-lock-code-surface:empty:before{
 content:"";display:none!important;
}

/* V108 — mascara o texto editável por uma camada visual, sem input de formulário. */
#forceLock #forceLockForm .force-lock-field{position:relative!important}
#forceLock #forceLockForm .force-lock-code-surface{
 color:transparent!important;-webkit-text-fill-color:transparent!important;
 -webkit-text-security:none!important;text-security:none!important;
 caret-color:#fff!important;outline:0!important;
}
#forceLock #forceLockForm .force-lock-code-surface[data-visible="true"]{
 color:#fff!important;-webkit-text-fill-color:#fff!important;
}
#forceLock #forceLockForm .force-lock-mask{
 position:absolute!important;left:18px!important;right:54px!important;top:50%!important;
 transform:translateY(-50%)!important;z-index:2!important;
 overflow:hidden!important;white-space:nowrap!important;text-overflow:clip!important;
 color:#fff!important;font:400 16px Roboto,"Segoe UI",system-ui,sans-serif!important;
 letter-spacing:2px!important;line-height:1!important;
 pointer-events:none!important;user-select:none!important;-webkit-user-select:none!important;
}
#forceLock #forceLockForm .force-lock-code-surface[data-visible="true"] + .force-lock-mask{
 display:none!important;
}
#forceLock #forceLockForm .force-lock-toggle{position:relative!important;z-index:3!important}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-bottom[hidden]{display:none!important}

/* V110 — Notas em modo escuro, discreto e coerente com o restante do sistema. */
#overlay.notes-overlay-mode{
 background:#101216!important;color:#e8eaed!important;
}
#overlay.notes-overlay-mode .dfb-real-notes,
#overlay.notes-overlay-mode .dfb-real-notes-editor{
 background:#101216!important;color:#e8eaed!important;
 color-scheme:dark!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-toolbar,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-toolbar{
 background:#171a1f!important;border-bottom:1px solid #292e35!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-toolbar-title{
 color:#eceff3!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-header-action,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool{
 color:#c3cad3!important;background:transparent!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn:active,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn:active,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool:active{
 background:#292e35!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-icon-btn svg,
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-icon-btn svg,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-header-action svg,
#overlay.notes-overlay-mode .dfb-real-notes .notes-search svg,
#overlay.notes-overlay-mode .dfb-real-notes .notes-fab svg,
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool svg{
 color:currentColor!important;stroke:currentColor!important;fill:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-scroll{
 background:#101216!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search{
 background:#22262c!important;color:#9da5b0!important;
 border:1px solid #2e333b!important;box-shadow:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search input{
 color:#eef0f4!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-search input::placeholder{
 color:#939ba6!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards{
 background:transparent!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card{
 background:transparent!important;border-bottom:1px solid #292e35!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card:active{
 background:#191d22!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-title{
 color:#edf0f4!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-preview{
 color:#aab2bc!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-meta,
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-date{
 color:#7f8995!important;
}
#overlay.notes-overlay-mode .dfb-real-notes #noteCards .note-card-pin{
 color:#9ba4ae!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-empty{
 color:#8e98a4!important;
}
#overlay.notes-overlay-mode .dfb-real-notes .notes-fab{
 background:#252a31!important;color:#e1e5ea!important;
 border:1px solid #373e47!important;box-shadow:0 2px 6px rgba(0,0,0,.24)!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-content{
 background:#101216!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-title{
 color:#edf0f4!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-meta{
 color:#7f8995!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-meta-sep{
 color:#606a76!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines{
 color:#d9dee5!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines:focus{
 caret-color:#e8eaed!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-lines:empty:before{
 color:#78828e!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-save{
 color:#d7dce3!important;background:transparent!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-save:active{
 background:#292e35!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-bottom{
 background:#171a1f!important;border-top:1px solid #292e35!important;
 box-shadow:none!important;backdrop-filter:none!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-tool-separator{
 background:#353b44!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .editor-info{
 color:#7f8995!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu-layer{
 background:rgba(0,0,0,.42)!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu{
 background:#20242a!important;border:1px solid #363d46!important;
 box-shadow:0 4px 16px rgba(0,0,0,.38)!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu button{
 color:#e6e9ee!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu button:active{
 background:#30363e!important;
}
#overlay.notes-overlay-mode .dfb-real-notes-editor .notes-menu .danger{
 color:#ff8b80!important;
}

/* V110 — corrige alinhamento vertical/horizontal do campo contenteditable e sua máscara. */
#forceLock #forceLockForm .force-lock-field{
 display:flex!important;align-items:center!important;justify-content:flex-start!important;
 box-sizing:border-box!important;position:relative!important;
}
#forceLock #forceLockForm .force-lock-code-surface{
 display:block!important;flex:1 1 0!important;min-width:0!important;width:0!important;
 height:46px!important;min-height:46px!important;max-height:46px!important;
 margin:0!important;padding:0 4px!important;box-sizing:border-box!important;
 border:0!important;outline:0!important;background:transparent!important;
 color:transparent!important;-webkit-text-fill-color:transparent!important;
 font:400 16px/46px Roboto,"Segoe UI",system-ui,sans-serif!important;
 letter-spacing:2px!important;text-align:left!important;text-indent:0!important;
 white-space:pre!important;overflow:hidden!important;overflow-wrap:normal!important;
 vertical-align:middle!important;caret-color:#fff!important;
}
#forceLock #forceLockForm .force-lock-code-surface[data-visible="true"]{
 color:#fff!important;-webkit-text-fill-color:#fff!important;
}
#forceLock #forceLockForm .force-lock-mask{
 position:absolute!important;left:19px!important;right:54px!important;
 top:0!important;bottom:0!important;transform:none!important;
 display:flex!important;align-items:center!important;justify-content:flex-start!important;
 overflow:hidden!important;white-space:pre!important;text-overflow:clip!important;
 color:#fff!important;font:400 16px/46px Roboto,"Segoe UI",system-ui,sans-serif!important;
 letter-spacing:2px!important;line-height:46px!important;
 pointer-events:none!important;user-select:none!important;-webkit-user-select:none!important;
}
#forceLock #forceLockForm .force-lock-code-surface[data-visible="true"] + .force-lock-mask{
 display:none!important;
}

/* V110 — desloca o campo pelo topo, sem alterar o alinhamento interno ou o cursor. */
#forceLock .force-lock-entry{
 top:calc(45% - var(--force-lock-keyboard-shift,0px))!important;
 transform:translate3d(-50%,-50%,0) scale(1.12)!important;
 transition:top .22s cubic-bezier(.22,.61,.36,1)!important;
}
#forceLock.keyboard-active .force-lock-entry{transition:none!important}
</style>
</head>
<body>
<div class="phone" id="phone">
 <main class="screen" id="screen">
  <div class="wallpaper"></div>
  <section class="force-lock" id="forceLock" hidden aria-label="Entrada">
   <div class="force-lock-top-lock" aria-hidden="true">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4.5" y="10" width="15" height="11" rx="2.4"/><path d="M8 10V7.5a4 4 0 0 1 8 0V10"/><path d="M12 14v3"/></svg>
   </div>
   <div class="force-lock-prompt">Digite sua senha</div>
   <div class="force-lock-entry">
    <div class="force-lock-form" id="forceLockForm" role="presentation">
     <div class="force-lock-field">
      <div id="forceLockCode" class="force-lock-code-surface" contenteditable="plaintext-only" role="textbox" aria-label="Senha" aria-multiline="false" aria-autocomplete="none" inputmode="text" enterkeyhint="done" autocapitalize="none" autocorrect="off" spellcheck="false" data-visible="false" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"></div><span id="forceLockMask" class="force-lock-mask" aria-hidden="true"></span><button id="forceLockToggle" class="force-lock-toggle" type="button" aria-label="Mostrar senha" aria-controls="forceLockCode" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.6"/></svg></button>
     </div>
    </div>
   </div>
   <button class="force-lock-emergency" id="forceLockEmergency" type="button">Emergência</button>
  </section>
  <section class="home" id="home">
   <header class="home-head"></header>
   <div class="pager" id="pager"><div class="track" id="track"></div></div>
   <div class="page-indicators" id="dots" aria-label="Páginas"></div>
   <div class="home-dock" id="homeDock"></div>
  </section>
  <section class="overlay" id="overlay" aria-live="polite"></section>
  <div class="snackbar" id="snackbar"></div>
  <div class="toast" id="toast"></div>
 </main>
</div>
<input class="wallpaper-input" id="wallpaperPicker" type="file" accept="image/*">
<input id="photosPicker" type="file" accept="image/*" multiple style="position:fixed;left:-9999px;top:-9999px;width:1px;height:1px;opacity:0">
<script>
(function(){
'use strict';
var $=function(s,root){return (root||document).querySelector(s)};
var $$=function(s,root){return Array.prototype.slice.call((root||document).querySelectorAll(s))};
var esc=function(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
var DEF={forced_movie:'Shrek',digits:2,auto_scroll:false,password_force:false,note_type:'movies',movies:[],numbered:['youtube','spotify','tiktok','settings','brave','chatgpt','telegramx','instagram','whatsapp','phone']};
var cfg=DEF, S={page:0,seq:[],timerForce:null,open:null,noteEditor:false,noteEditing:false,searchText:'',noteDraft:null};
var stopwatch={running:false,startedAt:0,elapsed:0,laps:[],pauses:0,interval:null,clockInterval:null,tab:'stopwatch',alarms:[],worldCities:[],lastAlarmKey:'',timer:{durationMs:0,remainingMs:0,running:false,startedAt:0,editing:false},sleep:{configured:false,editing:false,bedtime:'22:00',wake:'07:00'}};
function loadClockState(){try{var saved=JSON.parse(localStorage.getItem('digital_force_clock_state_v1')||'{}');if(Array.isArray(saved.alarms))stopwatch.alarms=saved.alarms.filter(function(a){return a&&/^([01]\d|2[0-3]):[0-5]\d$/.test(a.time)});if(Array.isArray(saved.worldCities))stopwatch.worldCities=saved.worldCities.filter(function(c){return c&&typeof c.name==='string'&&typeof c.zone==='string'});if(saved.timer&&typeof saved.timer==='object'){stopwatch.timer.durationMs=Math.max(0,Number(saved.timer.durationMs)||0);stopwatch.timer.remainingMs=Math.max(0,Math.min(stopwatch.timer.durationMs,Number(saved.timer.remainingMs)||0));}if(saved.sleep&&typeof saved.sleep==='object'){stopwatch.sleep.configured=!!saved.sleep.configured;stopwatch.sleep.bedtime=/^([01]\d|2[0-3]):[0-5]\d$/.test(saved.sleep.bedtime)?saved.sleep.bedtime:'22:00';stopwatch.sleep.wake=/^([01]\d|2[0-3]):[0-5]\d$/.test(saved.sleep.wake)?saved.sleep.wake:'07:00';}}catch(e){}}
function saveClockState(){try{localStorage.setItem('digital_force_clock_state_v1',JSON.stringify({alarms:stopwatch.alarms,worldCities:stopwatch.worldCities,timer:{durationMs:stopwatch.timer.durationMs,remainingMs:stopwatch.timer.remainingMs},sleep:stopwatch.sleep}));}catch(e){}}
var photosViewerIndex=-1,photoSwipe=null,photoAnimationTimer=null;
var appLaunchSeenMemory={};
var $home=$('#home'),$pager=$('#pager'),$track=$('#track'),$overlay=$('#overlay'),$dots=$('#dots'),$wallpaper=$('.wallpaper'),$dock=$('#homeDock');
var drag=null,dragFrame=null,dragPendingTransform=0,suppressClick=false,toastTimer=null,snackTimer=null,blankTapCount=0,blankTapTimer=null,wallpaperPicker=$('#wallpaperPicker');
var photosPicker=$('#photosPicker'),photoLibrary=[],photosPickerRequested=false,photosTab='photos',photosAlbumFilter=null,photosSearchMatches=null,photosTransitioning=false;
var P_OA='M22.282 9.821a5.985 5.985 0 0 0-.516-4.91 6.046 6.046 0 0 0-6.51-2.9A6.065 6.065 0 0 0 4.981 4.18a5.985 5.985 0 0 0-3.998 2.9 6.046 6.046 0 0 0 .743 7.097 5.98 5.98 0 0 0 .51 4.911 6.051 6.051 0 0 0 6.515 2.9A5.985 5.985 0 0 0 13.26 24a6.056 6.056 0 0 0 5.772-4.206 5.99 5.99 0 0 0 3.997-2.9 6.056 6.056 0 0 0-.747-7.073zM13.26 22.43a4.476 4.476 0 0 1-2.876-1.04l.141-.081 4.779-2.758a.795.795 0 0 0 .392-.681v-6.737l2.02 1.168a.071.071 0 0 1 .038.052v5.583a4.504 4.504 0 0 1-4.494 4.494zM3.6 18.304a4.47 4.47 0 0 1-.535-3.014l.142.085 4.783 2.759a.771.771 0 0 0 .78 0l5.843-3.369v2.332a.08.08 0 0 1-.033.062L9.74 19.95a4.5 4.5 0 0 1-6.14-1.646zM2.34 7.896a4.485 4.485 0 0 1 2.366-1.973V11.6a.766.766 0 0 0 .388.676l5.815 3.355-2.02 1.168a.076.076 0 0 1-.071 0l-4.83-2.786A4.504 4.504 0 0 1 2.34 7.872zm16.597 3.855l-5.833-3.387L15.119 7.2a.076.076 0 0 1 .071 0l4.83 2.791a4.494 4.494 0 0 1-.676 8.105v-5.678a.79.79 0 0 0-.407-.667zm2.01-3.023l-.141-.085-4.774-2.782a.776.776 0 0 0-.785 0L9.409 9.23V6.897a.066.066 0 0 1 .028-.061l4.83-2.787a4.5 4.5 0 0 1 6.68 4.66zm-12.64 4.135l-2.02-1.164a.08.08 0 0 1-.038-.057V6.075a4.5 4.5 0 0 1 7.375-3.453l-.142.08L8.704 5.46a.795.795 0 0 0-.393.681zM9.404 10.498l2.602-1.5 2.607 1.5v2.999l-2.597 1.5-2.607-1.5z';
function svg(bg,body){return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><rect width="100" height="100" rx="24" fill="'+bg+'"/>'+body+'</svg>'}
var ICONS={
 youtube:svg('#fff','<rect x="12" y="26" width="76" height="48" rx="15" fill="#ff0033"/><path d="M43 38v24l21-12z" fill="#fff"/>'),
 spotify:svg('#101113','<circle cx="50" cy="50" r="39" fill="#1ed760"/><g fill="none" stroke="#101113" stroke-linecap="round"><path d="M27 39c18-6 39-3 50 4" stroke-width="6.4"/><path d="M30 51c15-4.5 33-2.4 43 4" stroke-width="5.5"/><path d="M33 63c12-3.1 25-1.5 34 3.2" stroke-width="4.7"/></g>'),
 tiktok:svg('#111318','<g stroke="none" transform="translate(21 21) scale(.13)"><path d="M448 209.91a210.06 210.06 0 0 1-122.77-39.25v178.72A162.55 162.55 0 1 1 185 188.31v89.89a74.62 74.62 0 1 0 52.23 71.18V0h88a121 121 0 0 0 1.86 22.17A122.18 122.18 0 0 0 381 102.39a121.43 121.43 0 0 0 67 20.14Z" fill="#25f4ee" transform="translate(-13 0)"/><path d="M448 209.91a210.06 210.06 0 0 1-122.77-39.25v178.72A162.55 162.55 0 1 1 185 188.31v89.89a74.62 74.62 0 1 0 52.23 71.18V0h88a121 121 0 0 0 1.86 22.17A122.18 122.18 0 0 0 381 102.39a121.43 121.43 0 0 0 67 20.14Z" fill="#ff385b" transform="translate(13 7)"/><path d="M448 209.91a210.06 210.06 0 0 1-122.77-39.25v178.72A162.55 162.55 0 1 1 185 188.31v89.89a74.62 74.62 0 1 0 52.23 71.18V0h88a121 121 0 0 0 1.86 22.17A122.18 122.18 0 0 0 381 102.39a121.43 121.43 0 0 0 67 20.14Z" fill="#ffffff"/></g>'),
 settings:svg('url(#settingsBg)','<defs><linearGradient id="settingsBg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#555b65"/><stop offset=".48" stop-color="#343941"/><stop offset="1" stop-color="#242830"/></linearGradient><linearGradient id="gearMetal" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#f1f3f6"/><stop offset=".28" stop-color="#b9bec7"/><stop offset=".62" stop-color="#777e89"/><stop offset="1" stop-color="#d9dde3"/></linearGradient><radialGradient id="gearHub" cx=".32" cy=".25" r=".8"><stop stop-color="#6b727d"/><stop offset=".55" stop-color="#333942"/><stop offset="1" stop-color="#171b22"/></radialGradient><filter id="gearShadow" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="1.7" result="blur"/><feOffset dy="2" result="off"/><feComponentTransfer><feFuncA type="linear" slope=".42"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter><linearGradient id="gearEdge" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".65"/><stop offset="1" stop-color="#252a32" stop-opacity=".65"/></linearGradient></defs><rect x="4" y="4" width="92" height="92" rx="23" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="1.2"/><g transform="translate(8.5 8.5) scale(3.46)" filter="url(#gearShadow)"><path d="M19.14 12.94c.04-.3.06-.61.06-.94s-.02-.64-.07-.94l2.03-1.58a.5.5 0 0 0 .12-.64l-1.92-3.32a.5.5 0 0 0-.6-.22l-2.39.96a7 7 0 0 0-1.62-.94l-.36-2.54a.5.5 0 0 0-.5-.42h-3.84a.5.5 0 0 0-.5.42l-.36 2.54c-.59.24-1.13.56-1.62.94l-2.39-.96a.5.5 0 0 0-.6.22L2.65 8.84a.5.5 0 0 0 .12.64l2.03 1.58c-.05.3-.07.63-.07.94s.02.64.07.94l-2.03 1.58a.5.5 0 0 0-.12.64l1.92 3.32c.12.22.37.29.6.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.26.42.5.42h3.84c.24 0 .45-.18.5-.42l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .6-.22l1.92-3.32a.5.5 0 0 0-.12-.64z" fill="url(#gearMetal)" stroke="url(#gearEdge)" stroke-width=".45" fill-rule="evenodd"/><circle cx="12" cy="12" r="3.55" fill="url(#gearHub)" stroke="#e7eaf0" stroke-opacity=".55" stroke-width=".65"/><circle cx="12" cy="12" r="1.45" fill="#aeb5bf" opacity=".8"/></g>'),
 brave:svg('#fff','<g transform="translate(15.2 15.2) scale(2.9)"><path fill="#FB542B" d="m15.68 0l2.096 2.38s1.84-.512 2.709.358c.868.87 1.584 1.638 1.584 1.638l-.562 1.381l.715 2.047s-2.104 7.98-2.35 8.955c-.486 1.919-.818 2.66-2.198 3.633a186 186 0 0 1-4.293 2.916c-.409.256-.92.692-1.38.692s-.97-.436-1.38-.692a186 186 0 0 1-4.293-2.916c-1.38-.973-1.712-1.714-2.197-3.633c-.247-.975-2.351-8.955-2.351-8.955l.715-2.047l-.562-1.381s.716-.768 1.585-1.638c.868-.87 2.708-.358 2.708-.358L8.321 0h7.36zm-3.679 14.936c-.14 0-1.038.317-1.758.69s-1.242.637-1.409.742s-.065.301.087.409s2.194 1.69 2.393 1.866c.198.175.489.464.687.464s.49-.29.688-.464s2.24-1.759 2.392-1.866s.254-.305.087-.41s-.689-.368-1.41-.741c-.72-.373-1.617-.69-1.757-.69m0-11.278s-.409.001-1.022.206s-1.278.46-1.584.46s-2.581-.434-2.581-.434s-2.695 3.262-2.695 3.959s.339.881.68 1.243l2.02 2.149c.192.203.59.511.356 1.066c-.235.555-.58 1.26-.196 1.977c.384.716 1.042 1.194 1.464 1.115c.421-.08 1.412-.598 1.776-.834c.364-.237 1.518-1.19 1.518-1.554s-1.193-1.02-1.413-1.168c-.22-.15-1.226-.725-1.247-.95c-.02-.227-.012-.293.284-.851c.297-.559.831-1.304.742-1.8c-.089-.495-.95-.753-1.565-.986s-1.799-.671-1.947-.74s-.11-.133.339-.175c.448-.043 1.719-.212 2.292-.052s1.552.403 1.632.532c.079.13.149.134.067.579s-.5 2.581-.541 2.96c-.04.38-.12.63.288.724c.409.094 1.097.256 1.333.256s.924-.162 1.333-.256c.408-.093.329-.344.288-.723c-.04-.38-.46-2.516-.541-2.961s-.012-.45.067-.579c.08-.129 1.059-.372 1.632-.532s1.845.009 2.292.052c.449.042.487.107.339.175c-.148.069-1.332.508-1.947.74c-.615.233-1.476.49-1.565.986c-.09.496.445 1.241.742 1.8s.304.624.284.85s-1.026.802-1.247.95c-.22.15-1.413.804-1.413 1.169c0 .364 1.154 1.317 1.518 1.554c.364.236 1.355.755 1.776.834s1.08-.4 1.464-1.115c.384-.716.039-1.422-.195-1.977s.163-.863.355-1.066l2.02-2.149c.341-.362.68-.546.68-1.243s-2.695-3.96-2.695-3.96s-2.274.436-2.58.436s-.972-.256-1.585-.461s-1.022-.206-1.022-.206"/></g>'),
 chatgpt:svg('#f5f5f4','<g transform="translate(23 23) scale(2.25)"><path d="'+P_OA+'" fill="#17191c"/></g>'),
 telegramx:svg('#fff','<defs><linearGradient id="tgBg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#637b91"/><stop offset="1" stop-color="#233b52"/></linearGradient></defs><circle cx="50" cy="50" r="40" fill="url(#tgBg)"/><path d="M21 48l54-21-10 49-17-13-10 9-1-17z" fill="#fff"/><path d="M37 55l29-22-21 27" fill="none" stroke="#c7edff" stroke-width="3"/>'),
 instagram:'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="insta" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#ffcf56"/><stop offset=".35" stop-color="#ff693d"/><stop offset=".62" stop-color="#d52d82"/><stop offset="1" stop-color="#6656c9"/></linearGradient></defs><rect width="100" height="100" rx="24" fill="url(#insta)"/><rect x="23" y="23" width="54" height="54" rx="16" fill="none" stroke="#fff" stroke-width="6"/><circle cx="50" cy="50" r="13" fill="none" stroke="#fff" stroke-width="6"/><circle cx="68" cy="33" r="4" fill="#fff"/></svg>',
 whatsapp:svg('url(#waBg)','<defs><linearGradient id="waBg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#62e783"/><stop offset="1" stop-color="#16a957"/></linearGradient></defs><path d="M50 16a34 34 0 0 0-29 51l-5 18 18-5a34 34 0 1 0 16-64z" fill="none" stroke="#fff" stroke-width="6.5" stroke-linejoin="round"/><path d="M38 32c-3 2-5 6-3 11 4 9 12 17 21 20 5 2 9-1 10-6l-9-6-5 4c-5-2-9-6-11-11l4-4-5-8z" fill="#fff"/>'),
 playstore:'<svg viewBox="0 0 96.3 96.3" xmlns="http://www.w3.org/2000/svg"><rect width="96.3" height="96.3" rx="22" fill="#fff"/><g transform="translate(10.593 10.593) scale(.78)"><path fill="#ea4335" d="M46.884 45.762 10.337 84.18l.006.023c1.121 4.171 4.967 7.243 9.534 7.243a9.9 9.9 0 0 0 5.008-1.346l.116-.069 41.138-23.509z"/><path fill="#fbbc04" d="m83.858 39.22-.035-.023-17.76-10.198-20.009 17.635 20.079 19.883L83.8 56.422c3.097-1.657 5.2-4.89 5.2-8.618 0-3.705-2.074-6.921-5.142-8.584"/><path fill="#4285f4" d="M10.335 11.264A9.5 9.5 0 0 0 10 13.78v67.886c.036.974.115 1.715.337 2.514l37.804-37.434z"/><path fill="#34a853" d="m47.154 47.723 18.915-18.73L24.978 5.398A9.96 9.96 0 0 0 19.877 4c-4.567 0-8.419 3.078-9.54 7.255l-.002.01z"/></g></svg>',
 files:svg('url(#filesBg)','<defs><linearGradient id="filesBg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#6bc5ff"/><stop offset="1" stop-color="#3479db"/></linearGradient></defs><path d="M17 30q0-7 7-7h18l8 9h27q6 0 6 7v31q0 7-7 7H24q-7 0-7-7z" fill="#eaf5ff"/><path d="M17 42h67v29q0 6-7 6H24q-7 0-7-7z" fill="#a8d4ff"/>'),
 pinterest:svg('#fff','<circle cx="50" cy="50" r="43" fill="#e60023"/><path d="M204 6.5C101.4 6.5 0 74.9 0 185.6 0 256 39.6 296 63.6 296c9.9 0 15.6-27.6 15.6-35.4 0-9.3-23.7-29.1-23.7-67.8 0-80.4 61.2-137.4 140.4-137.4 68.1 0 118.5 38.7 118.5 109.8 0 53.1-21.3 152.7-90.3 152.7-24.9 0-46.2-18-46.2-43.8 0-37.8 26.4-74.4 26.4-113.4 0-66.2-93.9-54.2-93.9 25.8 0 16.8 2.1 35.4 9.6 50.7-13.8 59.4-42 147.9-42 209.1 0 18.9 2.7 37.5 4.5 56.4 3.4 3.8 1.7 3.4 6.9 1.5 50.4-69 48.6-82.5 71.4-172.8 12.3 23.4 44.1 36 69.3 36 106.2 0 153.9-103.5 153.9-196.8C384 71.3 298.2 6.5 204 6.5z" fill="#fff" transform="translate(21.2 11.6) scale(.15)"/>'),
 camera:svg('url(#cameraBg)','<defs><linearGradient id="cameraBg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#707782"/><stop offset="1" stop-color="#343a45"/></linearGradient><radialGradient id="lens"><stop stop-color="#7ea1c9"/><stop offset=".32" stop-color="#263c68"/><stop offset=".7" stop-color="#111827"/><stop offset="1" stop-color="#05070b"/></radialGradient></defs><rect x="10" y="28" width="80" height="52" rx="12" fill="#262c36"/><path d="M29 29l5-9h25l6 9" fill="#202630"/><circle cx="50" cy="53" r="23" fill="#0c111b" stroke="#9aa4b1" stroke-width="3"/><circle cx="50" cy="53" r="18" fill="url(#lens)"/><circle cx="43" cy="46" r="5" fill="#b9d6f7" opacity=".35"/><circle cx="77" cy="39" r="4" fill="#c8d5e2"/>'),
 photos:'<svg viewBox="0 0 512 512" xmlns="http://www.w3.org/2000/svg"><rect width="512" height="512" rx="112" fill="#fff"/><g transform="translate(78 78) scale(.695)"><path fill="#ea4335" d="M267.6 0C338.3 0 395.6 57.3 395.6 128s-57.3 128-128 128H256V11.6C256 5.2 261.3 0 267.6 0z"/><path fill="#fbbc04" d="M128 116.4c70.7 0 128 57.3 128 128V256H11.6C5.2 256 0 250.7 0 244.4c0-70.7 57.3-128 128-128z"/><path fill="#34a853" d="M244.4 256H256v244.4c0 6.4-5.2 11.6-11.6 11.6-70.7 0-128-57.3-128-128s57.3-128 128-128z"/><path fill="#4285f4" d="M256 256h244.4c6.4 0 11.6 5.2 11.6 11.6 0 70.7-57.3 128-128 128-70.7 0-128-57.3-128-128V256z"/></g></svg>',
 maps:svg('#fff','<defs><clipPath id="mapsPinClip"><path d="M50 15c-15 0-26 11-26 26 0 17 17 34 24 43 1 2 3 2 4 0 7-9 24-26 24-43 0-15-11-26-26-26z"/></clipPath></defs><g clip-path="url(#mapsPinClip)"><rect x="23" y="14" width="54" height="72" fill="#34a853"/><path d="M20 13h60v31H20z" fill="#4285f4"/><path d="M22 18l29 27-23 23H18V27z" fill="#ea4335"/><path d="M27 55l24-10 14 41H38z" fill="#fbbc04"/><path d="M51 45l29-22v63H51z" fill="#34a853"/></g><circle cx="50" cy="45" r="11" fill="#fff"/>'),
 gmail:'<svg viewBox="0 0 192 192" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><defs><linearGradient id="gmail26green" x1="165" x2="165" y1="44" y2="166" gradientUnits="userSpaceOnUse"><stop stop-color="#60d673"/><stop offset=".17" stop-color="#42c868"/><stop offset=".39" stop-color="#0ebc5f"/><stop offset=".62" stop-color="#00a9bb"/><stop offset=".86" stop-color="#3c90ff"/><stop offset="1" stop-color="#3186ff"/></linearGradient><linearGradient id="gmail26red" x1="8" x2="184" y1="46.13" y2="46.13" gradientUnits="userSpaceOnUse"><stop offset=".08" stop-color="#ff63a0"/><stop offset=".3" stop-color="#fc413d"/><stop offset=".5" stop-color="#fc413d"/><stop offset=".65" stop-color="#fc413d"/><stop offset=".72" stop-color="#fc5c30"/><stop offset=".86" stop-color="#feb10c"/><stop offset=".91" stop-color="#fec700"/><stop offset=".96" stop-color="#ffdb0f"/></linearGradient></defs><rect width="192" height="192" rx="43" fill="#fff"/><g transform="translate(13 13) scale(.865)"><path fill="url(#gmail26green)" d="M146 44h38v110c0 6.627-5.373 12-12 12h-20a6 6 0 0 1-6-6z"/><path fill="#fc413d" d="M46 44H8v110c0 6.627 5.373 12 12 12h20a6 6 0 0 0 6-6z"/><path fill="url(#gmail26red)" d="M39.226 30.456c-8.033-6.752-20.018-5.714-26.77 2.319-6.752 8.032-5.714 20.017 2.319 26.77l76.078 63.949a8 8 0 0 0 10.295 0l76.078-63.95c8.032-6.752 9.07-18.737 2.318-26.77-6.752-8.032-18.737-9.07-26.769-2.318L96 78.18z"/></g></svg>',
 drive:svg('#fff','<g transform="translate(15.08 18.8) scale(.8)"><path fill="#0066da" d="m6.6 66.85 3.85 6.65c.8 1.4 1.95 2.5 3.3 3.3L27.5 53H0c0 1.55.4 3.1 1.2 4.5z"/><path fill="#00ac47" d="M43.65 25 29.9 1.2c-1.35.8-2.5 1.9-3.3 3.3l-25.4 44A9.06 9.06 0 0 0 0 53h27.5z"/><path fill="#ea4335" d="M73.55 76.8c1.35-.8 2.5-1.9 3.3-3.3l1.6-2.75L86.1 57.5c.8-1.4 1.2-2.95 1.2-4.5H59.798l5.852 11.5z"/><path fill="#00832d" d="M43.65 25 57.4 1.2C56.05.4 54.5 0 52.9 0H34.4c-1.6 0-3.15.45-4.5 1.2z"/><path fill="#2684fc" d="M59.8 53H27.5L13.75 76.8c1.35.8 2.9 1.2 4.5 1.2h50.8c1.6 0 3.15-.45 4.5-1.2z"/><path fill="#ffba00" d="m73.4 26.5-12.7-22c-.8-1.4-1.95-2.5-3.3-3.3L43.65 25 59.8 53h27.45c0-1.55-.4-3.1-1.2-4.5z"/></g>'),
 clock:svg('#151922','<circle cx="50" cy="50" r="38" fill="#f5f7fb"/><circle cx="50" cy="50" r="34" fill="none" stroke="#9aa3b2" stroke-width="2"/><g stroke="#657081" stroke-width="2" stroke-linecap="round"><path d="M50 20v5M50 75v5M20 50h5M75 50h5"/></g><path d="M50 50V28M50 50l18 10" stroke="#343b48" stroke-width="4" stroke-linecap="round"/><circle cx="50" cy="50" r="4" fill="#4285f4"/>'),
 calendar:'',
 contacts:svg('#f5f5f7','<circle cx="50" cy="38" r="17" fill="#6f94d5"/><path d="M19 83c2-17 13-26 31-26s29 9 31 26z" fill="#6f94d5"/><circle cx="50" cy="50" r="39" fill="none" stroke="#d7dbe3" stroke-width="2"/>'),
 phone:svg('url(#phoneBg)','<defs><linearGradient id="phoneBg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#52d778"/><stop offset="1" stop-color="#0b9d58"/></linearGradient></defs><path d="M31 19c-5 1-9 7-8 13 4 20 23 39 43 43 6 1 12-3 14-8l-15-10-8 8c-9-4-17-12-21-21l8-8z" fill="#fff" transform="scale(.88) translate(7 7)"/>'),
 messages:svg('url(#msgBg)','<defs><linearGradient id="msgBg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#60d58a"/><stop offset="1" stop-color="#159f72"/></linearGradient></defs><path d="M50 18c-20 0-35 13-35 30 0 10 6 19 16 24l-4 12 16-6c3 1 5 1 8 1 20 0 35-13 35-31S70 18 50 18z" fill="#fff"/><path d="M31 48h38M31 59h24" stroke="#39b77b" stroke-width="5" stroke-linecap="round"/>'),
 chrome:svg('#f8f9fa','<circle cx="50" cy="50" r="40" fill="#fbbc04"/><path d="M50 50H10A40 40 0 0 1 85.5 30H50z" fill="#ea4335"/><path d="M50 50l20 34.6A40 40 0 0 1 10 50z" fill="#34a853"/><path d="M85.5 30A40 40 0 0 1 70 84.6L50 50z" fill="#fbbc04"/><circle cx="50" cy="50" r="18.5" fill="#4285f4" stroke="#eaf0fa" stroke-width="5"/>'),
 notes:svg('#f5c84c','<rect x="21" y="13" width="58" height="74" rx="9" fill="#fffefa"/><rect x="21" y="13" width="58" height="17" rx="9" fill="#f4c548"/><path d="M33 43h34M33 54h34M33 65h25" stroke="#c3c5cb" stroke-width="4" stroke-linecap="round"/><path d="M21 30h58" stroke="#e3b738" stroke-width="1.5"/>'),
 stopwatch:'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><defs><radialGradient id="clockIconSphere" cx="48%" cy="48%" r="68%"><stop offset="0" stop-color="#9294fb"/><stop offset=".28" stop-color="#7c8bf9"/><stop offset=".68" stop-color="#5583f5"/><stop offset="1" stop-color="#3470e8"/></radialGradient><linearGradient id="clockIconGloss" x1=".18" y1="0" x2=".82" y2="1"><stop offset="0" stop-color="#8ca5ff" stop-opacity=".35"/><stop offset=".55" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#183fbd" stop-opacity=".16"/></linearGradient><linearGradient id="clockIconBlueHand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#263ce0"/><stop offset="1" stop-color="#1835d3"/></linearGradient><filter id="clockIconShadow" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="1.8" result="blur"/><feOffset dy="1.4" result="offset"/><feComponentTransfer><feFuncA type="linear" slope=".2"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter><filter id="clockHandShadow" x="-35%" y="-35%" width="170%" height="170%"><feGaussianBlur in="SourceAlpha" stdDeviation=".7" result="blur"/><feOffset dy=".7"/><feComponentTransfer><feFuncA type="linear" slope=".18"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><rect width="100" height="100" rx="19" fill="#fff"/><rect x="1" y="1" width="98" height="98" rx="18" fill="#fafafa" opacity=".35"/><circle cx="50" cy="50" r="36.2" fill="#3f69db" opacity=".17" filter="url(#clockIconShadow)"/><circle cx="50" cy="49.8" r="36.2" fill="url(#clockIconSphere)"/><circle cx="50" cy="49.8" r="36.2" fill="url(#clockIconGloss)"/><path d="M47.2 50.1 69.8 45.4" fill="none" stroke="url(#clockIconBlueHand)" stroke-width="9.2" stroke-linecap="round" filter="url(#clockHandShadow)"/><path d="M47.4 50.2 24.1 63.8" fill="none" stroke="#fff" stroke-width="8.4" stroke-linecap="round" filter="url(#clockHandShadow)"/><circle cx="47.4" cy="50.2" r="4.1" fill="#fff" opacity=".98"/></svg>',
};
ICONS.claude=svg('#D97757','<path d="M14.1432 24.1335 L28.2954 32.0748 L28.5324 32.7669 L28.2954 33.1494 L27.6033 33.1494 L25.2354 33.2952 L17.1486 33.5139 L10.1361 33.8052 L3.3423 34.1694 L1.6302 34.5339 L0.0273 36.6465 L0.1911 37.7031 L1.6302 38.6685 L3.6882 38.4861 L8.2419 38.1765 L15.072 37.7031 L20.0262 37.4115 L27.3666 36.6465 L28.5324 36.6465 L28.6962 37.1202 L28.2954 37.4115 L27.9858 37.7031 L20.919 42.4932 L13.269 47.5569 L9.2622 50.4711 L7.0947 51.9465 L6.0018 53.3307 L5.5284 56.3541 L7.4955 58.5216 L10.1364 58.3395 L10.8102 58.1574 L13.4877 56.0994 L19.2069 51.6732 L26.6748 46.1724 L27.7677 45.2619 L28.2048 45.5715 L28.2594 45.7899 L27.7674 46.6098 L23.7057 53.9499 L19.3707 61.4178 L17.4402 64.5138 L16.9302 66.372 C16.7481 67.137 16.6206 67.7742 16.6206 68.5575 L18.861 71.5995 L20.0991 72 L23.0862 71.5992 L24.3432 70.5066 L26.2008 66.2625 L29.2062 59.5779 L33.8691 50.4891 L35.235 47.7936 L35.9637 45.2982 L36.2367 44.5332 L36.7104 44.5332 L36.7104 44.9703 L37.0929 50.0883 L37.8033 56.3724 L38.4954 64.4595 L38.7321 66.7362 L39.8613 69.4683 L42.1017 70.9437 L43.8501 70.1058 L45.2892 68.0478 L45.0888 66.7179 L44.2329 61.1628 L42.5571 52.4565 L41.4642 46.6278 L42.1017 46.6278 L42.8304 47.3565 L45.7809 51.2724 L50.7351 57.4653 L52.9209 59.9241 L55.4709 62.6379 L57.1101 63.9312 L60.2064 63.9312 L62.4834 60.5433 L61.4634 57.0462 L58.2759 53.0028 L55.6347 49.5786 L51.8463 44.4786 L49.4784 40.3986 L49.6971 40.0707 L50.2617 40.1256 L58.8222 41.9466 L63.4485 42.7848 L68.9673 43.7319 L71.4627 42.5661 L71.7357 41.3823 L70.7523 38.9598 L64.8513 37.5027 L57.9297 36.1185 L47.6205 33.6777 L47.493 33.5865 L47.6388 33.4044 L52.2834 32.9673 L54.2688 32.8581 L59.1318 32.8581 L68.1843 32.184 L70.5519 30.618 L71.9727 28.7052 L71.7357 27.2481 L68.0931 25.3902 L63.1752 26.556 L51.7002 29.2881 L47.7663 30.2718 L47.2197 30.2718 L47.2197 29.9439 L50.4984 26.7381 L56.5089 21.3105 L64.0314 14.3163 L64.4139 12.5859 L63.4485 11.2197 L62.4285 11.3655 L55.8168 16.338 L53.2668 18.5784 L47.493 23.4414 L47.1105 23.4414 L47.1105 22.9314 L48.4401 20.9826 L55.4709 10.4184 L55.8351 7.1763 L55.3251 6.12 L53.5038 5.4825 L51.5001 5.8467 L47.3838 11.6205 L43.14 18.123 L39.7158 23.9514 L39.2967 23.7144 L37.2747 1.9488 L36.3279 0.8379 L34.1421 0 L32.3208 1.3842 L31.3554 3.6246 L32.3208 8.0505 L33.4866 13.8243 L34.4337 18.4143 L35.2896 24.1155 L35.7996 26.0097 L35.7633 26.1372 L35.3442 26.0826 L31.0458 20.181 L24.507 11.3472 L19.3341 5.8104 L18.0957 5.3184 L15.9465 6.4296 L16.1466 8.415 L17.349 10.1817 L24.507 19.2888 L28.8237 24.9348 L31.6107 28.1952 L31.5921 28.6689 L31.4283 28.6689 L12.4128 16.3197 L9.0249 15.8826 L7.5678 17.2488 L7.7502 19.4889 L8.4423 20.2176 L14.1615 24.1518 Z" transform="translate(15 15)" fill="#FAF9F5"/>');

var NOTES_LOGO_URL='https://play-lh.googleusercontent.com/VUmyYmxyoYYx8UFXOre1d-9__jMcf66yVKUInCw2Mfj2JJ9H_urA92Ga57Tu6J9ikCBG1kFlNX1vmo2HNOwUWg';
var SETTINGS_ICON_URL='https://user.uploads.dev/file/aa159e4552c7eedf02632aeb193cd81c.png';
var FILES_ICON_URL='https://user.uploads.dev/file/3649ea191a08df63364bd36607ac7672.png';
var MERCADO_PAGO_ICON_URL='https://eu-images.contentstack.com/v3/assets/blt7dacf616844cf077/blt05344ad284ee955c/68387c29ad26d4654d83ba32/Mercado_Pago_1280.jpg';
ICONS.notes='<img class="notes-app-logo" src="'+NOTES_LOGO_URL+'" alt="" draggable="false">';
/* Ícone do Relógio: SVG incorporado no HTML; não usa user.uploads.dev nem outro host. */
/* Usa a imagem PNG exata fornecida para o app Ajustes. */
ICONS.settings='<img class="settings-app-logo" src="'+SETTINGS_ICON_URL+'" alt="" draggable="false">';
ICONS.files='<img class="files-app-logo" src="'+FILES_ICON_URL+'" alt="" draggable="false">';
ICONS.mercadopago='<img class="mercadopago-app-logo" src="'+MERCADO_PAGO_ICON_URL+'" alt="Ícone oficial do aplicativo Mercado Pago" draggable="false">';
function cacheRemoteAppImages(){
 try{
  if(!('caches' in window))return;
  caches.open('dfb-v47-mercadopago-white-background-zero').then(function(cache){
   return Promise.all([NOTES_LOGO_URL,SETTINGS_ICON_URL,FILES_ICON_URL,MERCADO_PAGO_ICON_URL].map(function(assetUrl){
    return cache.match(assetUrl).then(function(found){
     if(found)return;
     var req=new Request(assetUrl,{mode:'no-cors'});
     return fetch(req).then(function(response){
      if(response&&(response.ok||response.type==='opaque'))return cache.put(assetUrl,response.clone());
     }).catch(function(){});
    });
   }));
  }).catch(function(){});
 }catch(e){}
}
cacheRemoteAppImages();

var APPS={
 playstore:['Play Store','#fff'],youtube:['YouTube','#fff'],spotify:['Spotify','#0b0d0f'],tiktok:['TikTok','#090a0f'],
 files:['Meus arquivos','#f4f8ff'],settings:['Ajustes','#303a4b'],brave:['Brave','#fff'],chatgpt:['ChatGPT','#f5f5f4'],pinterest:['Pinterest','#e60023'],
 telegramx:['Telegram X','#fff'],claude:['Claude','#dc8068'],instagram:['Instagram','#d52d82'],whatsapp:['WhatsApp','#16a957'],
 maps:['Maps','#f6f7f8'],gmail:['Gmail','#fff'],drive:['Drive','#fff'],calendar:['Agenda','#fff'],chrome:['Chrome','#fff'],
 notes:['Notas','#f5c84c'],stopwatch:['Relógio','#17191d'],photos:['Fotos','#fff'],mercadopago:['Mercado Pago','#ffe600']
};
function calendarIconHTML(){
 /* Ícone de Agenda mais contido: fundo branco e calendário centralizado,
    com o dia local em algarismos normais, sem dependência de imagens externas. */
 var day=String(new Date().getDate());
 var fontSize=day.length>1?35:39;
 return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'+
  '<rect width="100" height="100" rx="24" fill="#fff"/>'+
  '<g transform="translate(5.49 5.49) scale(.89)">'+
  '<rect x="9" y="9" width="82" height="82" rx="14" fill="#1a73e8"/>'+
  '<path d="M73 9h18v18H73z" fill="#1967d2"/>'+
  '<path d="M73 27h18v46H73z" fill="#34a853"/>'+
  '<path d="M9 73h18v18H9z" fill="#1967d2"/>'+
  '<path d="M27 73h46v18H27z" fill="#fbbc04"/>'+
  '<path d="M73 73h18L73 91z" fill="#ea4335"/>'+
  '<path d="M27 27H73V73H27z" fill="#fff"/>'+
  '<text x="50" y="51" text-anchor="middle" dominant-baseline="middle"'+
   ' class="calendar-day-number" font-family="Arial,Roboto,sans-serif" font-size="'+fontSize+'" font-weight="700" fill="#1a73e8">'+day+'</text>'+
  '</g></svg>';
}
function iconHTML(id){
 var inside=id==='calendar'?calendarIconHTML():(ICONS[id]||ICONS.notes);
 return '<div class="app-icon" aria-hidden="true">'+inside+'</div>';
}
function refreshCalendarDay(){
 var day=String(new Date().getDate()),size=day.length>1?'35':'39';
 $$('.calendar-day-number').forEach(function(node){node.textContent=day;node.setAttribute('font-size',size)});
}
/* Mantém o número correto mesmo se a tela ficar aberta durante a virada do dia. */
setInterval(refreshCalendarDay,60000);
document.addEventListener('visibilitychange',refreshCalendarDay);
function appHTML(id,digit,label){if(!APPS[id])return '';return '<button class="app" type="button" data-id="'+id+'"'+(digit!==null&&digit!==undefined?' data-digit="'+digit+'"':'')+' aria-label="'+esc(APPS[id][0])+'">'+iconHTML(id)+(label===false?'':'<span class="app-label">'+esc(APPS[id][0])+'</span>')+'</button>'}
var NUMBER_PAGE_1=['playstore','youtube','spotify','tiktok','files','settings','brave','chatgpt','pinterest'];
var NUMBER_PAGE_2=['telegramx','claude','instagram','whatsapp','maps','gmail','drive','calendar','chrome','mercadopago'];
var PAGES=[];
var HOME_DOCK=['photos'];
function buildPages(){
 // Grade fixa original: os aplicativos não podem ser arrastados ou reordenados.
 PAGES=[NUMBER_PAGE_1.slice(0,9),NUMBER_PAGE_2.slice(0,10),['notes','stopwatch']];
 HOME_DOCK=['photos'];
}
function renderHome(){
 buildPages();
 var searchWidget='<div class="searchbar" id="searchbar"><svg class="glogo" viewBox="0 0 48 48" aria-hidden="true"><path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11a9.4 9.4 0 0 1-4.1 6.2l6.4 5C41 35.8 43.6 30.7 43.6 24.5z"/><path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.4-4.9l-6.4-5c-1.8 1.2-4.1 1.9-7 1.9-5.4 0-10-3.6-11.6-8.6l-6.6 5.1C9.2 39.4 16 44 24 44z"/><path fill="#FBBC05" d="M12.4 27.4a12 12 0 0 1 0-6.8l-6.6-5.1a20 20 0 0 0 0 17z"/><path fill="#EA4335" d="M24 11.9c3 0 5.7 1 7.8 3.1l5.8-5.8C34.1 6.1 29.5 4 24 4 16 4 9.2 8.6 5.8 15.5l6.6 5.1c1.6-5.1 6.2-8.7 11.6-8.7z"/></svg><input id="homeSearch" type="search" placeholder="" autocomplete="off" aria-label="Pesquisar"><div class="search-tools"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><circle cx="12" cy="12" r="3"/></svg></div></div>';
 $track.innerHTML=PAGES.map(function(ids,pi){return '<div class="page" data-page="'+pi+'">'+(pi===0?searchWidget:'')+ids.map(function(id,i){var digit=i<9?i+1:0;return appHTML(id,digit,true)}).join('')+'</div>'}).join('');
 $dots.innerHTML=PAGES.map(function(_,i){return '<button type="button" aria-label="Página '+(i+1)+'" data-page-to="'+i+'" class="'+(i===S.page?'active':'')+'"></button>'}).join('');
 $dock.innerHTML=HOME_DOCK.map(function(id){return appHTML(id,null,false)}).join('');
 setPage(Math.min(S.page,PAGES.length-1),false);
 // O campo de pesquisa só existe depois que renderHome injeta o widget no DOM.
 var homeSearch=$('#homeSearch');
 if(homeSearch){
  homeSearch.addEventListener('keydown',function(e){
   if(e.key==='Enter'&&this.value.trim()){showSnack('Pesquisa: '+this.value.trim());this.blur()}
  });
  homeSearch.addEventListener('focus',function(){showToast('Pesquisa do dispositivo')});
 }
}
function setPage(n,animate){S.page=Math.max(0,Math.min(PAGES.length-1,n));$home.classList.toggle('page-other',S.page!==0);$track.style.transition=animate===false?'none':'';$track.style.transform='translate3d('+(-S.page*($pager.clientWidth||1))+'px,0,0)';$$('#dots button').forEach(function(b,i){b.classList.toggle('active',i===S.page)});}
function saveSequence(){try{localStorage.setItem('moto_force_sequence',JSON.stringify(S.seq));if(S.timerForce!==null)localStorage.setItem('moto_timer_force',String(S.timerForce));else localStorage.removeItem('moto_timer_force')}catch(e){}}
function loadSequence(){
 // Uma página recém-carregada começa sem seleção. Não restaura um Force antigo
 // do localStorage, pois isso fazia o valor anterior (normalmente 1) parecer
 // selecionado mesmo quando nenhum aplicativo havia sido tocado nesta sessão.
 S.seq=[];S.timerForce=null;
 try{localStorage.removeItem('moto_force_sequence');localStorage.removeItem('moto_timer_force')}catch(e){}
}
function showSnack(msg){var el=$('#snackbar');el.textContent=msg;el.classList.add('show');clearTimeout(snackTimer);snackTimer=setTimeout(function(){el.classList.remove('show')},1900)}
function showToast(msg){var el=$('#toast');el.textContent=msg;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(function(){el.classList.remove('show')},1900)}
function getNumber(){
 if(S.timerForce!==null)return S.timerForce;
 if(!S.seq.length)return null;
 // O primeiro dígito já define um Force; o segundo, inclusive 0, é concatenado.
 var first=parseInt(S.seq[0],10);
 if(!Number.isFinite(first))return null;
 first=Math.max(0,Math.min(9,first));
 if(cfg.digits===1||S.seq.length<2)return first;
 var second=parseInt(S.seq[1],10);
 if(!Number.isFinite(second))return first;
 second=Math.max(0,Math.min(9,second));
 return parseInt(String(first)+String(second),10);
}
function showForceLock(){
 var lock=$('#forceLock'),input=$('#forceLockCode'),sourceWallpaper=$wallpaper,screen=$('#screen');
 if(!lock||!cfg.password_force)return;

 if(screen)screen.classList.add('force-lock-active');
 if($home)$home.style.setProperty('display','none','important');

 // Renderiza uma cópia do wallpaper atual dentro do bloqueio, sem mostrar a home atrás.
 var lockWallpaper=$('.force-lock-wallpaper',lock);
 if(sourceWallpaper&&!lockWallpaper){
  lockWallpaper=sourceWallpaper.cloneNode(false);
  lockWallpaper.removeAttribute('id');
  lockWallpaper.classList.add('force-lock-wallpaper');
  lock.insertBefore(lockWallpaper,lock.firstChild);
 }
 if(sourceWallpaper&&lockWallpaper){
  var sourceStyle=window.getComputedStyle(sourceWallpaper);
  lockWallpaper.style.setProperty('position','absolute','important');
  lockWallpaper.style.setProperty('inset','0','important');
  lockWallpaper.style.setProperty('z-index','0','important');
  lockWallpaper.style.setProperty('display','block','important');
  lockWallpaper.style.setProperty('visibility','visible','important');
  lockWallpaper.style.setProperty('opacity','1','important');
  lockWallpaper.style.setProperty('background-color',sourceStyle.backgroundColor,'important');
  lockWallpaper.style.setProperty('background-image',sourceStyle.backgroundImage,'important');
  lockWallpaper.style.setProperty('background-size',sourceStyle.backgroundSize,'important');
  lockWallpaper.style.setProperty('background-position',sourceStyle.backgroundPosition,'important');
  lockWallpaper.style.setProperty('background-repeat',sourceStyle.backgroundRepeat,'important');
 }
 if(!$('.force-lock-dim',lock)){
  var dim=document.createElement('div');
  dim.className='force-lock-dim';
  dim.setAttribute('aria-hidden','true');
  lock.appendChild(dim);
 }

 lock.hidden=false;
 setForceLockVisibility(false);
 lock.classList.remove('keyboard-active');
 lock._keyboardBaseHeight=measureForceLockBaseHeight(lock);
 var lockEntry=$('.force-lock-entry',lock);
 var lockEmergency=$('#forceLockEmergency',lock);
 if(lockEntry)lockEntry.style.setProperty('--force-lock-keyboard-shift','0px');
 if(lockEmergency&&lockEmergency.parentNode!==lock)lock.appendChild(lockEmergency);
 // A tela abre sem foco automático: o grupo só sobe após toque no campo.
}
function forceCodeToNumber(raw){
 var code=String(raw==null?'':raw).trim();
 if(!code)return null;

 // Sequências numéricas podem ter qualquer comprimento sem perder precisão.
 // O ciclo 2600 preserva a posição equivalente em listas de 100, 52 e 10 itens.
 if(/^[0-9]+$/.test(code)){
  var remainder=0,hasNonZero=false;
  for(var i=0;i<code.length;i++){
   var digit=code.charCodeAt(i)-48;
   if(digit!==0)hasNonZero=true;
   remainder=(remainder*10+digit)%2600;
  }
  return remainder===0&&hasNonZero?2600:remainder;
 }

 // Entradas com letras ou símbolos também geram uma seleção estável.
 var hash=2166136261;
 for(var j=0;j<code.length;j++){
  hash^=code.charCodeAt(j);
  hash=Math.imul(hash,16777619);
 }
 return (hash>>>0)||1;
}
function forceLockGetValue(element){
 if(!element)return '';
 if(typeof element.value==='string')return element.value;
 return String(element.textContent||'').replace(/\u00a0/g,' ');
}
function forceLockSetValue(element,value){
 if(!element)return;
 if(typeof element.value==='string')element.value=String(value==null?'':value);
 else element.textContent=String(value==null?'':value);
 updateForceLockMask();
}
function updateForceLockMask(){
 var mask=$('#forceLockMask'),text=forceLockGetValue(forceLockCode);
 if(mask)mask.textContent=Array.from(text).map(function(){return '•'}).join('');
}
function unlockWithForce(raw){
 var lock=$('#forceLock'),input=$('#forceLockCode'),screen=$('#screen');
 if(lock&&lock._unlocking)return true;
 var value=forceCodeToNumber(raw);
 if(value===null)return false;
 S.seq=[];S.timerForce=value;saveSequence();

 // Fecha o teclado e deixa a tela inicial aparecer por trás do painel de bloqueio.
 if(input){input.blur();forceLockSetValue(input,'');}
 if($home){$home.style.removeProperty('display');$home.classList.remove('hidden');}
 if(screen)screen.classList.remove('force-lock-active');

 var reducedMotion=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 var duration=reducedMotion?120:480;

 function finishUnlock(){
  if(!lock)return;
  if(lock._unlockTimer){clearTimeout(lock._unlockTimer);lock._unlockTimer=null;}
  if(lock._unlockAnimation){
   lock._unlockAnimation.onfinish=null;
   lock._unlockAnimation.oncancel=null;
   try{lock._unlockAnimation.cancel()}catch(e){}
   lock._unlockAnimation=null;
  }
  lock.hidden=true;
  lock._unlocking=false;
  lock.classList.remove('is-unlocking','keyboard-active');
  lock.style.removeProperty('will-change');
  var lockWallpaper=$('.force-lock-wallpaper',lock),dim=$('.force-lock-dim',lock);
  if(lockWallpaper)lockWallpaper.remove();
  if(dim)dim.remove();
  if(navigator.vibrate)try{navigator.vibrate(24)}catch(e){}
 }

 if(lock){
  lock._unlocking=true;
  lock.classList.remove('keyboard-active','is-unlocking');
  lock.style.setProperty('will-change','opacity, transform');
  // Web Animations API torna a transição explícita e independente do CSS carregado.
  if(typeof lock.animate==='function'){
   try{
    var animation=lock.animate([
     {opacity:1,transform:'translate3d(0,0,0) scale(1)'},
     {opacity:.76,transform:'translate3d(0,-3px,0) scale(1.015)',offset:.55},
     {opacity:0,transform:'translate3d(0,-8px,0) scale(1.035)'}
    ],{duration:duration,easing:'cubic-bezier(.22,.61,.36,1)',fill:'forwards'});
    lock._unlockAnimation=animation;
    animation.onfinish=finishUnlock;
    lock._unlockTimer=setTimeout(finishUnlock,duration+180);
   }catch(e){
    lock.classList.add('is-unlocking');
    lock._unlockTimer=setTimeout(finishUnlock,duration+180);
   }
  }else{
   lock.classList.add('is-unlocking');
   lock._unlockTimer=setTimeout(finishUnlock,duration+180);
  }
 }else{
  if(navigator.vibrate)try{navigator.vibrate(24)}catch(e){}
 }
 return true;
}
var forceLockCode=$('#forceLockCode');
var forceLockToggle=$('#forceLockToggle');
function setForceLockVisibility(visible){
 if(!forceLockCode||!forceLockToggle)return;
 forceLockCode.setAttribute('data-visible',visible?'true':'false');
 updateForceLockMask();
 forceLockToggle.setAttribute('aria-pressed',visible?'true':'false');
 forceLockToggle.setAttribute('aria-label',visible?'Ocultar senha':'Mostrar senha');
 forceLockToggle.innerHTML=visible
  ?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 3 18 18M10.6 6.2A10.9 10.9 0 0 1 12 6c6 0 9.5 6 9.5 6a16.2 16.2 0 0 1-3 3.6M6.2 6.2C3.8 7.8 2.5 12 2.5 12s3.5 6 9.5 6a10 10 0 0 0 3.3-.5"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>'
  :'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.6"/></svg>';
}
if(forceLockToggle){
 forceLockToggle.addEventListener('pointerdown',function(e){e.preventDefault()});
 forceLockToggle.addEventListener('click',function(){
  setForceLockVisibility(!forceLockCode||forceLockCode.getAttribute('data-visible')!=='true');
 });
}
function measureForceLockBaseHeight(lock){
 return Math.max(
  lock&&lock.clientHeight||0,
  window.innerHeight||0,
  document.documentElement.clientHeight||0
 );
}
function updateForceLockKeyboardPosition(){
 var lock=$('#forceLock'),entry=lock&&$('.force-lock-entry',lock),emergency=lock&&$('#forceLockEmergency',lock);
 if(!lock||!entry||lock.hidden)return;
 if(!lock.classList.contains('keyboard-active')){
  entry.style.setProperty('--force-lock-keyboard-shift','0px');
  lock.style.removeProperty('--force-lock-emergency-top');
  return;
 }
 var viewport=window.visualViewport;
 var base=lock._keyboardBaseHeight||measureForceLockBaseHeight(lock);
 var fallbackHeight=window.innerHeight||document.documentElement.clientHeight||base;
 var visibleHeight=viewport&&viewport.height>0?viewport.height:Math.min(base,fallbackHeight);
 var offsetTop=viewport&&Number.isFinite(viewport.offsetTop)?viewport.offsetTop:0;
 // Centraliza a entrada dentro da parte da tela que continua visível acima do teclado.
 var targetBeforeKeyboard=base*.45;
 var targetWithKeyboard=offsetTop+visibleHeight*.45;
 var shift=Math.max(0,targetBeforeKeyboard-targetWithKeyboard);
 entry.style.setProperty('--force-lock-keyboard-shift',Math.round(shift)+'px');
 if(emergency){
  var lockRect=lock.getBoundingClientRect();
  var buttonHeight=emergency.offsetHeight||32;
  var bottomGap=22;
  var top=offsetTop+visibleHeight-bottomGap-buttonHeight-lockRect.top;
  var maxTop=Math.max(8,(lock.clientHeight||base)-buttonHeight-8);
  top=Math.max(8,Math.min(maxTop,top));
  lock.style.setProperty('--force-lock-emergency-top',Math.round(top)+'px');
 }
}
function scheduleForceLockKeyboardPosition(){
 var lock=$('#forceLock');
 if(!lock||lock.hidden||lock._keyboardPositionFrame)return;
 if(window.requestAnimationFrame){
  lock._keyboardPositionFrame=requestAnimationFrame(function(){
   lock._keyboardPositionFrame=null;
   updateForceLockKeyboardPosition();
  });
 }else{
  lock._keyboardPositionFrame=setTimeout(function(){
   lock._keyboardPositionFrame=null;
   updateForceLockKeyboardPosition();
  },16);
 }
}
if(window.visualViewport){
 window.visualViewport.addEventListener('resize',scheduleForceLockKeyboardPosition);
 window.visualViewport.addEventListener('scroll',scheduleForceLockKeyboardPosition);
}
window.addEventListener('resize',scheduleForceLockKeyboardPosition);
if(forceLockCode){
 forceLockCode.addEventListener('input',updateForceLockMask);
 forceLockCode.addEventListener('beforeinput',function(e){
  if(e.inputType==='insertParagraph'||e.inputType==='insertLineBreak')e.preventDefault();
 });
 forceLockCode.addEventListener('focus',function(){
  var lock=$('#forceLock');
  if(lock){
   if(lock._keyboardBlurTimer){clearTimeout(lock._keyboardBlurTimer);lock._keyboardBlurTimer=null;}
   // Usa a altura guardada quando a tela de senha foi aberta, antes do teclado aparecer.
   if(!lock._keyboardBaseHeight)lock._keyboardBaseHeight=measureForceLockBaseHeight(lock);
   lock.classList.add('keyboard-active');
   scheduleForceLockKeyboardPosition();
   [80,180,320,520,760].forEach(function(delay){
    setTimeout(scheduleForceLockKeyboardPosition,delay);
   });
  }
 });
 forceLockCode.addEventListener('blur',function(){
  var lock=$('#forceLock');
  if(lock){
   // Mantém o botão na área visível enquanto o teclado fecha e o toque termina.
   if(lock._keyboardBlurTimer)clearTimeout(lock._keyboardBlurTimer);
   lock._keyboardBlurTimer=setTimeout(function(){
    if(document.activeElement===forceLockCode){lock._keyboardBlurTimer=null;return;}
    lock.classList.remove('keyboard-active');
    var entry=$('.force-lock-entry',lock);
    if(entry)entry.style.setProperty('--force-lock-keyboard-shift','0px');
    lock.style.removeProperty('--force-lock-emergency-top');
    lock._keyboardBaseHeight=measureForceLockBaseHeight(lock);
    lock._keyboardBlurTimer=null;
   },420);
  }
 });
}
if(forceLockCode)forceLockCode.addEventListener('keydown',function(e){
 if(e.key==='Enter'){
  e.preventDefault();
  unlockWithForce(forceLockGetValue(this));
 }
});
updateForceLockMask();
var forceLockEmergency=$('#forceLockEmergency');
if(forceLockEmergency)forceLockEmergency.addEventListener('click',function(){
 showToast('Recurso de emergência não configurado nesta demonstração');
});
function resetSequence(){S.seq=[];S.timerForce=null;saveSequence()}
function recordDigit(page,digit){
 if(page<0||page>1||!Number.isInteger(digit)||digit<0||digit>9)return false;
 S.timerForce=null;
 if(page===0){
  // Selecionar na primeira tela sempre inicia/substitui o Force.
  S.seq=[digit];
 }else if(cfg.digits===1){
  // Em modo de um dígito, a seleção já feita na primeira tela permanece.
  // Se ainda não existe seleção, a segunda tela também pode iniciar o Force.
  if(!S.seq.length)S.seq=[digit];
 }else if(S.seq.length){
  // Na segunda tela, acrescenta o dígito à seleção já feita na primeira.
  S.seq=[S.seq[0],digit];
 }else{
  // Permite selecionar somente um dígito na segunda tela.
  S.seq=[digit];
 }
 saveSequence();
 if(navigator.vibrate)try{navigator.vibrate(18)}catch(e){}
 return true;
}
/* Force: deslize horizontalmente para trocar de página e selecionar os dígitos. */
$pager.addEventListener('pointerdown',function(e){
 if(S.open||e.button===2)return;
 var app=e.target.closest('.app');
 drag={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,dy:0,moved:false,horizontal:false,sourcePage:S.page,digit:app&&app.hasAttribute('data-digit')?parseInt(app.dataset.digit,10):null,startedAt:Date.now()};
 $track.style.transition='none';
});
window.addEventListener('pointermove',function(e){
 if(!drag||e.pointerId!==drag.id)return;
 drag.dx=e.clientX-drag.x;drag.dy=e.clientY-drag.y;
 if(Math.abs(drag.dx)>9||Math.abs(drag.dy)>9)drag.moved=true;
 if(!drag.horizontal&&Math.abs(drag.dx)>Math.abs(drag.dy)+4)drag.horizontal=true;
 if(drag.horizontal){
  e.preventDefault();
  var width=$pager.clientWidth||1,base=-drag.sourcePage*width;
  var t=base+drag.dx,min=-(PAGES.length-1)*width,max=0;
  if(t>max)t=max+(t-max)*.23;
  if(t<min)t=min+(t-min)*.23;
  dragPendingTransform=t;
  if(dragFrame===null){
   dragFrame=requestAnimationFrame(function(){
    dragFrame=null;
    if(!drag)return;
    $track.style.transform='translate3d('+dragPendingTransform+'px,0,0)';
   });
  }
 }
});
function finishDrag(e){
 if(!drag||e.pointerId!==drag.id)return;
 var g=drag;drag=null;
 if(dragFrame!==null){cancelAnimationFrame(dragFrame);dragFrame=null;}
 var width=$pager.clientWidth||1,dx=g.dx,dt=Math.max(1,Date.now()-g.startedAt),velocity=dx/dt;
 if(g.horizontal){suppressClick=true;setTimeout(function(){suppressClick=false},260);$track.style.transition='';
  if(g.sourceType==='dock'){setPage(g.sourcePage,true);return;}
  var next=g.sourcePage;
  if(dx<-Math.max(48,width*.16)||velocity<-.48)next=Math.min(PAGES.length-1,g.sourcePage+1);
  else if(dx>Math.max(48,width*.16)||velocity>.48)next=Math.max(0,g.sourcePage-1);
  if(next===g.sourcePage){setPage(g.sourcePage,true);return}
  if(next===g.sourcePage+1&&g.sourcePage<=1&&g.digit!==null&&g.digit!==undefined){recordDigit(g.sourcePage,g.digit)}
  if(next<g.sourcePage&&g.sourcePage===1){S.seq=S.seq.slice(0,1);saveSequence()}
  setPage(next,true);return;
 }
 $track.style.transition='';
}
window.addEventListener('pointerup',finishDrag);window.addEventListener('pointercancel',finishDrag);
$pager.addEventListener('click',function(e){
 if(suppressClick||S.open)return;
 var app=e.target.closest('.app');if(app){blankTapCount=0;clearTimeout(blankTapTimer);openApp(app.dataset.id,app)}
});
$dock.addEventListener('click',function(e){if(suppressClick)return;var app=e.target.closest('.app');if(app&&!S.open)openApp(app.dataset.id,app)});
$home.addEventListener('click',function(e){
 if(suppressClick||S.open||S.page!==0)return;
 if(e.target.closest('.app,.searchbar,.page-indicators,.home-dock'))return;
 blankTapCount++;clearTimeout(blankTapTimer);blankTapTimer=setTimeout(function(){blankTapCount=0},1500);
 if(blankTapCount>=4){blankTapCount=0;clearTimeout(blankTapTimer);wallpaperPicker.click()}
});
$dots.addEventListener('click',function(e){var b=e.target.closest('[data-page-to]');if(!b)return;var n=parseInt(b.dataset.pageTo,10);if(n>S.page){setPage(n,true)}else{if(n===0&&S.page>0){S.seq=[];saveSequence()}setPage(n,true)}});
/* Pressionar os indicadores por mais tempo limpa a sequência, sem barra de sistema. */
var dotHold=null;$dots.addEventListener('pointerdown',function(){dotHold=setTimeout(resetSequence,850)});['pointerup','pointerleave','pointercancel'].forEach(function(ev){$dots.addEventListener(ev,function(){clearTimeout(dotHold)})});
function loadCfg(){return fetch('/api/config',{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error('config');return r.json()}).then(function(j){cfg=Object.assign({},DEF,j||{});cfg.digits=Math.max(1,Math.min(2,parseInt(cfg.digits,10)||2));cfg.password_force=!!cfg.password_force;if(!Array.isArray(cfg.movies)||!cfg.movies.length)cfg.movies=DEF.movies;}).catch(function(){try{var old=JSON.parse(localStorage.getItem('moto_cfg')||'null');if(old)cfg=Object.assign({},DEF,old)}catch(e){cfg=DEF}})}
function openApp(id,el){
 if(!APPS[id])return;
 S.open=id;S.noteEditor=false;S.noteClosing=false;S.searchText='';
 $home.classList.add('hidden');$overlay.innerHTML='';$overlay.classList.add('show');
 $overlay.classList.toggle('notes-overlay-mode',id==='notes');
 if(id==='notes'){
  renderNotes();
  /* Reconsulta o Admin ao abrir Notas, para aplicar a opção salva mesmo
     quando o Admin foi alterado em outra aba sem recarregar esta página. */
  loadCfg().then(function(){if(S.open==='notes'&&!S.noteEditor)renderNotes()}).catch(function(){});
 }else if(id==='stopwatch')renderStopwatch();else if(id==='photos'){photosTab='photos';photosAlbumFilter=null;photosSearchMatches=null;renderPhotos();restorePhotos().then(function(){if(S.open==='photos')renderPhotos()});}else renderGeneric(id);
 showAppLaunch(id);
}
function showAppLaunch(id){
 /* Cada aplicativo mostra sua logo uma vez por sessão da página.
    O controle é independente por app e não fica gravado no localStorage. */
 var appId=String(id||'');
 if(!appId||appLaunchSeenMemory[appId])return;
 /* Marca em memória: ao reabrir este app na mesma sessão não repete o splash.
    Ao recarregar a página, a memória é reiniciada e cada app pode apresentar
    sua logo novamente na primeira abertura daquela nova sessão. */
 appLaunchSeenMemory[appId]=true;
 var root=$overlay.querySelector('.generic-app,.notes-app,.stopwatch-app,.photos-app');
 if(root)root.classList.add('app-launch-underlay');
 var splash=document.createElement('div');
 splash.className='app-launch-splash';
  splash.dataset.app=appId;
 splash.setAttribute('aria-hidden','true');
 splash.innerHTML=iconHTML(appId)+'<span class="app-launch-name">'+esc((APPS[appId]||[appId])[0])+'</span>';
 $overlay.appendChild(splash);
 requestAnimationFrame(function(){if(splash.isConnected)splash.classList.add('is-visible')});
 setTimeout(function(){
  if(S.open!==appId||!splash.isConnected)return;
  var currentRoot=$overlay.querySelector('.generic-app,.notes-app,.stopwatch-app,.photos-app');
  if(currentRoot)currentRoot.classList.add('app-launch-ready');
  splash.classList.add('is-leaving');
  setTimeout(function(){
   if(splash.isConnected)splash.remove();
   if(currentRoot&&currentRoot.isConnected)currentRoot.classList.remove('app-launch-underlay','app-launch-ready');
  },220);
 },360);
}
function closeApp(){if(!S.open)return;if(S.open==='photos')closePhotoViewer(false);if(stopwatch.clockInterval){clearInterval(stopwatch.clockInterval);stopwatch.clockInterval=null;}if(stopwatch.interval){clearInterval(stopwatch.interval);stopwatch.interval=null;}S.open=null;S.noteEditor=false;S.noteClosing=false;$overlay.classList.remove('show','notes-overlay-mode');$home.classList.remove('hidden');setTimeout(function(){if(!S.open)$overlay.innerHTML=''},230)}
function renderGeneric(id){var a=APPS[id];$overlay.innerHTML='<div class="generic-app"><div class="generic-toolbar"><button data-action="close" aria-label="Voltar"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button><span>'+esc(a[0])+'</span></div><div class="generic-center'+(id==='brave'?' generic-center--brave':'')+'">'+iconHTML(id)+'<strong>'+esc(a[0])+'</strong></div></div>'}
function photosSvg(name){
 var paths={share:'<path d="M12 16V4m-5 5 5-5 5 5M5 13v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>',cloud:'<path d="M7 18a4 4 0 1 1 .7-7.94A5.5 5.5 0 0 1 18.5 11a3.5 3.5 0 0 1-.5 7H7z"/><path d="M12 10v7m-3-3 3 3 3-3"/>',edit:'<path d="m4 16.5-.8 3.3 3.3-.8L19 6.5 16.5 4 4 16.5zM14.8 5.7l3.5 3.5"/>',add:'<path d="M12 5v14M5 12h14"/>',plus:'<path d="M12 5v14M5 12h14"/>',bell:'<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/>',star:'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/>',trash:'<path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3"/>',phone:'<rect x="6" y="2.5" width="12" height="19" rx="2"/><path d="M10 5h4M10 18h4"/>',image:'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',search:'<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/>',create:'<path d="m4 20 4.2-1 10.9-10.9a2.1 2.1 0 0 0-3-3L5.2 16zM14.8 6.2l3 3"/>',album:'<path d="M4 19V5m5 14V9m5 10V3m5 16v-7"/>',photo:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m5 17 5-5 3 3 2-2 4 4"/>'};
 return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(paths[name]||paths.image)+'</svg>';
}
function photoDateStamp(photo){
 var stamp=Number(photo&&(photo.lastModified||photo.addedAt)||0);
 return isFinite(stamp)&&stamp>0?stamp:0;
}
function sortPhotoIndices(indices){
 return indices.slice().sort(function(a,b){
  return photoDateStamp(photoLibrary[b])-photoDateStamp(photoLibrary[a]);
 });
}
function photoDayKey(photo){
 var d=new Date(photoDateStamp(photo));
 return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
}
function photoDateText(date,includeYear){
 /* Monta a data com algarismos ASCII e nomes de meses fixos.
    Não usa Intl/toLocaleDateString, que variam conforme o dispositivo. */
 var months=['janeiro','fevereiro','março','abril','maio','junho',
             'julho','agosto','setembro','outubro','novembro','dezembro'];
 var label=String(date.getDate())+' de '+months[date.getMonth()];
 if(includeYear)label+=' de '+String(date.getFullYear());
 return label;
}
function photoDayLabel(photo){
 var d=new Date(photoDateStamp(photo)),now=new Date();
 var today=new Date(now.getFullYear(),now.getMonth(),now.getDate()).getTime();
 var day=new Date(d.getFullYear(),d.getMonth(),d.getDate()).getTime();
 var weekdays=['Dom.','Seg.','Ter.','Qua.','Qui.','Sex.','Sáb.'];
 var months=['jan.','fev.','mar.','abr.','mai.','jun.','jul.','ago.','set.','out.','nov.','dez.'];
 if(day===today)return 'Hoje';
 var label=weekdays[d.getDay()]+', '+String(d.getDate())+' de '+months[d.getMonth()];
 if(d.getFullYear()!==now.getFullYear())label+=' de '+String(d.getFullYear());
 return label;
}
function photoAlbumGroups(){
 var groups={},order=[];
 photoLibrary.forEach(function(photo,index){
  if(photo.trashedAt)return;
  var n=(photo.name||'').toLowerCase(),key='Todas as fotos';
  if(/screenshot|screen.?shot|captura|print/.test(n))key='Screenshots';
  else if(/pin|wallpaper|fundo/.test(n))key='Pins';
  else if(/download|baixad/.test(n))key='Download';
  if(!groups[key]){groups[key]=[];order.push(key);}
  groups[key].push(index);
 });
 return order.map(function(name){
  return {name:name,indices:sortPhotoIndices(groups[name])};
 });
}
function renderPhotoGrid(indices,showNames){
 var grouped=[],byDay=Object.create(null),sorted=sortPhotoIndices(indices);
 sorted.forEach(function(index){
  var photo=photoLibrary[index];
  if(!photo||photo.trashedAt)return;
  var key=photoDayKey(photo);
  if(!byDay[key]){
   var section={key:key,label:photoDayLabel(photo),indices:[]};
   byDay[key]=section;grouped.push(section);
  }
  byDay[key].indices.push(index);
 });
 return grouped.map(function(section){
  var tiles=section.indices.map(function(index){
   var photo=photoLibrary[index],name=photo.name||'Imagem';
   var favorite=photo.favorite?'<span class="photo-favorite-mark" aria-label="Favorito">'+photosSvg('star')+'</span>':'';
   return '<button type="button" class="photos-album photo-tile" data-action="photo-view" data-photo-index="'+index+'" aria-label="Abrir foto: '+esc(name)+'">'+
    '<span class="photos-album-cover"><img src="'+photo.url+'" alt="" loading="lazy" decoding="async">'+favorite+'</span>'+
    (showNames?'<span class="photos-album-name">'+esc(name)+'</span>':'')+
    '</button>';
  }).join('');
  return '<section class="photos-day-section"><h2 class="photos-day-title">'+esc(section.label)+'</h2><div class="photos-albums photos-grid">'+tiles+'</div></section>';
 }).join('');
}
function renderPhotos(){
 var launchSplash=$('.app-launch-splash',$overlay);
 var groups=photoAlbumGroups(),content='',active=photosTab;
 if(active==='albums'){
  var cards=groups.map(function(group){var photo=photoLibrary[group.indices[0]],cover=photo?'<img src="'+photo.url+'" alt="">':'<div class="photos-album-placeholder">'+photosSvg('image')+'</div>';return '<button type="button" class="photos-album" data-action="photos-album" data-album="'+esc(group.name)+'"><span class="photos-album-cover">'+cover+'</span><span class="photos-album-name">'+esc(group.name)+'</span><span class="photos-album-count">'+group.indices.length+' '+(group.indices.length===1?'item':'itens')+'</span></button>'}).join('');
  content=cards||'<div class="photos-empty">'+photosSvg('image')+'<b>Nenhuma foto selecionada</b><span>Adicione fotos do dispositivo para montar seus álbuns. O acesso à galeria é autorizado pelo seletor do aparelho.</span></div>';
 }else if(active==='photos'){
  var indices=photosAlbumFilter==='Lixeira'?photoLibrary.map(function(photo,i){return photo.trashedAt?i:-1}).filter(function(i){return i>=0}):photosAlbumFilter==='Favoritos'?photoLibrary.map(function(photo,i){return photo.favorite&&!photo.trashedAt?i:-1}).filter(function(i){return i>=0}):photosAlbumFilter?((groups.filter(function(g){return g.name===photosAlbumFilter})[0]||{indices:[]}).indices):photoLibrary.map(function(photo,i){return !photo.trashedAt?i:-1}).filter(function(i){return i>=0});
  content=indices.length?renderPhotoGrid(indices,false):'<div class="photos-empty">'+photosSvg('image')+'<b>'+(photosAlbumFilter==='Lixeira'?'Lixeira vazia':photosAlbumFilter==='Favoritos'?'Nenhuma foto favorita':'Suas fotos aparecerão aqui')+'</b><span>'+(photosAlbumFilter==='Lixeira'?'As fotos removidas aparecerão aqui.':'Toque no botão + para escolher imagens da galeria do dispositivo.')+'</span></div>';
 }else if(active==='search'){
  content='<div class="photos-empty">'+photosSvg('search')+'<b>Pesquisar na sua galeria</b><span>As fotos selecionadas aparecerão aqui e poderão ser encontradas pelos nomes dos arquivos.</span><input class="photos-search-input" id="photosSearchInput" placeholder="Pesquisar fotos" style="margin-top:18px;width:100%;max-width:280px;padding:13px 16px;border-radius:24px;background:#292a2e;color:#eee;border:1px solid #45464a"></div>';
 }else{
  content='<div class="photos-empty">'+photosSvg('create')+'<b>Criar</b><span>Crie uma animação, colagem ou filme com as imagens selecionadas.</span><button type="button" class="photos-create-action" data-action="photos-pick">Escolher fotos</button></div>';
 }
 $overlay.innerHTML='<section class="photos-app" aria-label="Fotos"><header class="photos-toolbar"><button type="button" class="photos-back" data-action="close" aria-label="Voltar ao início"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button><button type="button" class="photos-toolbar-action" data-action="photos-pick" aria-label="Adicionar fotos">'+photosSvg('plus')+'</button><button type="button" class="photos-toolbar-action" data-action="photos-notifications" aria-label="Notificações">'+photosSvg('bell')+'</button><button type="button" class="photos-avatar" data-action="photos-profile" aria-label="Conta">M</button></header><div class="photos-shortcuts"><button type="button" class="photos-chip" data-action="photos-shortcut" data-shortcut="Favoritos">'+photosSvg('star')+'<span>Favoritos</span></button><button type="button" class="photos-chip" data-action="photos-shortcut" data-shortcut="Lixeira">'+photosSvg('trash')+'<span>Lixeira</span></button><button type="button" class="photos-chip" data-action="photos-shortcut" data-shortcut="Pins"><img class="photos-chip-thumb" src="'+(photoLibrary[0]?photoLibrary[0].url:'')+'" alt="" onerror="this.style.visibility=\'hidden\'"><span>Pins</span></button><button type="button" class="photos-chip" data-action="photos-shortcut" data-shortcut="Capturas de tela">'+photosSvg('phone')+'<span>Capturas de tela</span></button></div><div class="photos-content '+(active==='photos'?'photos-content--timeline':active==='albums'?'photos-content--albums':active==='search'?'photos-content--search':'photos-content--other')+'" id="photosContent">'+content+'</div><nav class="photos-nav" aria-label="Navegação Fotos"><button type="button" data-action="photos-tab" data-tab="photos" class="'+(active==='photos'?'active':'')+'"><span class="photos-nav-icon">'+photosSvg('photo')+'</span>Fotos</button><button type="button" data-action="photos-tab" data-tab="albums" class="'+(active==='albums'?'active':'')+'"><span class="photos-nav-icon">'+photosSvg('album')+'</span>Álbuns</button><button type="button" data-action="photos-tab" data-tab="create" class="'+(active==='create'?'active':'')+'"><span class="photos-nav-icon">'+photosSvg('create')+'</span>Criar</button><button type="button" data-action="photos-tab" data-tab="search" class="'+(active==='search'?'active':'')+'"><span class="photos-nav-icon">'+photosSvg('search')+'</span>Pesquisar</button></nav><div class="photos-viewer" id="photosViewer" hidden>'+
 '<div class="photos-viewer-bar">'+
 '<button type="button" class="photo-viewer-back" data-action="photo-close" aria-label="Voltar"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button>'+
 '<div class="photos-viewer-date-block"><strong id="photoViewerDate">16 de dezembro</strong><div class="photos-viewer-meta-line"><time id="photoViewerTime">19:37</time><span id="photoViewerCount">1 de 1 fotos</span></div></div>'+
 '<button type="button" class="photo-viewer-share" data-action="photo-share" aria-label="Compartilhar">'+photosSvg('share')+'<span>Compartilhar</span></button></div>'+
 '<div class="photos-viewer-stage" id="photosViewerStage"><img id="photosViewerImage" alt="Foto selecionada"><img id="photosViewerNextImage" alt="" aria-hidden="true"></div>'+
 '<div class="photos-viewer-actions">'+
 '<button type="button" data-action="photo-backup"><span class="photo-action-icon">'+photosSvg('cloud')+'</span><span>Fazer backup</span></button>'+
 '<button type="button" data-action="photo-edit"><span class="photo-action-icon">'+photosSvg('edit')+'</span><span>Editar</span></button>'+
 '<button type="button" data-action="photo-add"><span class="photo-action-icon">'+photosSvg('add')+'</span><span>Adicionar a</span></button>'+
 '<button type="button" data-action="photo-trash"><span class="photo-action-icon">'+photosSvg('trash')+'</span><span>Lixeira</span></button></div></div></section>';
 if(launchSplash){
  $overlay.appendChild(launchSplash);
  var photosRoot=$('.photos-app',$overlay);
  if(photosRoot){photosRoot.classList.add('app-launch-underlay');if(launchSplash.classList.contains('is-leaving'))photosRoot.classList.add('app-launch-ready');}
 }
}
function openPhotoAlbumFromCard(button){
 if(photosTransitioning||!button)return;
 var albumName=button.dataset.album;
 if(!albumName)return;
 photosTransitioning=true;
 var finished=false;
 function showAlbumPhotos(){
  if(finished)return;finished=true;
  photosAlbumFilter=albumName;photosTab='photos';photosSearchMatches=null;
  photosTransitioning=false;renderPhotos();
 }
 if(typeof button.animate==='function'){
  var motion=button.animate([
   {transform:'translate3d(0,0,0)',opacity:1},
   {transform:'translate3d(-46px,0,0)',opacity:0}
  ],{duration:190,easing:'cubic-bezier(.22,.72,.24,1)',fill:'forwards'});
  motion.onfinish=showAlbumPhotos;
  motion.oncancel=function(){if(!finished)showAlbumPhotos();};
 }else{
  button.classList.add('album-pull-aside');
  setTimeout(showAlbumPhotos,190);
 }
}
function photoIndicesForCurrentView(){
 var indices=[];
 if(photosTab==='search'&&photosSearchMatches){
  indices=photosSearchMatches.filter(function(i){return photoLibrary[i]&&!photoLibrary[i].trashedAt;});
 }else if(photosTab==='photos'&&photosAlbumFilter==='Lixeira'){
  indices=photoLibrary.map(function(photo,i){return photo.trashedAt?i:-1}).filter(function(i){return i>=0;});
 }else if(photosTab==='photos'&&photosAlbumFilter==='Favoritos'){
  indices=photoLibrary.map(function(photo,i){return photo.favorite&&!photo.trashedAt?i:-1}).filter(function(i){return i>=0;});
 }else if(photosTab==='photos'&&photosAlbumFilter){
  var groups=photoAlbumGroups(),group=groups.filter(function(g){return g.name===photosAlbumFilter})[0];
  indices=group?group.indices.slice():[];
 }else{
  indices=photoLibrary.map(function(photo,i){return !photo.trashedAt?i:-1}).filter(function(i){return i>=0;});
 }
 return sortPhotoIndices(indices);
}
function updatePhotoViewerMeta(index){
 var photo=photoLibrary[index];if(!photo)return;
 var stamp=Number(photo.lastModified||photo.addedAt||Date.now()),date=new Date(stamp);
 var dateEl=$('#photoViewerDate'),timeEl=$('#photoViewerTime'),countEl=$('#photoViewerCount');
 if(dateEl)dateEl.textContent=photoDayLabel(photo);
 var indices=photoIndicesForCurrentView(),position=indices.indexOf(index);
 var countText=String(position>=0?position+1:1)+' de '+String(indices.length)+' fotos';
 if(timeEl)timeEl.textContent=date.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
 if(countEl)countEl.textContent=countText;
}
function persistPhotoChanges(photo){
 if(!photo)return Promise.resolve(false);
 return openPhotosDb().then(function(db){return new Promise(function(resolve,reject){
  var tx=db.transaction('photos','readwrite'),store=tx.objectStore('photos'),req=store.get(photo.id);
  req.onsuccess=function(){var record=req.result;if(!record){resolve(false);return;}Object.assign(record,{favorite:!!photo.favorite,trashedAt:photo.trashedAt||0,backedUp:!!photo.backedUp});store.put(record);};
  tx.oncomplete=function(){resolve(true)};tx.onerror=function(){reject(tx.error||new Error('Falha ao atualizar foto'))};
 });}).catch(function(){return false});
}
function shareCurrentPhoto(){
 var photo=photoLibrary[photosViewerIndex];if(!photo)return;
 var blob=photo.blob;
 if(!blob){showToast('Não foi possível preparar esta imagem para compartilhar');return;}
 var file;
 try{file=new File([blob],photo.name||'imagem.jpg',{type:blob.type||'image/jpeg',lastModified:photo.lastModified||Date.now()});}catch(e){file=null;}
 if(file&&navigator.share&&(!navigator.canShare||navigator.canShare({files:[file]}))){
  navigator.share({files:[file],title:photo.name||'Imagem'}).catch(function(err){if(err&&err.name!=='AbortError')showToast('Não foi possível compartilhar a imagem');});
  return;
 }
 var link=document.createElement('a');link.href=photo.url;link.download=photo.name||'imagem.jpg';document.body.appendChild(link);link.click();link.remove();
 showToast('Compartilhamento direto indisponível; imagem salva para compartilhar');
}
function toggleCurrentPhotoFavorite(){
 var photo=photoLibrary[photosViewerIndex];if(!photo)return;
 photo.favorite=!photo.favorite;persistPhotoChanges(photo).then(function(ok){
  showToast(photo.favorite?'Adicionada aos favoritos':'Removida dos favoritos');
  var button=$('.photos-viewer-actions [data-action="photo-add"]');
  if(button){var label=button.querySelector('span:last-child');if(label)label.textContent=photo.favorite?'Favorito':'Adicionar a';}
  if(!ok)showToast('Alteração aplicada apenas nesta sessão');
 });
}
function moveCurrentPhotoToTrash(){
 var photo=photoLibrary[photosViewerIndex];if(!photo)return;
 if(photo.trashedAt){photo.trashedAt=0;persistPhotoChanges(photo).then(function(){closePhotoViewer();renderPhotos();showToast('Foto restaurada');});return;}
 photo.trashedAt=Date.now();persistPhotoChanges(photo).then(function(){closePhotoViewer();renderPhotos();showToast('Foto movida para a lixeira');});
}
function photoStageWidth(){
 var stage=$('#photosViewerStage');
 return stage?Math.max(1,stage.clientWidth||1):1;
}
function setPhotoOffset(img,x){
 /* As imagens ocupam a caixa inteira do palco; object-fit:contain mantém
    a fotografia centralizada. O transform altera somente o deslocamento X. */
 if(img)img.style.setProperty('transform','translate3d('+x+'px,0,0)','important');
}
function photoTransitionStyle(){
 /* Troca mais ágil, mantendo uma curva suave e sem corte brusco. */
 return 'transform 220ms cubic-bezier(.18,.72,.22,1), opacity 160ms ease-out';
}
function clearPhotoAnimationTimer(){
 if(photoAnimationTimer){clearTimeout(photoAnimationTimer);photoAnimationTimer=null;}
}
function waitForPhotoMotion(element,callback){
 clearPhotoAnimationTimer();
 var done=false;
 function finish(){
  if(done)return;done=true;
  if(element)element.removeEventListener('transitionend',onEnd);
  clearPhotoAnimationTimer();callback();
 }
 function onEnd(e){if(e.target===element&&e.propertyName==='transform')finish();}
 if(element)element.addEventListener('transitionend',onEnd);
 /* Fallback para navegadores que não disparam transitionend em imagens ocultas. */
 photoAnimationTimer=setTimeout(finish,320);
}
function resetPhotoMotion(){
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage'),viewer=$('#photosViewer');
 var width=photoStageWidth();
 clearPhotoAnimationTimer();
 if(!main||!next){photoAnimating=false;return;}
 main.style.transition='none';next.style.transition='none';
 setPhotoOffset(main,0);setPhotoOffset(next,width);
 main.style.opacity='1';next.style.opacity='0';
 next.removeAttribute('src');delete next.dataset.photoIndex;
 requestAnimationFrame(function(){
  main.style.transition='';next.style.transition='';photoAnimating=false;photoLastSwipeAt=Date.now();
 });
}
function finishPhotoTransition(targetIndex,direction,width,token){
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage'),viewer=$('#photosViewer');
 if(token!==undefined&&token!==photoMotionToken)return;
 if(!main||!next||!photoLibrary[targetIndex]){resetPhotoMotion();return;}
 clearPhotoAnimationTimer();
 photosViewerIndex=targetIndex;photoViewerRequest++;
 updatePhotoViewerMeta(targetIndex);
 var target=photoLibrary[targetIndex];
 /* A camada auxiliar já está centralizada e decodificada; a principal assume
    a mesma imagem antes de a camada auxiliar ser retirada. */
 main.onload=null;main.onerror=null;
 main.style.transition='none';next.style.transition='none';
 main.src=target.url;main.dataset.photoIndex=String(targetIndex);
 setPhotoOffset(main,0);main.style.opacity='1';
 setPhotoOffset(next,direction>0?width:-width);next.style.opacity='0';
 next.removeAttribute('src');delete next.dataset.photoIndex;
 requestAnimationFrame(function(){requestAnimationFrame(function(){
  if(token!==undefined&&token!==photoMotionToken)return;
  if(viewer&&!viewer.hidden){main.style.transition='';next.style.transition='';}
  photoAnimating=false;photoLastSwipeAt=Date.now();primePhotoNeighbors(targetIndex);
 });});
}
function completePhotoSlide(targetIndex,direction,width){
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage'),viewer=$('#photosViewer');
 if(!main||!next||!viewer||viewer.hidden||!photoLibrary[targetIndex]||photoAnimating)return;
 var token=++photoMotionToken;
 photoAnimating=true;
 prepareViewerNextPhoto(targetIndex).then(function(ok){
  if(token!==photoMotionToken)return;
  if(!ok||viewer.hidden){resetPhotoMotion();return;}
  main.style.transition='none';next.style.transition='none';
  setPhotoOffset(main,0);main.style.opacity='1';
  setPhotoOffset(next,direction>0?width:-width);next.style.opacity='1';
  void main.offsetWidth;
  main.style.transition=photoTransitionStyle();next.style.transition=photoTransitionStyle();
  setPhotoOffset(main,direction>0?-width:width);setPhotoOffset(next,0);
  waitForPhotoMotion(main,function(){if(token===photoMotionToken)finishPhotoTransition(targetIndex,direction,width,token);});
 }).catch(function(){if(token===photoMotionToken)resetPhotoMotion();});
}
function showPhoto(index,dir){
 var photo=photoLibrary[index],viewer=$('#photosViewer'),img=$('#photosViewerImage'),next=$('#photosViewerNextImage'),name=$('#photosViewerName');
 if(!photo||!viewer||!img||!next||photoAnimating)return;
 if(typeof dir==='number'&&!viewer.hidden){completePhotoSlide(index,dir,photoStageWidth());return;}
 viewer.classList.remove('controls-hidden');
 clearPhotoAnimationTimer();
 photoMotionToken++;photoViewerRequest++;
 var requestId=photoViewerRequest;
 photosViewerIndex=index;if(name)name.textContent='';viewer.hidden=false;
 updatePhotoViewerMeta(index);
 var addButton=$('.photos-viewer-actions [data-action="photo-add"]'),addLabel=addButton&&addButton.querySelector('span:last-child');
 if(addLabel)addLabel.textContent=photo.favorite?'Remover dos favoritos':'Adicionar a';
 var trashButton=$('.photos-viewer-actions [data-action="photo-trash"]'),trashLabel=trashButton&&trashButton.querySelector('span:last-child');
 if(trashLabel)trashLabel.textContent=photo.trashedAt?'Restaurar':'Lixeira';
 img.onload=null;img.onerror=null;
 img.style.transition='none';next.style.transition='none';
 img.style.opacity='0';img.src=photo.url;img.dataset.photoIndex=String(index);
 setPhotoOffset(img,0);setPhotoOffset(next,photoStageWidth());next.style.opacity='0';
 next.removeAttribute('src');delete next.dataset.photoIndex;
 function revealPhoto(){
  if(requestId!==photoViewerRequest||viewer.hidden||photosViewerIndex!==index)return;
  decodePhotoElement(img).then(function(ok){
   if(requestId!==photoViewerRequest||viewer.hidden||photosViewerIndex!==index)return;
   if(ok){img.style.opacity='1';primePhotoNeighbors(index);}
   else showToast('Não foi possível abrir esta foto');
  });
 }
 img.onload=revealPhoto;
 img.onerror=function(){if(requestId===photoViewerRequest&&photosViewerIndex===index)showToast('Não foi possível carregar esta foto');};
 if(img.complete&&img.naturalWidth>0)revealPhoto();
 requestAnimationFrame(function(){if(requestId===photoViewerRequest&&!viewer.hidden){img.style.transition='';next.style.transition='';}});
}
function movePhoto(dir){
 if(photosViewerIndex<0||!photoLibrary.length||photoAnimating)return;
 var indices=photoIndicesForCurrentView(),pos=indices.indexOf(photosViewerIndex),nextPos=pos+dir;
 if(pos<0||nextPos<0||nextPos>=indices.length)return;
 showPhoto(indices[nextPos],dir);
}
/* Biblioteca Fotos persistente em IndexedDB: guarda os arquivos escolhidos no aparelho,
   não apenas URLs temporárias, para que continuem lá depois de sair ou reabrir o PWA. */
var photosDbPromise=null,photosLoaded=false,photosLoading=false;
function openPhotosDb(){
 if(!window.indexedDB)return Promise.reject(new Error('IndexedDB indisponível'));
 if(!photosDbPromise)photosDbPromise=new Promise(function(resolve,reject){
  var req=indexedDB.open('motorola-force-photo-library',1);
  req.onupgradeneeded=function(){var db=req.result;if(!db.objectStoreNames.contains('photos'))db.createObjectStore('photos',{keyPath:'id'});};
  req.onsuccess=function(){
   var db=req.result;
   try{if(navigator.storage&&navigator.storage.persist)navigator.storage.persist().catch(function(){});}catch(e){}
   resolve(db);
  };
  req.onerror=function(){reject(req.error||new Error('Falha ao abrir biblioteca'))};
 });
 return photosDbPromise;
}
function photoId(){return 'p'+Date.now().toString(36)+Math.random().toString(36).slice(2,9)}
function persistPhoto(file){
 var id=photoId(),name=file.name||'Imagem';
 return openPhotosDb().then(function(db){return new Promise(function(resolve,reject){
  var addedAt=Date.now(),lastModified=Number(file.lastModified)||addedAt;
  var tx=db.transaction('photos','readwrite');
  tx.objectStore('photos').put({id:id,name:name,blob:file,addedAt:addedAt,lastModified:lastModified,favorite:false,trashedAt:0,backedUp:false});
  tx.oncomplete=function(){resolve({id:id,name:name,blob:file,addedAt:addedAt,lastModified:lastModified,favorite:false,trashedAt:0,backedUp:false,url:URL.createObjectURL(file)})};
  tx.onerror=function(){reject(tx.error||new Error('Falha ao salvar foto'))};
  tx.onabort=function(){reject(tx.error||new Error('Salvamento cancelado'))};
 })});
}
function restorePhotos(){
 if(photosLoaded)return Promise.resolve(photoLibrary);
 if(photosLoading)return new Promise(function(resolve){var wait=setInterval(function(){if(!photosLoading){clearInterval(wait);resolve(photoLibrary)}},50)});
 photosLoading=true;
 return openPhotosDb().then(function(db){return new Promise(function(resolve,reject){
  var tx=db.transaction('photos','readonly'),req=tx.objectStore('photos').getAll();
  req.onsuccess=function(){resolve(req.result||[])};
  req.onerror=function(){reject(req.error||new Error('Falha ao ler fotos'))};
 })}).then(function(records){
  records.sort(function(a,b){return (a.addedAt||0)-(b.addedAt||0)});
  records.forEach(function(item){if(item&&item.blob&&item.id&&!photoLibrary.some(function(p){return p.id===item.id}))photoLibrary.push({id:item.id,name:item.name||'Imagem',blob:item.blob,addedAt:item.addedAt||Date.now(),lastModified:item.lastModified||item.addedAt||Date.now(),favorite:!!item.favorite,trashedAt:item.trashedAt||0,backedUp:!!item.backedUp,url:URL.createObjectURL(item.blob)});});
  photosLoaded=true;photosLoading=false;return photoLibrary;
 }).catch(function(){photosLoading=false;photosLoaded=true;return photoLibrary});
}
photosPicker.addEventListener('change',function(){
 var files=Array.prototype.slice.call(photosPicker.files||[]);photosPicker.value='';
 var valid=files.filter(function(file){return file&&file.type&&file.type.indexOf('image/')===0});
 if(!valid.length)return;
 Promise.all(valid.map(function(file){return persistPhoto(file).catch(function(){return {id:photoId(),name:file.name||'Imagem',url:URL.createObjectURL(file),volatile:true}})})).then(function(items){
  items.forEach(function(item){if(!photoLibrary.some(function(p){return p.id===item.id}))photoLibrary.push(item)});
  if(items.some(function(item){return item.volatile}))showToast('Algumas fotos só puderam ficar nesta sessão');
  if(S.open==='photos')renderPhotos();
 });
});

/* Navegação por gesto no Fotos: a camada recebida acompanha o dedo sem transições
   durante o arrasto; ao soltar, anima apenas o trecho restante do movimento. */
var photoAnimating=false,photoMotionToken=0,photoViewerRequest=0;
/* Pequena proteção contra toques duplicados; a animação ativa já bloqueia gestos sobrepostos. */
var PHOTO_SWIPE_COOLDOWN_MS=80,photoLastSwipeAt=0;
var photoPreloadCache=Object.create(null);
function preloadPhoto(index){
 var photo=photoLibrary[index];
 if(!photo)return Promise.resolve(false);
 var cached=photoPreloadCache[index];
 if(cached&&cached.url===photo.url)return cached.promise;
 var image=new Image(),settled=false;
 var promise=new Promise(function(resolve){
  function done(ok){if(settled)return;settled=true;resolve(!!ok);}
  image.onload=function(){
   if(typeof image.decode==='function')image.decode().then(function(){done(true);}).catch(function(){done(image.naturalWidth>0);});
   else done(image.naturalWidth>0);
  };
  image.onerror=function(){done(false);};
  image.src=photo.url;
  if(image.complete&&image.naturalWidth>0){
   if(typeof image.decode==='function')image.decode().then(function(){done(true);}).catch(function(){done(image.naturalWidth>0);});
   else done(true);
  }
 });
 photoPreloadCache[index]={url:photo.url,image:image,promise:promise};
 return promise;
}
function primePhotoNeighbors(index){
 var indices=photoIndicesForCurrentView(),pos=indices.indexOf(index);
 if(pos<0)return;
 if(pos>0)preloadPhoto(indices[pos-1]);
 if(pos<indices.length-1)preloadPhoto(indices[pos+1]);
}
function decodePhotoElement(image){
 if(!image||!image.complete||!image.naturalWidth)return Promise.resolve(false);
 if(typeof image.decode!=='function')return Promise.resolve(true);
 try{return image.decode().then(function(){return image.naturalWidth>0;}).catch(function(){return image.naturalWidth>0;});}
 catch(e){return Promise.resolve(image.naturalWidth>0);}
}
function prepareViewerNextPhoto(index){
 var next=$('#photosViewerNextImage'),photo=photoLibrary[index],expected=String(index);
 if(!next||!photo||!photo.url)return Promise.resolve(false);
 return preloadPhoto(index).then(function(preloaded){
  if(!preloaded)return false;
  return new Promise(function(resolve){
   var settled=false;
   function done(valid){
    if(settled)return;settled=true;
    next.removeEventListener('load',onLoad);next.removeEventListener('error',onError);
    resolve(!!valid&&next.dataset.photoIndex===expected&&next.naturalWidth>0);
   }
   function onLoad(){
    if(next.dataset.photoIndex!==expected){done(false);return;}
    decodePhotoElement(next).then(function(ok){done(ok);});
   }
   function onError(){done(false);}
   if(next.dataset.photoIndex===expected&&next.complete&&next.naturalWidth>0){onLoad();return;}
   next.addEventListener('load',onLoad);next.addEventListener('error',onError);
   next.dataset.photoIndex=expected;
   if(next.src!==photo.url)next.src=photo.url;
   if(next.complete){if(next.naturalWidth>0)onLoad();else done(false);}
  });
 });
}
function renderPhotoDrag(g){
 if(!g||!photoSwipe||photoSwipe!==g)return;
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage');
 if(!main||!next)return;
 var direction=g.dx<0?1:-1,targetPos=g.pos+direction;
 g.direction=direction;
 g.target=targetPos>=0&&targetPos<g.indices.length?g.indices[targetPos]:-1;
 var width=Math.max(1,g.width),travel=Math.max(-width,Math.min(width,g.dx));
 if(g.target<0){
  setPhotoOffset(main,g.dx*.20);next.style.opacity='0';
  next.removeAttribute('src');delete next.dataset.photoIndex;
  g.loadingTarget=-1;g.readyTarget=-1;return;
 }
 var target=g.target;
 if(g.loadingTarget!==target&&g.readyTarget!==target){
  g.loadingTarget=target;
  prepareViewerNextPhoto(target).then(function(ok){
   if(photoSwipe!==g||g.target!==target)return;
   g.loadingTarget=-1;
   if(ok){g.readyTarget=target;renderPhotoDrag(g);}
   else{setPhotoOffset(main,0);next.style.opacity='0';}
  });
 }
 if(g.readyTarget!==target){
  /* Aguarda o decode, sem deslocar a foto atual para uma área vazia. */
  setPhotoOffset(main,0);setPhotoOffset(next,direction>0?width:-width);next.style.opacity='0';
  return;
 }
 setPhotoOffset(main,travel);
 setPhotoOffset(next,travel+(direction>0?width:-width));
 next.style.opacity=String(Math.min(1,.45+Math.abs(g.dx)/90));
}
$overlay.addEventListener('pointerdown',function(e){
 var viewer=e.target.closest('#photosViewer');
 if(!viewer||viewer.hidden||photoAnimating||e.target.closest('.photos-viewer-bar,.photos-viewer-actions'))return;
 /* Evita somente gestos duplicados; não adiciona uma pausa perceptível após a troca. */
 if(Date.now()-photoLastSwipeAt<PHOTO_SWIPE_COOLDOWN_MS)return;
 if(e.pointerType==='mouse'&&e.button!==0)return;
 var indices=photoIndicesForCurrentView(),pos=indices.indexOf(photosViewerIndex);
 if(pos<0)return;
 var width=photoStageWidth();
 photoSwipe={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,dy:0,startedAt:Date.now(),horizontal:false,cancelled:false,indices:indices,pos:pos,target:-1,readyTarget:-1,loadingTarget:-1,width:width,viewer:viewer};
 if(pos>0)preloadPhoto(indices[pos-1]);
 if(pos<indices.length-1)preloadPhoto(indices[pos+1]);
 try{viewer.setPointerCapture(e.pointerId);}catch(_){ }
});
$overlay.addEventListener('pointermove',function(e){
 if(!photoSwipe||e.pointerId!==photoSwipe.id)return;
 var g=photoSwipe;g.dx=e.clientX-g.x;g.dy=e.clientY-g.y;
 if(!g.horizontal){
  if(Math.abs(g.dy)>12&&Math.abs(g.dy)>Math.abs(g.dx)*1.12){g.cancelled=true;return;}
  if(Math.abs(g.dx)<6||Math.abs(g.dx)<Math.abs(g.dy)*1.08)return;
  g.horizontal=true;
 }
 if(g.cancelled)return;
 e.preventDefault();
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage');
 if(main)main.style.transition='none';
 if(next)next.style.transition='none';
 renderPhotoDrag(g);
});
function finishPhotoPointer(e,cancelled){
 if(!photoSwipe||e.pointerId!==photoSwipe.id)return;
 var g=photoSwipe;photoSwipe=null;
 var viewer=$('#photosViewer');
 if(!g.horizontal){
  if(!cancelled&&!g.cancelled&&Math.abs(g.dx)<10&&Math.abs(g.dy)<10&&
     viewer&&!viewer.hidden&&Date.now()-photoLastSwipeAt>PHOTO_SWIPE_COOLDOWN_MS){
   viewer.classList.toggle('controls-hidden');
  }
  return;
 }
 var main=$('#photosViewerImage'),next=$('#photosViewerNextImage');
 if(!main||!next||!viewer||viewer.hidden)return;
 var direction=g.dx<0?1:-1,threshold=Math.max(68,g.width*.20);
 /* Exige um arrasto intencional; velocidade alta sozinha não troca a imagem. */
 var commit=!cancelled&&!g.cancelled&&g.target>=0&&Math.abs(g.dx)>=threshold;
 var token=++photoMotionToken;
 photoAnimating=true;
 main.style.transition='none';next.style.transition='none';
 if(commit){
  photoLastSwipeAt=Date.now();
  prepareViewerNextPhoto(g.target).then(function(ok){
   if(token!==photoMotionToken)return;
   if(!ok||viewer.hidden){resetPhotoMotion();return;}
   main.style.transition=photoTransitionStyle();next.style.transition=photoTransitionStyle();
   void main.offsetWidth;
   setPhotoOffset(main,direction>0?-g.width:g.width);
   setPhotoOffset(next,0);next.style.opacity='1';
   waitForPhotoMotion(main,function(){if(token===photoMotionToken)finishPhotoTransition(g.target,direction,g.width,token);});
  }).catch(function(){if(token===photoMotionToken)resetPhotoMotion();});
 }else{
  main.style.transition=photoTransitionStyle();next.style.transition=photoTransitionStyle();
  void main.offsetWidth;
  setPhotoOffset(main,0);
  setPhotoOffset(next,direction>0?g.width:-g.width);next.style.opacity='0';
  waitForPhotoMotion(main,function(){if(token===photoMotionToken)resetPhotoMotion();});
 }
}
$overlay.addEventListener('pointerup',function(e){finishPhotoPointer(e,false);});
$overlay.addEventListener('pointercancel',function(e){finishPhotoPointer(e,true);});
$overlay.addEventListener('input',function(e){
 if(!e.target||e.target.id!=='photosSearchInput')return;
 var q=String(e.target.value||'').trim().toLowerCase(),box=$('#photosContent');
 if(!box)return;
 var found=photoLibrary.map(function(p,i){return {p:p,i:i};}).filter(function(x){
  return !x.p.trashedAt&&String(x.p.name||'').toLowerCase().indexOf(q)>=0;
 });
 photosSearchMatches=found.map(function(x){return x.i;});
 box.innerHTML=found.length?renderPhotoGrid(photosSearchMatches,true):'<div class="photos-empty"><b>Nenhum resultado</b><span>Tente outro nome de arquivo.</span></div>';
});


function noteTime(seed){
 var key=String(seed||'default'),hash=2166136261;
 for(var i=0;i<key.length;i++){hash^=key.charCodeAt(i);hash=Math.imul(hash,16777619);}
 hash=hash>>>0;
 var daysAgo=2+(hash%4),d=new Date();d.setDate(d.getDate()-daysAgo);
 var hour=9+(Math.floor(hash/7)%9),minute=(Math.floor(hash/97)%60);
 return d.toLocaleDateString('pt-BR',{day:'numeric',month:'short'})+' · '+String(hour).padStart(2,'0')+':'+String(minute).padStart(2,'0');
}
function buildList(n){
 // A nota Filmes sempre possui 100 posições, independentemente da quantidade de dígitos do Force.
 var forced=String(cfg.forced_movie||'Shrek'),max=100;
 var base=(cfg.movies||[]).filter(function(m){return String(m).toLowerCase()!==forced.toLowerCase()});
 if(!base.length)base=['Titanic','Avatar','Matrix','O Rei Leão'];
 var out=[],b=0,pos=n;
 if(!pos)pos=1+Math.floor(Math.random()*max);
 else pos=1+((Math.abs(Math.trunc(pos))-1)%max);
 for(var p=1;p<=max;p++)out.push(p===pos?forced:base[(b++)%base.length]);
 return {items:out,position:pos};
}
var noteData=null, noteDataKey=null, cardData=null, cardDataKey=null;
var forceData=null, forceDataKey=null;
var forcedNoteState={id:'force',title:'Filmes',bodyText:null,pinned:false,updatedAt:''};
var forcedCardState={id:'force-cards',title:'Baralho',bodyText:null,pinned:false,updatedAt:''};
var forcedNumberState={id:'force-numbers',title:'Numeros',bodyText:null,pinned:false,updatedAt:''};
var customNotes=[];
var activeNote=null,noteSavedRange=null;
function saveNotesState(){try{localStorage.setItem('moto_notes_state',JSON.stringify({forced:forcedNoteState,cards:forcedCardState,numbers:forcedNumberState,custom:customNotes}));}catch(e){}}
function loadNotesState(){
 try{
  var v=JSON.parse(localStorage.getItem('moto_notes_state')||'null');
  if(v&&v.forced)forcedNoteState=Object.assign(forcedNoteState,v.forced);
  if(v&&v.cards)forcedCardState=Object.assign(forcedCardState,v.cards);
  if(v&&v.numbers)forcedNumberState=Object.assign(forcedNumberState,v.numbers);
 forcedNumberState.title='Numeros';
  if(v&&Array.isArray(v.custom))customNotes=v.custom.filter(function(n){if(!n)return false;var title=String(n.title||'').trim();var body=String(n.bodyText||'').replace(/\s/g,'');return !!body||(!!title&&title!=='Nova nota'&&title!=='Sem título');});
 }catch(e){customNotes=[];}
 /* Datas de edição simuladas: entre 2 e 5 dias antes da data local atual. */
 forcedNoteState.updatedAt=noteTime(forcedNoteState.id);
 forcedCardState.updatedAt=noteTime(forcedCardState.id);
 forcedNumberState.updatedAt=noteTime(forcedNumberState.id);
 customNotes.forEach(function(n){n.updatedAt=noteTime(n.id||n.title);});
 saveNotesState();
}
function getNoteData(){var n=getNumber(),key=String(n===null||n===undefined?'random':n)+'|'+String(cfg.forced_movie||'Shrek')+'|'+String(cfg.digits||2)+'|filmes-100-v1';if(!noteData||noteDataKey!==key){noteData=buildList(n);noteDataKey=key;if(forcedNoteState.forceKey!==key){forcedNoteState.bodyText=null;forcedNoteState.bodyHtml=null;forcedNoteState.title='Filmes';forcedNoteState.forceKey=key;}}return noteData;}
function buildCardsList(n){
 var suits=[['Espadas','♠'],['Copas','♥'],['Ouros','♦'],['Paus','♣']];
 var ranks=['Ás','2','3','4','5','6','7','8','9','10','Valete','Dama','Rei'];
 var forced='Dama de Ouros ♦',base=[];
 suits.forEach(function(s){ranks.forEach(function(r){var item=r+' de '+s[0]+' '+s[1];if(item!==forced)base.push(item);});});
 var seed=String(n||'random-card-deck'),h=2166136261;
 for(var i=0;i<seed.length;i++){h^=seed.charCodeAt(i);h=Math.imul(h,16777619);}
 function rand(){h=(Math.imul(h,1664525)+1013904223)>>>0;return h/4294967296;}
 for(var j=base.length-1;j>0;j--){var k=Math.floor(rand()*(j+1)),tmp=base[j];base[j]=base[k];base[k]=tmp;}
 var pos=n?(((n-1)%52)+1):(1+Math.floor(rand()*52));
 base.splice(pos-1,0,forced);
 return {items:base,position:pos};
}
function getCardData(){var key=String(getNumber()||'random')+'|52|Dama de Ouros';if(!cardData||cardDataKey!==key){cardData=buildCardsList(getNumber());cardDataKey=key;if(forcedCardState.forceKey!==key){forcedCardState.bodyText=null;forcedCardState.bodyHtml=null;forcedCardState.title='Baralho';forcedCardState.forceKey=key;}}return cardData;}
function buildForceList(n){
 // A nota Numeros mostra os dígitos de 0 a 9 e também o número 10.
 // Quando nenhum dígito foi selecionado, o Force fica em 0.
 // Para um Force de dois dígitos, considera-se o último dígito.
 var hasForce=n!==null&&n!==undefined&&String(n).trim()!=='';
 var chosen=hasForce?(Math.abs(parseInt(n,10)||0)%10):0;
 var items=[];
 for(var digit=0;digit<=10;digit++){
  items.push(digit===chosen?String(digit)+' - você escolheu esse número 🧐':String(digit));
 }
 return {items:items,position:chosen+1,chosen:chosen};
}
function getForceData(){
 var n=getNumber(),key=String(n===null||n===undefined?'none':n)+'|11|force-note-digits-v4';
 if(!forceData||forceDataKey!==key){
  forceData=buildForceList(n);forceDataKey=key;
  if(forcedNumberState.forceKey!==key){
   forcedNumberState.bodyText=null;forcedNumberState.bodyHtml=null;
   forcedNumberState.title='Numeros';forcedNumberState.forceKey=key;
  }
 }
 if(forcedNumberState.bodyText===null||!String(forcedNumberState.bodyText).trim()){
  forcedNumberState.bodyText=forceData.items.join('\n');
  forcedNumberState.title='Numeros';
  saveNotesState();
 }
 return forceData;
}
function defaultForcedText(){return getNoteData().items.map(function(t,i){return (i+1)+'. '+t}).join('\n');}
function defaultCardsText(){return getCardData().items.map(function(t,i){return (i+1)+'. '+t}).join('\n');}
function defaultNumbersText(){return getForceData().items.join('\n');}
function defaultTextForNote(note){
 if(note&&note.id==='force-cards')return defaultCardsText();
 if(note&&note.id==='force-numbers')return defaultNumbersText();
 return defaultForcedText();
}
function getSelectedNote(){
 var type=cfg&&cfg.note_type?cfg.note_type:'movies';
 if(type==='cards'){getCardData();return forcedCardState;}
 if(type==='force'){getForceData();return forcedNumberState;}
 getNoteData();return forcedNoteState;
}
function notePreviewText(note){
 var text=String(note.bodyText==null?defaultTextForNote(note):note.bodyText).replace(/\r/g,'').trim();
 if(!text&&note.bodyHtml&&/<img\b/i.test(note.bodyHtml))return 'Imagem anexada';
 if(!text)return 'Sem conteúdo';
 var lines=text.split('\n').map(function(line){return line.trim();}).filter(Boolean);
 var preview=lines.slice(0,2).join('   ·   ');
 return preview.length>116?preview.slice(0,113)+'…':preview;
}
function styledNoteText(text){return esc(text).replace(/[♠♥♦♣]/g,function(suit){var red=(suit==='♥'||suit==='♦');return '<span class="playing-suit '+(red?'red':'black')+'">'+suit+'</span>';});}
function renderNoteCard(note,now){
 var preview=notePreviewText(note);
 return '<article class="note-card" data-action="open-note" data-note-id="'+esc(note.id)+'">'+
  '<div class="note-card-main"><div class="note-card-title">'+esc(note.title||'Sem título')+'</div>'+
  '<div class="note-card-preview">'+styledNoteText(preview)+'</div>'+
  '<div class="note-card-meta"><time class="note-card-date">'+esc(note.updatedAt||now)+'</time>'+
  (note.pinned?'<span class="note-card-pin">Fixada</span>':'')+'</div></div></article>';
}
function renderNotes(target){
 var root=target||$overlay;
 S.noteEditing=false;
 /* O Admin escolhe a única nota permitida nesta tela. Nunca concatena
    Filmes, Baralho e Force: apenas uma delas entra no array renderizado. */
 var selectedNote=getSelectedNote();
 var now=noteTime();
 var all=(selectedNote?[selectedNote]:[]).concat(customNotes);
 var cards=all.length?all.map(function(note){return renderNoteCard(note,now)}).join(''):'<div class="notes-empty">Nenhuma nota ainda. Toque no + para criar uma.</div>';
 root.innerHTML='<section class="notes-app dfb-real-notes" aria-label="Bloco de Notas">'+
  '<header class="notes-toolbar"><div class="notes-actions"><button type="button" class="notes-icon-btn" data-action="notes-back" aria-label="Voltar"><svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6M9 12h11"/></svg></button></div><div class="notes-toolbar-title">Notas</div><div class="notes-actions"><button type="button" class="notes-icon-btn" data-action="note-menu" aria-label="Mais opções"><svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg></button></div></header>'+
  '<div class="notes-scroll" id="notesListScroll"><label class="notes-search"><svg viewBox="0 0 24 24"><circle cx="10.8" cy="10.8" r="6.8"/><path d="M16 16l4 4"/></svg><input id="noteSearch" type="search" placeholder="Pesquisar notas" autocomplete="off" aria-label="Pesquisar notas"></label><div class="notes-section-label">Notas</div><div id="noteCards">'+cards+'</div></div>'+
  '<button type="button" class="notes-fab" data-action="new-note" aria-label="Criar nova nota" title="Nova nota"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button>'+
  '</section>';
 var search=$('#noteSearch',root);
 search.addEventListener('input',function(){
  var q=search.value.trim().toLowerCase();
  var filtered=all.filter(function(n){return ((n.title||'')+' '+notePreviewText(n)).toLowerCase().indexOf(q)>=0;});
  $('#noteCards',root).innerHTML=filtered.length?filtered.map(function(n){return renderNoteCard(n,now)}).join(''):'<div class="notes-empty">Nenhuma nota encontrada</div>';
 });
}
function escapeEditorLines(text){return String(text||'').split('\n').map(function(line){return '<div>'+styledNoteText(line||'')+'</div>'}).join('')||'<div><br></div>';}
function sanitizeNoteHtml(html){
 var box=document.createElement('div');box.innerHTML=String(html||'');
 var allowed={DIV:1,P:1,BR:1,B:1,STRONG:1,I:1,EM:1,U:1,S:1,UL:1,OL:1,LI:1,BLOCKQUOTE:1,IMG:1};
 function clean(parent){
  Array.prototype.slice.call(parent.children).forEach(function(el){
   var tag=el.tagName;
   if(tag==='SCRIPT'||tag==='STYLE'||tag==='IFRAME'||tag==='OBJECT'||tag==='SVG'){el.remove();return;}
   clean(el);
   if(!allowed[tag]){var frag=document.createDocumentFragment();while(el.firstChild)frag.appendChild(el.firstChild);el.parentNode.replaceChild(frag,el);return;}
   var src=tag==='IMG'?el.getAttribute('src'):null,alt=tag==='IMG'?(el.getAttribute('alt')||'Imagem anexada'):'';
   Array.prototype.slice.call(el.attributes).forEach(function(attr){el.removeAttribute(attr.name)});
   if(tag==='IMG'){
    if(!src||!/^data:image\/(png|jpeg|jpg|gif|webp);base64,/i.test(src)){el.remove();return;}
    el.setAttribute('src',src);el.setAttribute('alt',alt);
   }
  });
 }
 clean(box);return box.innerHTML;
}
function noteHtmlForEditor(note){
 if(note&&note.bodyHtml)return sanitizeNoteHtml(note.bodyHtml)||escapeEditorLines(note.bodyText||'');
 return escapeEditorLines(note&&note.bodyText!=null?note.bodyText:'');
}
function noteInsertHtml(html){
 var body=$('#editorBody');if(!body||!S.noteEditing)return;
 body.focus();
 var selection=window.getSelection();
 if(noteSavedRange&&body.contains(noteSavedRange.commonAncestorContainer)){
  selection.removeAllRanges();selection.addRange(noteSavedRange);noteSavedRange=null;
 }
 if(selection&&selection.rangeCount&&body.contains(selection.anchorNode)){
  var range=selection.getRangeAt(0);range.deleteContents();
  var holder=document.createElement('div');holder.innerHTML=html;
  var fragment=document.createDocumentFragment(),node,last;
  while((node=holder.firstChild)){last=node;fragment.appendChild(node);}
  if(last){range.insertNode(fragment);range.setStartAfter(last);range.collapse(true);selection.removeAllRanges();selection.addRange(range);}
 }else{
  body.insertAdjacentHTML('beforeend',html);
 }
 saveActiveNote();
}
function applyNoteCommand(command){
 var body=$('#editorBody');if(!body||!S.noteEditing)return;
 body.focus();
 var selection=window.getSelection();
 if(noteSavedRange&&body.contains(noteSavedRange.commonAncestorContainer)){
  selection.removeAllRanges();selection.addRange(noteSavedRange);noteSavedRange=null;
 }
 try{document.execCommand(command,false,null);}catch(e){}
 saveActiveNote();
}
function saveActiveNote(){
 if(!activeNote||!S.noteEditing)return;
 var title=$('#editorTitle'),body=$('#editorBody');
 var titleText=title?(title.innerText||'').trim():String(activeNote.title||'').trim();
 var bodyText=body?(body.innerText||''):String(activeNote.bodyText||'');
 var bodyHtml=body?sanitizeNoteHtml(body.innerHTML):String(activeNote.bodyHtml||'');
 if(activeNote._new){
  if(!titleText||titleText==='Nova nota')titleText='';
  if(!titleText&&!bodyText.trim())return;
  delete activeNote._new;
  customNotes=customNotes.filter(function(n){return n.id!==activeNote.id;});
  customNotes.unshift(activeNote);
 }
 activeNote.title=titleText||'Sem título';
 activeNote.bodyText=bodyText;
 activeNote.bodyHtml=bodyHtml;
 activeNote.updatedAt=noteTime(activeNote.id);
 saveNotesState();
 var info=$('#editorInfo');if(info)info.textContent='Salvo';
}
function renderEditor(newNote,noteId){
 if(newNote){activeNote={id:'note-'+Date.now(),title:'Nova nota',bodyText:'',bodyHtml:'',pinned:false,updatedAt:'',_new:true};activeNote.updatedAt=noteTime(activeNote.id);}
 else{activeNote=noteId==='force'?forcedNoteState:(noteId==='force-cards'?forcedCardState:(noteId==='force-numbers'?forcedNumberState:(noteId?customNotes.filter(function(n){return n.id===noteId})[0]:getSelectedNote())))||getSelectedNote();}
 if(activeNote===forcedNoteState&&activeNote.bodyText===null)activeNote.bodyText=defaultForcedText();
 if(activeNote===forcedCardState&&activeNote.bodyText===null)activeNote.bodyText=defaultCardsText();
 if(activeNote===forcedNumberState&&(activeNote.bodyText===null||!String(activeNote.bodyText).trim()))activeNote.bodyText=defaultNumbersText();
 S.noteEditor=true;
 // O texto usa edição nativa do navegador; os controles aparecem quando o campo recebe foco.
 // Uma nota nova já abre pronta para receber texto.
 S.noteEditing=!!newNote;
 noteSavedRange=null;
 var title=activeNote.title||'Sem título',lines=noteHtmlForEditor(activeNote);
 var editable='true';
 $overlay.innerHTML='<section class="note-editor dfb-real-notes-editor" aria-label="Bloco de Notas">'+
  '<header class="editor-toolbar"><div class="left"><button type="button" class="notes-icon-btn" data-action="back-notes" aria-label="Voltar às notas"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button></div><div class="right"><button type="button" class="notes-icon-btn editor-header-action" data-action="pin-note" aria-label="Fixar nota"><svg viewBox="0 0 24 24"><path d="M8 4h8l-1 6 3 3v2H6v-2l3-3zM12 15v6"/></svg></button><button type="button" class="notes-icon-btn editor-header-action" data-action="share" aria-label="Copiar nota"><svg viewBox="0 0 24 24"><path d="M12 15V3m-4 4 4-4 4 4M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg></button><button type="button" class="editor-save" data-action="save-note"'+(S.noteEditing?'':' hidden')+'>Concluído</button></div></header>'+
  '<div class="editor-content" id="editorContent"><div class="editor-title" id="editorTitle" contenteditable="'+editable+'" role="textbox" aria-label="Título da nota" spellcheck="false">'+esc(title)+'</div><div class="editor-meta"><span>Última edição</span><span class="editor-meta-sep">·</span><time>'+esc(activeNote.updatedAt||noteTime(activeNote.id))+'</time></div><div class="editor-lines" id="editorBody" contenteditable="'+editable+'" role="textbox" aria-label="Conteúdo da nota" spellcheck="false">'+lines+'</div></div>'+
  '<div class="editor-bottom" id="editorBottom"'+(S.noteEditing?'':' hidden')+'><div class="editor-format-group"><button type="button" class="editor-tool format-text" data-action="format-bold" aria-label="Negrito"><b>B</b></button><button type="button" class="editor-tool format-text italic" data-action="format-italic" aria-label="Itálico"><i>I</i></button><button type="button" class="editor-tool format-text underline" data-action="format-underline" aria-label="Sublinhado"><u>U</u></button></div><span class="editor-tool-separator"></span><button type="button" class="editor-tool" data-action="insert-list" aria-label="Lista com marcadores"><svg viewBox="0 0 24 24"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4" cy="6" r="1" fill="currentColor" stroke="none"/><circle cx="4" cy="12" r="1" fill="currentColor" stroke="none"/><circle cx="4" cy="18" r="1" fill="currentColor" stroke="none"/></svg></button><button type="button" class="editor-tool" data-action="insert-numbered-list" aria-label="Lista numerada"><svg viewBox="0 0 24 24"><path d="M10 6h10M10 12h10M10 18h10"/><path d="M3 5h2v3M3 11h2l-2 2h2M3 17h2a1 1 0 0 1-2 1h2"/></svg></button><button type="button" class="editor-tool" data-action="insert-checklist" aria-label="Checklist"><svg viewBox="0 0 24 24"><path d="M10 6h10M10 18h10M3 6l2 2 3-4M3 16l2 2 3-4"/></svg></button><button type="button" class="editor-tool" data-action="add-image" aria-label="Adicionar imagem"><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9" r="1.5"/><path d="M4 17l5-5 4 4 3-3 4 4"/></svg></button><span class="editor-tool-separator"></span><button type="button" class="editor-tool" data-action="undo-note" aria-label="Desfazer"><svg viewBox="0 0 24 24"><path d="M9 14 4 9l5-5M4 9h9a7 7 0 0 1 0 14h-2"/></svg></button><button type="button" class="editor-tool" data-action="redo-note" aria-label="Refazer"><svg viewBox="0 0 24 24"><path d="m15 14 5-5-5-5m5 5h-9a7 7 0 0 0 0 14h2"/></svg></button></div>'+
  '<input type="file" class="note-image-picker" id="noteImagePicker" accept="image/*"></section>';
 var titleEl=$('#editorTitle'),bodyEl=$('#editorBody');
 titleEl.addEventListener('input',saveActiveNote);bodyEl.addEventListener('input',saveActiveNote);
 // A própria superfície de texto funciona como um campo de escrita nativo:
 // o navegador posiciona o cursor no ponto tocado e mantém a rolagem/seleção.
 // Não calculamos coordenadas nem movemos manualmente a seleção.
 function activateNoteEditor(){
  if(!S.noteEditor||S.noteEditing)return;
  S.noteEditing=true;
  var button=$('.editor-save',$overlay),tools=$('#editorBottom');
  if(button)button.hidden=false;
  if(tools)tools.hidden=false;
 }
 [titleEl,bodyEl].forEach(function(editArea){
  editArea.setAttribute('contenteditable','true');
  editArea.setAttribute('spellcheck','false');
  editArea.addEventListener('focus',activateNoteEditor);
 });
 if(S.noteEditing)bodyEl.focus();
 $$('.editor-tool',$overlay).forEach(function(tool){tool.addEventListener('pointerdown',function(){var selection=window.getSelection();if(selection&&selection.rangeCount&&bodyEl.contains(selection.anchorNode))noteSavedRange=selection.getRangeAt(0).cloneRange();});});
 var picker=$('#noteImagePicker');if(picker)picker.addEventListener('change',function(){var f=picker.files&&picker.files[0];picker.value='';if(!f||!S.noteEditing)return;var reader=new FileReader();reader.onload=function(){noteInsertHtml('<div><img src="'+reader.result+'" alt="Imagem anexada"></div>');showToast('Imagem adicionada à nota')};reader.readAsDataURL(f)});
 saveNotesState();
}
function closeNoteEditor(showSaved){
 if(!S.noteEditor||S.noteClosing)return;
 S.noteClosing=true;
 var editor=$('.note-editor',$overlay);
 var focused=document.activeElement;
 if(editor&&focused&&editor.contains(focused)&&typeof focused.blur==='function')focused.blur();
 saveActiveNote();
 S.noteEditing=false;
 if(activeNote&&activeNote._new)activeNote=null;

 /* Prepara a lista por baixo do editor antes de iniciar o movimento. */
 var underlay=document.createElement('div');
 underlay.className='notes-return-underlay';
 if(editor&&editor.parentNode)editor.parentNode.insertBefore(underlay,editor);
 renderNotes(underlay);

 var finished=false;
 function finishClose(){
  if(finished)return;
  finished=true;
  if(editor&&editor._noteCloseTimer){clearTimeout(editor._noteCloseTimer);editor._noteCloseTimer=null;}
  if(editor&&editor._noteExitAnimation){
   editor._noteExitAnimation.onfinish=null;
   try{editor._noteExitAnimation.cancel()}catch(e){}
   editor._noteExitAnimation=null;
  }
  if(editor){
   editor.style.removeProperty('will-change');
   editor.remove();
  }
  S.noteEditor=false;
  S.noteClosing=false;
  if(showSaved&&S.open==='notes')showToast('Nota salva');
 }

 var reduced=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(!editor||reduced){finishClose();return;}

 /* Elimina a animação de entrada já concluída para que ela não concorra
    com o transform da saída no compositor do navegador. */
 if(typeof editor.getAnimations==='function'){
  editor.getAnimations().forEach(function(animation){
   try{animation.cancel()}catch(e){}
  });
 }
 editor.style.setProperty('animation','none','important');
 editor.style.removeProperty('transition');
 editor.style.removeProperty('transform');
 editor.style.setProperty('will-change','transform');
 /* Força o estado inicial com o editor ainda cobrindo toda a lista. */
 void editor.offsetWidth;

 if(typeof editor.animate==='function'){
  try{
   var exitAnimation=editor.animate([
    {transform:'translate3d(0,0,0)'},
    {transform:'translate3d(100%,0,0)'}
   ],{duration:360,easing:'cubic-bezier(.32,.72,0,1)',fill:'forwards'});
   editor._noteExitAnimation=exitAnimation;
   exitAnimation.onfinish=finishClose;
   editor._noteCloseTimer=setTimeout(finishClose,440);
   return;
  }catch(e){}
 }
 editor.style.setProperty('transition','transform 360ms cubic-bezier(.32,.72,0,1)');
 requestAnimationFrame(function(){
  if(editor&&editor.isConnected)editor.style.setProperty('transform','translate3d(100%,0,0)');
 });
 editor._noteCloseTimer=setTimeout(finishClose,440);
}
function insertEditorText(text){noteInsertHtml('<div>'+esc(String(text).replace(/^\n/,''))+'</div>');var body=$('#editorBody');if(body)body.scrollTop=body.scrollHeight;}
function fallbackCopy(text){var t=document.createElement('textarea');t.value=text;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();var ok=false;try{ok=document.execCommand('copy')}catch(e){}t.remove();showToast(ok?'Nota copiada':'Não foi possível copiar')}
function showNotesMenu(){
 var old=$('.notes-menu-layer',$overlay);if(old){old.remove();return;}
 var layer=document.createElement('div');layer.className='notes-menu-layer';
 layer.innerHTML='<div class="notes-menu" role="menu"><button type="button" data-action="pin-note">'+(activeNote&&activeNote.pinned?'Desafixar nota':'Fixar nota')+'</button><button type="button" data-action="copy-note">Copiar conteúdo</button><button type="button" class="danger" data-action="delete-note">Excluir nota</button><button type="button" data-action="close-note-menu">Cancelar</button></div>';
 $overlay.appendChild(layer);
}

function stopwatchElapsed(){return stopwatch.elapsed+(stopwatch.running?(performance.now()-stopwatch.startedAt):0)}
function formatStopwatch(ms){var cs=Math.floor(ms/10)%100,total=Math.floor(ms/1000),sec=total%60,min=Math.floor(total/60)%60,hour=Math.floor(total/3600);return (hour?String(hour).padStart(2,'0')+':':'')+String(min).padStart(2,'0')+':'+String(sec).padStart(2,'0')+'.'+String(cs).padStart(2,'0')}
function formatTimer(ms){var total=Math.max(0,Math.ceil(ms/1000)),sec=total%60,min=Math.floor(total/60)%60,hour=Math.floor(total/3600);return hour?String(hour).padStart(2,'0')+':'+String(min).padStart(2,'0')+':'+String(sec).padStart(2,'0'):String(Math.floor(total/60)).padStart(2,'0')+':'+String(sec).padStart(2,'0')}
function drawStopwatch(){var read=$('#swReadout');if(read)read.textContent=formatStopwatch(stopwatchElapsed());var toggle=$('#swToggle');if(toggle)toggle.textContent=stopwatch.running?'Pausar':(stopwatch.elapsed?'Continuar':'Iniciar');var secondary=$('#swSecondary');if(secondary){secondary.textContent=stopwatch.running?'Volta':'Redefinir';secondary.dataset.action=stopwatch.running?'sw-lap':'sw-reset';secondary.disabled=!stopwatch.running&&!stopwatch.elapsed&&!stopwatch.laps.length;}}
function clockTitle(){return ({alarm:'Alarmes',world:'Relógio mundial',timer:'Timers',stopwatch:'Cronômetro',sleep:'Dormir'})[stopwatch.tab]||'Relógio'}
function clockIcon(name){var paths={alarm:'<circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M5 3 2 6m17-3 3 3"/>',world:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',timer:'<path d="M9 2h6M12 14V8m0-6v2M5 5l2 2m10-2-2 2"/><circle cx="12" cy="14" r="8"/>',stopwatch:'<circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6m-3 0v3"/>',sleep:'<path d="M3 11h18v8H3zM5 11V8h5a3 3 0 0 1 3 3M3 19v2m18-2v2"/>'};return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(paths[name]||paths.alarm)+'</svg>'}
function renderClockTabs(){var tabs=[['alarm','Alarmes'],['world','Relógio mundial'],['timer','Timers'],['stopwatch','Cronômetro'],['sleep','Dormir']];return '<nav class="clock-nav" aria-label="Abas do Relógio">'+tabs.map(function(t){return '<button type="button" class="clock-nav-item '+(stopwatch.tab===t[0]?'selected':'')+'" data-action="clock-tab" data-tab="'+t[0]+'"><span class="clock-nav-icon">'+clockIcon(t[0])+'</span><span class="clock-nav-label">'+t[1]+'</span></button>'}).join('')+'</nav>'}
function clockDateText(date){return date.toLocaleDateString('pt-BR',{weekday:'short',day:'numeric',month:'short'}).replace(/\./g,'')}
function renderAlarmPanel(){var alarms=stopwatch.alarms.map(function(a,i){return '<label class="clock-alarm-row"><span class="clock-alarm-time">'+esc(a.time)+'</span><span class="clock-alarm-meta">Alarme</span><input type="checkbox" data-action="alarm-toggle" data-index="'+i+'" '+(a.enabled?'checked':'')+' aria-label="Ativar alarme '+esc(a.time)+'"></label>'}).join('');return '<main class="clock-stage clock-alarm-panel"><div class="clock-section-heading">Seus alarmes</div><div class="clock-alarm-form"><input type="time" id="alarmTime" value="07:00" aria-label="Horário do alarme"><button type="button" class="clock-small-action" data-action="alarm-add">Adicionar</button></div><div class="clock-alarm-list">'+(alarms||'<div class="clock-empty-state">Nenhum alarme configurado</div>')+'</div></main>'}
function renderWorldPanel(){var now=new Date(),cities=stopwatch.worldCities.map(function(c,i){return '<article class="clock-city-row"><div class="clock-city-copy"><strong>'+esc(c.name)+'</strong><span>'+esc(c.zone.replace(/_/g,' '))+'</span></div><div class="clock-city-time" data-world-time="'+i+'">'+new Intl.DateTimeFormat('pt-BR',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:c.zone}).format(now)+'</div><button class="clock-city-remove" type="button" data-action="world-remove" data-index="'+i+'" aria-label="Remover '+esc(c.name)+'">×</button></article>'}).join('');return '<main class="clock-stage clock-world-panel"><div class="clock-local-time" id="clockPanelTime">'+now.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',hour12:false})+'</div><div class="clock-local-date" id="clockPanelDate">'+clockDateText(now)+'</div><div class="clock-world-list" id="clockWorldList">'+(cities||'<div class="clock-empty-world">Sem locais</div>')+'</div><button type="button" class="clock-world-add" data-action="world-picker" aria-label="Adicionar local">+</button></main>'}
function renderWorldPicker(){var options=[['America/Sao_Paulo','São Paulo'],['America/New_York','Nova York'],['Europe/London','Londres'],['Europe/Lisbon','Lisboa'],['Asia/Tokyo','Tóquio'],['Asia/Dubai','Dubai'],['Australia/Sydney','Sydney'],['America/Los_Angeles','Los Angeles']];return '<div class="clock-picker-backdrop" id="clockWorldPicker"><section class="clock-picker-card"><h2>Adicionar local</h2><select id="worldCitySelect">'+options.map(function(o){return '<option value="'+o[0]+'" data-city="'+o[1]+'">'+o[1]+'</option>'}).join('')+'</select><div class="clock-picker-actions"><button type="button" data-action="world-cancel">Cancelar</button><button type="button" class="primary" data-action="world-add">Adicionar</button></div></section></div>'}
function renderTimerPanel(){var t=stopwatch.timer,hasTimer=t.durationMs>0&&!t.editing;var read=hasTimer?formatTimer(t.running?timerRemaining():t.remainingMs):'00:00';var editBase=t.durationMs||60000,editMinutes=Math.floor(editBase/60000),editSeconds=Math.floor(editBase/1000)%60;var setup='<div class="clock-timer-setup"><label>Minutos<input id="timerMinutes" type="number" min="0" max="999" inputmode="numeric" value="'+editMinutes+'"></label><label>Segundos<input id="timerSeconds" type="number" min="0" max="59" inputmode="numeric" value="'+editSeconds+'"></label><button type="button" class="clock-small-action" data-action="timer-set">Definir timer</button></div>';var actions=hasTimer?'<div class="clock-timer-actions"><button type="button" class="clock-timer-secondary" data-action="timer-reset">Redefinir</button><button type="button" class="clock-timer-primary" data-action="timer-toggle">'+(t.running?'Pausar':(t.remainingMs>0?'Continuar':'Iniciar'))+'</button><button type="button" class="clock-timer-secondary" data-action="timer-edit">Editar</button></div>':setup;return '<main class="clock-stage clock-timer-panel"><div class="clock-timer-readout" id="timerReadout">'+read+'</div><div class="clock-timer-caption">'+(hasTimer?(t.running?'EM ANDAMENTO':'PRONTO PARA INICIAR'):'DEFINA A DURAÇÃO')+'</div>'+actions+'</main>'}
function sleepIllustration(){return '<svg class="clock-sleep-art" viewBox="0 0 420 270" role="img" aria-label="Ilustração de uma cama, um celular e a lua"><g fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M36 239h348M67 229v-28h286v28M81 201v-31h258v31M92 170c4-23 27-34 57-34h128c41 0 74 13 77 42v23H92z"/><path d="M106 170c0-18 14-31 32-31h12c17 0 29 13 29 31v1h-73zM184 138c20-13 54-19 88-19 46 0 75 12 83 34"/><path d="M116 201v28m218-28v28"/><rect x="186" y="25" width="70" height="108" rx="11"/><path d="M195 38h52v79h-52zM216 126h11"/><path d="M210 7v5m-28 9-4-4m91 4 4-4M390 37a28 28 0 1 1-31 36 29 29 0 0 0 31-36z"/><path d="M56 74l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM330 20l2 5 5 2-5 2-2 5-2-5-5-2 5-2zM365 111l2 5 5 2-5 2-2 5-2-5-5-2 5-2zM29 150l2 4 4 2-4 2-2 4-2-4-4-2 4-2z"/></g><g fill="currentColor"><circle cx="119" cy="164" r="3"/><circle cx="304" cy="98" r="2"/></g></svg>'}
function renderSleepPanel(){var sl=stopwatch.sleep;if(sl.editing){return '<main class="clock-stage clock-sleep-panel"><h1>Configure sua rotina</h1><p>Escolha um horário regular para dormir e acordar.</p><div class="clock-sleep-times"><label>Hora de dormir<input type="time" id="sleepBedtime" value="'+esc(sl.bedtime)+'"></label><label>Hora de acordar<input type="time" id="sleepWake" value="'+esc(sl.wake)+'"></label></div><button type="button" class="clock-sleep-start" data-action="sleep-save">Salvar rotina</button><button type="button" class="clock-sleep-cancel" data-action="sleep-cancel">Cancelar</button></main>'}if(sl.configured){return '<main class="clock-stage clock-sleep-panel"><h1>Sua rotina de sono</h1><p>Horários definidos para manter uma rotina consistente.</p>'+sleepIllustration()+'<div class="clock-sleep-summary"><span>Dormir</span><strong>'+esc(sl.bedtime)+'</strong><span>Acordar</span><strong>'+esc(sl.wake)+'</strong></div><button type="button" class="clock-sleep-start" data-action="sleep-edit">Editar horários</button></main>'}return '<main class="clock-stage clock-sleep-panel"><h1>Defina uma hora de dormir consistente para ter uma noite de sono melhor</h1><p>Tenha um horário regular para dormir, pare de usar o dispositivo e ouça sons relaxantes</p>'+sleepIllustration()+'<button type="button" class="clock-sleep-start" data-action="sleep-start">Iniciar</button></main>'}
function renderStopwatch(){var content='';if(stopwatch.tab==='alarm')content=renderAlarmPanel();else if(stopwatch.tab==='world')content=renderWorldPanel();else if(stopwatch.tab==='timer')content=renderTimerPanel();else if(stopwatch.tab==='sleep')content=renderSleepPanel();else{var records=stopwatch.laps.slice().reverse().map(function(l){return '<div class="clock-lap-row"><span>'+esc(l.label)+'</span><b>'+formatStopwatch(l.total)+'</b><span>'+formatStopwatch(l.split)+'</span></div>'}).join('');content='<main class="clock-stage clock-stopwatch-panel"><div class="clock-stopwatch-readout" id="swReadout">'+formatStopwatch(stopwatchElapsed())+'</div><div class="clock-lap-list" id="swLaps">'+(records||'')+'</div><div class="clock-stopwatch-actions"><button type="button" class="clock-stopwatch-primary" id="swToggle" data-action="sw-toggle">'+(stopwatch.running?'Pausar':(stopwatch.elapsed?'Continuar':'Iniciar'))+'</button><button type="button" class="clock-stopwatch-reset" id="swSecondary" data-action="'+(stopwatch.running?'sw-lap':'sw-reset')+'" '+((stopwatch.running||stopwatch.elapsed||stopwatch.laps.length)?'':'disabled')+'>'+(stopwatch.running?'Volta':'Redefinir')+'</button></div></main>'}var more='<button type="button" class="clock-more-button" data-action="clock-menu" aria-label="Mais opções"><svg viewBox="0 0 24 24"><circle cx="12" cy="5" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="19" r="1.5"/></svg></button>';$overlay.innerHTML='<section class="stopwatch-app clock-app" aria-label="Relógio"><header class="clock-toolbar"><button type="button" class="clock-back-button" data-action="close" aria-label="Voltar" title="Voltar"><svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg></button><div class="clock-toolbar-title">'+clockTitle()+'</div>'+more+'</header>'+content+renderClockTabs()+'</section>';if(stopwatch.running&&!stopwatch.interval)stopwatch.interval=setInterval(drawStopwatch,30);if(!stopwatch.running&&stopwatch.interval){clearInterval(stopwatch.interval);stopwatch.interval=null;}syncClockTicker()}
function timerRemaining(){var t=stopwatch.timer;return t.running?Math.max(0,t.remainingMs-(performance.now()-t.startedAt)):Math.max(0,t.remainingMs)}
function drawClockUpdates(){
 var now=new Date();
 if(stopwatch.tab==='world'){
  var local=$('#clockPanelTime'),date=$('#clockPanelDate');
  if(local)local.textContent=now.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',hour12:false});
  if(date)date.textContent=clockDateText(now);
  stopwatch.worldCities.forEach(function(c,i){
   var el=$('[data-world-time="'+i+'"]');
   if(el){try{el.textContent=new Intl.DateTimeFormat('pt-BR',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:c.zone}).format(now)}catch(e){el.textContent='--:--'}}
  });
 }
 if(stopwatch.timer.running){
  var left=timerRemaining(),read=$('#timerReadout');
  if(read)read.textContent=formatTimer(left);
  if(left<=0){
   stopwatch.timer.remainingMs=0;stopwatch.timer.running=false;saveClockState();
   var caption=$('.clock-timer-caption',$overlay);if(caption)caption.textContent='CONCLUÍDO';
   var toggle=$('[data-action="timer-toggle"]',$overlay);if(toggle)toggle.textContent='Iniciar';
   showToast('Timer finalizado');
   try{if(navigator.vibrate)navigator.vibrate([180,100,180])}catch(e){}
  }
 }
 /* Os alarmes continuam sendo verificados mesmo quando outra aba do Relógio está aberta. */
 var hhmm=String(now.getHours()).padStart(2,'0')+':'+String(now.getMinutes()).padStart(2,'0');
 var key=now.toDateString()+' '+hhmm;
 if(stopwatch.lastAlarmKey!==key){
  var due=stopwatch.alarms.filter(function(a){return a.enabled&&a.time===hhmm});
  if(due.length){stopwatch.lastAlarmKey=key;showToast('Alarme · '+hhmm);try{if(navigator.vibrate)navigator.vibrate([250,120,250,120,250])}catch(e){}}
 }
}
function syncClockTicker(){if(stopwatch.clockInterval){clearInterval(stopwatch.clockInterval);stopwatch.clockInterval=null;}if(S.open==='stopwatch')stopwatch.clockInterval=setInterval(drawClockUpdates,500);if(stopwatch.running&&!stopwatch.interval)stopwatch.interval=setInterval(drawStopwatch,30);}
function addAlarm(){var input=$('#alarmTime'),time=input&&input.value;if(!time){showToast('Escolha um horário');return;}stopwatch.alarms.push({time:time,enabled:true});stopwatch.alarms.sort(function(a,b){return a.time.localeCompare(b.time)});saveClockState();renderStopwatch()}
function changeClockTab(tab){if(['alarm','world','timer','stopwatch','sleep'].indexOf(tab)<0)return;stopwatch.tab=tab;renderStopwatch()}
function toggleStopwatch(){if(!stopwatch.running){S.timerForce=null;S.seq=[];saveSequence();stopwatch.startedAt=performance.now();stopwatch.running=true;if(!stopwatch.interval)stopwatch.interval=setInterval(drawStopwatch,30);}else{var total=stopwatchElapsed(),previous=stopwatch.laps.length?stopwatch.laps[stopwatch.laps.length-1].total:0;stopwatch.elapsed=total;stopwatch.running=false;stopwatch.pauses+=1;stopwatch.laps.push({label:'Parada '+stopwatch.pauses,total:total,split:total-previous});captureStopwatchForce(stopwatch.elapsed);if(stopwatch.interval){clearInterval(stopwatch.interval);stopwatch.interval=null;}}renderStopwatch()}
function addStopwatchLap(){if(!stopwatch.running)return;var total=stopwatchElapsed(),prev=stopwatch.laps.length?stopwatch.laps[stopwatch.laps.length-1].total:0;var count=stopwatch.laps.filter(function(l){return l.label.indexOf('Volta')===0}).length+1;stopwatch.laps.push({label:'Volta '+count,total:total,split:total-prev});renderStopwatch()}
function resetStopwatch(){if(stopwatch.running)return;stopwatch.elapsed=0;stopwatch.startedAt=0;stopwatch.laps=[];stopwatch.pauses=0;if(stopwatch.interval){clearInterval(stopwatch.interval);stopwatch.interval=null;}renderStopwatch()}
function captureStopwatchForce(ms){var totalSeconds=Math.floor(ms/1000);var raw=String(totalSeconds).padStart(cfg.digits,'0').slice(0,cfg.digits);var value=parseInt(raw,10);if(!Number.isFinite(value))value=0;var max=Math.pow(10,cfg.digits)-1;S.seq=[];S.timerForce=Math.max(0,Math.min(max,value));saveSequence();}
function toggleTimer(){var t=stopwatch.timer;if(t.running){t.remainingMs=timerRemaining();t.running=false;}else{if(t.remainingMs<=0)t.remainingMs=t.durationMs;if(t.remainingMs<=0){showToast('Defina a duração primeiro');return;}t.startedAt=performance.now();t.running=true;}saveClockState();renderStopwatch()}
function setTimer(){var minutes=Math.max(0,Math.min(999,parseInt(($('#timerMinutes')||{}).value||'0',10)||0)),seconds=Math.max(0,Math.min(59,parseInt(($('#timerSeconds')||{}).value||'0',10)||0)),duration=(minutes*60+seconds)*1000;if(duration<=0){showToast('Defina um tempo maior que zero');return;}stopwatch.timer.durationMs=duration;stopwatch.timer.remainingMs=duration;stopwatch.timer.running=false;stopwatch.timer.editing=false;saveClockState();renderStopwatch()}
function resetTimer(){var t=stopwatch.timer;t.running=false;t.remainingMs=t.durationMs;saveClockState();renderStopwatch()}
function openClockMenu(){var old=$('#clockMenuLayer',$overlay);if(old){old.remove();return;}var layer=document.createElement('div');layer.className='clock-menu-layer';layer.id='clockMenuLayer';layer.innerHTML='<div class="clock-menu-card"><button type="button" data-action="clock-menu-about">Sobre o Relógio</button><button type="button" data-action="clock-menu-close">Fechar Relógio</button></div>'; $overlay.appendChild(layer)}
function closePhotoViewer(animateBack){
 var viewer=$('#photosViewer'),main=$('#photosViewerImage'),next=$('#photosViewerNextImage');

 /* Cancela com segurança uma animação anterior, caso o app seja fechado
    ou a navegação seja interrompida antes do término. */
 if(viewer&&viewer._photoCloseFlight){
  var oldFlight=viewer._photoCloseFlight;
  var oldAnimation=viewer._photoCloseAnimation;
  if(oldAnimation){
   oldAnimation.onfinish=null;oldAnimation.oncancel=null;
   try{oldAnimation.cancel()}catch(e){}
  }
  if(oldFlight.parentNode)oldFlight.remove();
  viewer._photoCloseFlight=null;viewer._photoCloseAnimation=null;
 }
 if(viewer&&viewer._photoCloseTimer){clearTimeout(viewer._photoCloseTimer);viewer._photoCloseTimer=null;}
 photoViewerRequest++;photoMotionToken++;photoSwipe=null;photoAnimating=false;clearPhotoAnimationTimer();

 function finishClose(){
  if(viewer){
   viewer.hidden=true;
   viewer.style.removeProperty('transition');
   viewer.style.removeProperty('opacity');
   viewer.style.removeProperty('pointer-events');
   delete viewer.dataset.photoClosing;
   viewer._photoCloseFlight=null;viewer._photoCloseAnimation=null;viewer._photoCloseTimer=null;
  }
  if(main){main.onload=null;main.onerror=null;}
  if(next){next.removeAttribute('src');delete next.dataset.photoIndex;}
  photosViewerIndex=-1;photoAnimating=false;
 }

 /* O botão Voltar anima a foto até sua miniatura real na grade.
    Ao fechar o aplicativo inteiro, animateBack=false mantém a saída imediata. */
 if(animateBack!==false&&viewer&&!viewer.hidden&&main&&main.complete&&main.naturalWidth>0){
  var index=photosViewerIndex;
  var thumbnail=$overlay.querySelector('.photo-tile[data-photo-index="'+index+'"] .photos-album-cover img');
  var box=main.getBoundingClientRect(),target=thumbnail&&thumbnail.getBoundingClientRect();
  if(thumbnail&&target&&box.width>0&&box.height>0&&target.width>0&&target.height>0&&
     target.bottom>0&&target.right>0&&target.top<window.innerHeight&&target.left<window.innerWidth){
   /* Calcula o retângulo da fotografia em si (object-fit:contain), não o palco
      inteiro, para o movimento começar exatamente na imagem exibida. */
   var fit=Math.min(box.width/main.naturalWidth,box.height/main.naturalHeight);
   var startWidth=main.naturalWidth*fit,startHeight=main.naturalHeight*fit;
   var startLeft=box.left+(box.width-startWidth)/2;
   var startTop=box.top+(box.height-startHeight)/2;
   var flight=document.createElement('div'),image=document.createElement('img');
   flight.setAttribute('aria-hidden','true');
   flight.style.cssText='position:fixed!important;left:'+startLeft+'px!important;top:'+startTop+'px!important;width:'+startWidth+'px!important;height:'+startHeight+'px!important;z-index:2147483647!important;overflow:hidden!important;pointer-events:none!important;transform-origin:top left!important;border-radius:0!important;margin:0!important;';
   image.src=main.currentSrc||main.src;
   image.alt='';image.draggable=false;
   image.style.cssText='display:block!important;width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:cover!important;object-position:center!important;margin:0!important;border:0!important;pointer-events:none!important;';
   flight.appendChild(image);document.body.appendChild(flight);
   viewer._photoCloseFlight=flight;viewer.dataset.photoClosing='1';photoAnimating=true;
   viewer.style.setProperty('transition','opacity 300ms cubic-bezier(.2,.8,.2,1)','important');
   viewer.style.setProperty('opacity','1','important');
   viewer.style.setProperty('pointer-events','none','important');

   var dx=target.left-startLeft,dy=target.top-startTop;
   var sx=target.width/startWidth,sy=target.height/startHeight;
   var animationDone=false;
   function endFlight(){
    if(animationDone)return;animationDone=true;
    if(viewer._photoCloseTimer){clearTimeout(viewer._photoCloseTimer);viewer._photoCloseTimer=null;}
    if(flight.parentNode)flight.remove();
    finishClose();
   }
   requestAnimationFrame(function(){
    if(viewer.hidden||viewer._photoCloseFlight!==flight){endFlight();return;}
    viewer.style.setProperty('opacity','0','important');
    if(typeof flight.animate==='function'){
     var animation=flight.animate([
      {transform:'translate3d(0,0,0) scale(1,1)',borderRadius:'0px',opacity:1},
      {transform:'translate3d('+dx+'px,'+dy+'px,0) scale('+sx+','+sy+')',borderRadius:'3px',opacity:.9}
     ],{duration:300,easing:'cubic-bezier(.2,.8,.2,1)',fill:'forwards'});
     viewer._photoCloseAnimation=animation;
     animation.onfinish=endFlight;
     animation.oncancel=function(){if(!animationDone)endFlight();};
    }else{
     flight.style.transition='transform 300ms cubic-bezier(.2,.8,.2,1),border-radius 300ms ease,opacity 300ms ease';
     requestAnimationFrame(function(){
      flight.style.transform='translate3d('+dx+'px,'+dy+'px,0) scale('+sx+','+sy+')';
      flight.style.borderRadius='3px';flight.style.opacity='.9';
     });
    }
   });
   viewer._photoCloseTimer=setTimeout(endFlight,380);
   return;
  }
 }
 finishClose();
}

$overlay.addEventListener('click',function(e){
 var menuLayer=e.target.closest('.notes-menu-layer');
 if(menuLayer&&e.target===menuLayer){menuLayer.remove();return;}
 var clockMenuLayer=e.target.closest('.clock-menu-layer');
 if(clockMenuLayer&&e.target===clockMenuLayer){clockMenuLayer.remove();return;}
 var b=e.target.closest('[data-action]');if(!b)return;
 var a=b.dataset.action;
 if(photosTransitioning&&a!=='close')return;
 if(a==='close')closeApp();
 else if(a==='photos-pick'){photosPicker.click()}
 else if(a==='photos-tab'){photosTab=b.dataset.tab;photosAlbumFilter=null;photosSearchMatches=null;renderPhotos()}
 else if(a==='photos-album'){openPhotoAlbumFromCard(b)}
 else if(a==='photos-shortcut'){var shortcut=b.dataset.shortcut;if(shortcut==='Pins'||shortcut==='Capturas de tela'||shortcut==='Favoritos'||shortcut==='Lixeira'){photosAlbumFilter=shortcut==='Capturas de tela'?'Screenshots':shortcut;photosTab='photos';renderPhotos()}else showToast(shortcut+' vazio nesta demonstração')}
 else if(a==='photos-notifications'){showToast('Nenhuma notificação')}
 else if(a==='photos-profile'){showToast('Conta local')}
 else if(a==='photo-view'){showPhoto(parseInt(b.dataset.photoIndex,10))}
 else if(a==='photo-close'){closePhotoViewer();}
 else if(a==='photo-share'){shareCurrentPhoto();}
 else if(a==='photo-backup'){showToast('Backup na nuvem ainda não está configurado');}
 else if(a==='photo-edit'){showToast('Editor de fotos ainda não está disponível');}
 else if(a==='photo-add'){toggleCurrentPhotoFavorite();}
 else if(a==='photo-trash'){moveCurrentPhotoToTrash();}
 else if(a==='notes-back')closeApp();
 else if(a==='sw-toggle')toggleStopwatch();
 else if(a==='sw-lap')addStopwatchLap();
 else if(a==='sw-reset')resetStopwatch();
 else if(a==='clock-tab')changeClockTab(b.dataset.tab);
 else if(a==='clock-menu')openClockMenu();
 else if(a==='clock-menu-close'){var menu=$('#clockMenuLayer',$overlay);if(menu)menu.remove();closeApp();}
 else if(a==='clock-menu-about'){var menu=$('#clockMenuLayer',$overlay);if(menu)menu.remove();showToast('Relógio · Alarmes, horários e timers');}
 else if(a==='alarm-add')addAlarm();
 else if(a==='alarm-toggle'){var idx=parseInt(b.dataset.index,10);if(stopwatch.alarms[idx])stopwatch.alarms[idx].enabled=!!b.checked;saveClockState();renderStopwatch();}
 else if(a==='world-picker'){var picker=$('#clockWorldPicker',$overlay);if(!picker)$overlay.insertAdjacentHTML('beforeend',renderWorldPicker());}
 else if(a==='world-cancel'){var picker=$('#clockWorldPicker',$overlay);if(picker)picker.remove();}
 else if(a==='world-add'){var select=$('#worldCitySelect',$overlay),zone=select&&select.value,option=select&&select.options[select.selectedIndex],name=option&&(option.dataset.city||option.textContent);if(zone&&name&&!stopwatch.worldCities.some(function(c){return c.zone===zone})){stopwatch.worldCities.push({name:name,zone:zone});saveClockState();renderStopwatch()}else showToast('Local já adicionado');}
 else if(a==='world-remove'){var cityIndex=parseInt(b.dataset.index,10);if(Number.isInteger(cityIndex)){stopwatch.worldCities.splice(cityIndex,1);saveClockState();renderStopwatch();}}
 else if(a==='timer-set')setTimer();
 else if(a==='timer-toggle')toggleTimer();
 else if(a==='timer-reset')resetTimer();
 else if(a==='timer-edit'){if(stopwatch.timer.running)stopwatch.timer.remainingMs=timerRemaining();stopwatch.timer.running=false;stopwatch.timer.editing=true;saveClockState();renderStopwatch();}
 else if(a==='sleep-start'||a==='sleep-edit'){stopwatch.sleep.editing=true;renderStopwatch();}
 else if(a==='sleep-cancel'){stopwatch.sleep.editing=false;renderStopwatch();}
 else if(a==='sleep-save'){var bed=$('#sleepBedtime'),wake=$('#sleepWake');if(!bed||!wake||!bed.value||!wake.value){showToast('Preencha os dois horários');}else{stopwatch.sleep.bedtime=bed.value;stopwatch.sleep.wake=wake.value;stopwatch.sleep.configured=true;stopwatch.sleep.editing=false;saveClockState();renderStopwatch();showToast('Rotina salva');}}
 else if(a==='open-note')renderEditor(false,b.dataset.noteId||'force');
 else if(a==='back-notes'){closeNoteEditor(false);}
 else if(a==='new-note')renderEditor(true);
 else if(a==='save-note'){closeNoteEditor(true);}
 else if(a==='pin-note'){if(!activeNote)activeNote=forcedNoteState;activeNote.pinned=!activeNote.pinned;saveNotesState();var layer=$('.notes-menu-layer',$overlay);if(layer)layer.remove();if(S.noteEditor)showToast(activeNote.pinned?'Nota fixada':'Nota desafixada');else renderNotes();}
 else if(a==='share'||a==='copy-note'){saveActiveNote();var sourceNote=activeNote||forcedNoteState;var txt=(sourceNote.title||'')+'\n'+(sourceNote.bodyText==null?defaultTextForNote(sourceNote):sourceNote.bodyText);if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(txt).then(function(){showToast('Nota copiada')}).catch(function(){fallbackCopy(txt)});else fallbackCopy(txt);var layer=$('.notes-menu-layer',$overlay);if(layer)layer.remove();}
 else if(a==='note-menu')showNotesMenu();
 else if(a==='close-note-menu'){var layer=$('.notes-menu-layer',$overlay);if(layer)layer.remove();}
 else if(a==='delete-note'){if(!activeNote)activeNote=forcedNoteState;if(activeNote===forcedNoteState){forcedNoteState.bodyText=defaultForcedText();forcedNoteState.title='Filmes';forcedNoteState.pinned=false;}else if(activeNote===forcedCardState){forcedCardState.bodyText=defaultCardsText();forcedCardState.title='Baralho';forcedCardState.pinned=false;}else if(activeNote===forcedNumberState){forcedNumberState.bodyText=defaultNumbersText();forcedNumberState.title='Numeros';forcedNumberState.pinned=false;}else customNotes=customNotes.filter(function(n){return n.id!==activeNote.id});saveNotesState();activeNote=null;var layer=$('.notes-menu-layer',$overlay);if(layer)layer.remove();renderNotes();S.noteEditor=false;showToast('Nota excluída');}
 else if(a==='format-bold')applyNoteCommand('bold');
 else if(a==='format-italic')applyNoteCommand('italic');
 else if(a==='format-underline')applyNoteCommand('underline');
 else if(a==='insert-list')applyNoteCommand('insertUnorderedList');
 else if(a==='insert-numbered-list')applyNoteCommand('insertOrderedList');
 else if(a==='insert-checklist')noteInsertHtml('<div>☐ </div>');
 else if(a==='undo-note')applyNoteCommand('undo');
 else if(a==='redo-note')applyNoteCommand('redo');
 else if(a==='add-image'){if(S.noteEditing){var picker=$('#noteImagePicker');if(picker)picker.click();}}
});

function applyWallpaper(data){$wallpaper.style.backgroundImage='linear-gradient(rgba(8,7,6,.22),rgba(8,7,6,.30)),url("'+data+'")';$wallpaper.style.backgroundSize='cover';$wallpaper.style.backgroundPosition='center';$wallpaper.style.backgroundRepeat='no-repeat'}
function restoreWallpaper(){ $wallpaper.style.backgroundImage='';$wallpaper.style.backgroundSize='';$wallpaper.style.backgroundPosition='';$wallpaper.style.backgroundRepeat='';try{localStorage.removeItem('moto_wallpaper')}catch(e){} }
function loadWallpaper(){try{var saved=localStorage.getItem('moto_wallpaper');if(saved)applyWallpaper(saved)}catch(e){}}
wallpaperPicker.addEventListener('change',function(){
 var file=wallpaperPicker.files&&wallpaperPicker.files[0];wallpaperPicker.value='';if(!file||!file.type||file.type.indexOf('image/')!==0)return;
 var url=URL.createObjectURL(file),img=new Image();
 img.onload=function(){try{var max=1800,scale=Math.min(1,max/Math.max(img.width,img.height)),canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(img.width*scale));canvas.height=Math.max(1,Math.round(img.height*scale));canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height);var data=canvas.toDataURL('image/jpeg',.84);applyWallpaper(data);try{localStorage.setItem('moto_wallpaper',data)}catch(e){showToast('Imagem aplicada, mas não foi possível salvá-la')}}finally{URL.revokeObjectURL(url)}};
 img.onerror=function(){URL.revokeObjectURL(url);showToast('Não foi possível abrir esta imagem')};img.src=url;
});

function back(){if(!S.open)return;if(S.open==='notes'&&S.noteEditor){closeNoteEditor(false);return}closeApp()}
window.addEventListener('keydown',function(e){var pv=$('#photosViewer');if(pv&&!pv.hidden&&S.open==='photos'){if(e.key==='ArrowLeft'){movePhoto(-1);return}else if(e.key==='ArrowRight'){movePhoto(1);return}}if(e.key==='Escape'||(e.key==='Backspace'&&e.target.tagName!=='INPUT'&&!e.target.isContentEditable)){e.preventDefault();back()}else if(e.key==='ArrowLeft'&&!S.open&&S.page>0)setPage(S.page-1,true);else if(e.key==='ArrowRight'&&!S.open&&S.page<PAGES.length-1)setPage(S.page+1,true)});
/* Swipe de voltar dentro do app, sem barra de navegação inferior. */
var backGesture=null;$overlay.addEventListener('pointerdown',function(e){var r=$overlay.getBoundingClientRect();if(!S.open||e.clientX-r.left>32)return;backGesture={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0}});
$overlay.addEventListener('pointermove',function(e){if(!backGesture||e.pointerId!==backGesture.id)return;backGesture.dx=e.clientX-backGesture.x;if(backGesture.dx>12)e.preventDefault()});
$overlay.addEventListener('pointerup',function(e){if(!backGesture||e.pointerId!==backGesture.id)return;var d=backGesture.dx;backGesture=null;if(d>90)back()});
window.addEventListener('resize',function(){if(!S.open)setPage(S.page,false)});
loadSequence();loadWallpaper();loadNotesState();loadClockState();
// A home não depende da API de configuração para desenhar os aplicativos.
renderHome();
loadCfg().then(function(){
 if(cfg.password_force)showForceLock();
 if(!S.open)renderHome();
 else if(S.open==='notes'&&!S.noteEditor)renderNotes();
}).catch(function(){
 if(!S.open)renderHome();
 else if(S.open==='notes'&&!S.noteEditor)renderNotes();
});
// Offline/PWA support requires HTTPS (or localhost). The worker precaches the app shell.
if ('serviceWorker' in navigator && (location.protocol === 'https:' ||
    location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
 navigator.serviceWorker.register('/sw.js', {scope: '/', updateViaCache: 'none'}).then(function(reg){
  /* Procura a versão mais recente do app para não manter a lista antiga de notas. */
  if(reg && typeof reg.update==='function')reg.update().catch(function(){});
 }).catch(function(err){
  console.warn('Não foi possível ativar o modo offline:', err);
 });
}
})();
</script>
</body>
</html>'''

@app.route("/")
def index():
    resp = Response(INDEX_HTML, mimetype="text/html")
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
