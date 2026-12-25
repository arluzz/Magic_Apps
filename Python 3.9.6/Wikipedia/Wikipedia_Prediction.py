from flask import Flask, request, jsonify, render_template_string, Response
from html.parser import HTMLParser
from html import escape
from pathlib import Path
import requests, time, threading
app = Flask(__name__)
state = {"query": None, "ts": 0.0, "lock": threading.Lock()}
HEADERS = {"User-Agent": "WikipediaPrediction/1.1 (https://github.com/arluzz/Magic_Apps)", "Accept": "application/json,text/html;q=0.9", "Accept-Language": "pt-BR,pt;q=0.9"}
WIKIPEDIA_API = "https://pt.wikipedia.org/w/api.php"
WIKIPEDIA_HOME_PAGE = "Wikipédia:Página principal"
WIKI_CACHE = {"data": None, "updated": 0.0, "lock": threading.Lock()}
WIKI_CACHE_SECONDS = 300



class WikipediaMainPageParser(HTMLParser):
    """Extrai os blocos originais da página principal sem alterar sua aparência."""

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"
    }
    ALLOWED_TAGS = {
        "a", "abbr", "b", "blockquote", "br", "caption", "center", "code",
        "dd", "div", "dl", "dt", "em", "figcaption", "figure", "h2", "h3",
        "h4", "hr", "i", "img", "li", "ol", "p", "pre", "small", "span",
        "strong", "sub", "sup", "table", "tbody", "td", "tfoot", "th",
        "thead", "tr", "ul"
    }
    ALLOWED_ATTRS = {
        "align", "alt", "border", "cellpadding", "cellspacing", "class",
        "colspan", "decoding", "dir", "height", "href", "id", "lang",
        "loading", "rel", "rowspan", "src", "srcset", "style", "target",
        "title", "width"
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading_active = False
        self.heading_depth = 0
        self.heading_text = []
        self.pending_section = None
        self.capture_section = None
        self.capture_div_depth = 0
        self.capture_parts = []
        self.skip_raw_tag = None
        self.blocks = {}

    @staticmethod
    def _section_name(text):
        title = " ".join((text or "").casefold().split())
        if title == "artigo em destaque":
            return "featured"
        if title == "eventos atuais":
            return "events"
        return None

    @staticmethod
    def _safe_url(value):
        value = (value or "").strip()
        lowered = value.casefold()
        if lowered.startswith(("javascript:", "data:", "vbscript:")):
            return False
        return True

    def _render_start(self, tag, attrs):
        tag = tag.lower()
        if tag not in self.ALLOWED_TAGS:
            return ""

        rendered = []
        for name, value in attrs:
            name = name.lower()
            if name not in self.ALLOWED_ATTRS or value is None:
                continue
            value = str(value)
            if name in ("href", "src") and not self._safe_url(value):
                continue
            if name == "srcset" and any(
                token in value.casefold() for token in ("javascript:", "data:text/html", "vbscript:")
            ):
                continue
            if name == "style":
                lowered = value.casefold()
                if "expression(" in lowered or "javascript:" in lowered or "@import" in lowered:
                    continue
            rendered.append('{}="{}"'.format(name, escape(value, quote=True)))

        suffix = (" " + " ".join(rendered)) if rendered else ""
        return "<{}{}>".format(tag, suffix)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attributes = dict(attrs)
        classes = (attributes.get("class") or "").split()

        if self.capture_section:
            if self.skip_raw_tag:
                if tag == self.skip_raw_tag:
                    self.skip_raw_tag = None
                return
            if tag in ("script", "style"):
                self.skip_raw_tag = tag
                return
            if tag == "div":
                self.capture_div_depth += 1
            self.capture_parts.append(self._render_start(tag, attrs))
            return

        if self.heading_active:
            if tag not in self.VOID_TAGS:
                self.heading_depth += 1
            return

        if tag == "div" and "main-page-block-heading" in classes:
            self.heading_active = True
            self.heading_depth = 1
            self.heading_text = []
            return

        if (
            tag == "div"
            and "main-page-block-contents" in classes
            and self.pending_section in ("featured", "events")
        ):
            self.capture_section = self.pending_section
            self.capture_div_depth = 1
            self.capture_parts = []
            self.skip_raw_tag = None

    def handle_endtag(self, tag):
        tag = tag.lower()

        if self.capture_section:
            if self.skip_raw_tag:
                if tag == self.skip_raw_tag:
                    self.skip_raw_tag = None
                return

            if tag == "div":
                self.capture_div_depth -= 1
                if self.capture_div_depth <= 0:
                    self.blocks[self.capture_section] = "".join(self.capture_parts).strip()
                    self.capture_section = None
                    self.pending_section = None
                    self.capture_parts = []
                    return

            if tag not in self.VOID_TAGS and tag in self.ALLOWED_TAGS:
                self.capture_parts.append("</{}>".format(tag))
            return

        if self.heading_active:
            if tag not in self.VOID_TAGS:
                self.heading_depth -= 1
            if self.heading_depth <= 0:
                self.pending_section = self._section_name("".join(self.heading_text))
                self.heading_active = False
                self.heading_text = []

    def handle_data(self, data):
        if self.heading_active:
            self.heading_text.append(data)
        elif self.capture_section and not self.skip_raw_tag:
            self.capture_parts.append(escape(data, quote=False))


def load_wikipedia_home():
    """Busca os blocos atuais na página principal e preserva o HTML original da Wikipédia."""
    now = time.time()
    with WIKI_CACHE["lock"]:
        cached = WIKI_CACHE["data"]
        if cached and now - WIKI_CACHE["updated"] < WIKI_CACHE_SECONDS:
            return cached

        try:
            response = requests.get(
                WIKIPEDIA_API,
                params={
                    "action": "parse",
                    "page": WIKIPEDIA_HOME_PAGE,
                    "prop": "text",
                    "format": "json",
                    "formatversion": 2
                },
                headers=HEADERS,
                timeout=25
            )
            response.raise_for_status()
            payload = response.json()
            if "error" in payload:
                raise ValueError(payload["error"].get("info", "Erro retornado pela API da Wikipédia."))

            parsed = payload.get("parse") or {}
            page_html = parsed.get("text", "")
            if isinstance(page_html, dict):
                page_html = page_html.get("*", "")
            if not page_html:
                raise ValueError("A Wikipédia não retornou o conteúdo da página principal.")

            parser = WikipediaMainPageParser()
            parser.feed(page_html)

            featured_html = parser.blocks.get("featured", "")
            events_html = parser.blocks.get("events", "")
            if not featured_html:
                raise ValueError("Não foi possível localizar o bloco original 'Artigo em destaque'.")
            if not events_html:
                raise ValueError("Não foi possível localizar o bloco original 'Eventos atuais'.")

            data = {
                "featured_html": featured_html,
                "events_html": events_html,
                "updated_at": time.strftime("%d/%m/%Y %H:%M:%S", time.localtime())
            }
            WIKI_CACHE["data"] = data
            WIKI_CACHE["updated"] = now
            return data

        except Exception as error:
            if cached:
                return cached
            raise RuntimeError("Não foi possível atualizar a página principal da Wikipédia: " + str(error))


HTML_SEARCH_CSS = r'''<style>
.overlay{display:none;position:fixed;inset:0;z-index:9999;background:#fff;flex-direction:column;color:#202122}
.overlay.on{display:flex}
.search-bar{display:flex;flex:0 0 55px;align-items:center;gap:8px;padding:0 8px;background:#eaecf0;border-bottom:1px solid #c8ccd1}
.icon-btn{display:inline-flex;flex:0 0 32px;align-items:center;justify-content:center;width:32px;height:32px;border:1px solid transparent;border-radius:2px;background:transparent;color:#404244;cursor:pointer}
.icon-btn:hover{background:#eaecf0}
.search-bar input{display:block;flex:1;min-width:0;height:32px;padding:4px 8px;border:1px solid #72777d;border-radius:2px;background:#fff;color:#202122;font:16px Arial,sans-serif}
.search-bar input:focus{outline:1px solid #36c;border-color:#36c}
.results{flex:1;min-height:0;overflow-y:auto;background:#fff}
.result{display:flex;align-items:center;gap:10px;padding:7px 12px;border-bottom:1px solid #eaecf0;color:#202122;text-decoration:none}
.result:hover,.result:focus{background:#f8f9fa}
.thumb{display:flex;flex:0 0 40px;width:40px;height:40px;align-items:center;justify-content:center;overflow:hidden;border:1px solid #c8ccd1;background:#f8f9fa}
.thumb img{width:100%;height:100%;object-fit:cover}
.info{flex:1;min-width:0}
.title{overflow:hidden;color:#202122;font-size:16px;font-weight:700;text-overflow:ellipsis;white-space:nowrap}
.desc{overflow:hidden;color:#54595d;font-size:14px;text-overflow:ellipsis;white-space:nowrap}
.msg{padding:24px 16px;color:#54595d;text-align:center;font-size:14px}
.bottom-link{display:none;padding:12px 16px;border-top:1px solid #c8ccd1;font-size:14px}
.bottom-link a{color:#36c;text-decoration:none}
</style>'''

HTML_SEARCH_OVERLAY = r'''<div class="overlay" id="overlay">
<div class="search-bar">
<button class="icon-btn" id="closeSearch" aria-label="Voltar"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M15 18l-6-6 6-6"/></svg></button>
<input type="search" id="q" placeholder="Pesquisar na Wikipédia" autocomplete="off" enterkeyhint="search" autocorrect="off" autocapitalize="off" spellcheck="false">
<button class="icon-btn" id="clearBtn" style="display:none" aria-label="Limpar"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M15 9l-6 6M9 9l6 6"/></svg></button>
</div>
<div class="results" id="results"></div>
<div class="bottom-link" id="bottom"><a href="#" id="fullLink">Procurar por páginas que contenham <span id="qspan"></span></a></div>
</div>'''

HTML_SEARCH_SCRIPT = r'''<script>
(function(){
const overlay=document.getElementById('overlay'),q=document.getElementById('q'),results=document.getElementById('results'),clearBtn=document.getElementById('clearBtn'),bottom=document.getElementById('bottom'),qspan=document.getElementById('qspan'),fullLink=document.getElementById('fullLink');
let timer=null,lastQ='';
function cap(s){return s.split(/\s+/).map(function(w){return w.charAt(0).toUpperCase()+w.slice(1)}).join(' ')}
document.getElementById('searchIcon').onclick=function(){overlay.classList.add('on');setTimeout(function(){q.focus()},40)};
document.getElementById('closeSearch').onclick=function(){overlay.classList.remove('on');q.value='';results.innerHTML='';bottom.style.display='none';clearBtn.style.display='none';lastQ=''};
clearBtn.onclick=function(){q.value='';results.innerHTML='';bottom.style.display='none';clearBtn.style.display='none';lastQ='';q.focus()};
q.addEventListener('input',function(){var v=q.value.trim();clearBtn.style.display=v?'flex':'none';clearTimeout(timer);if(!v){results.innerHTML='';bottom.style.display='none';lastQ='';return}timer=setTimeout(function(){doSearch(v)},400)});
q.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();var v=q.value.trim();if(!v)return;v=cap(v);fetch('/api/set',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:v})}).catch(function(){}).then(function(){location.href='https://pt.wikipedia.org/wiki/'+encodeURIComponent(v.replace(/ /g,'_'))})}});
fullLink.addEventListener('click',function(e){var v=q.value.trim();if(v){e.preventDefault();v=cap(v);var destination=fullLink.href;fetch('/api/set',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:v})}).catch(function(){}).then(function(){location.href=destination})}});
results.addEventListener('click',function(e){
    var link=e.target.closest('a.result');
    if(!link)return;
    e.preventDefault();
    var title=link.querySelector('.title');
    var term=title?title.textContent.trim():'';
    var destination=link.href;
    if(!term){window.location.href=destination;return}
    fetch('/api/set',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({q:term}),
        keepalive:true
    }).catch(function(){}).then(function(){window.location.href=destination});
});

document.getElementById('headerSearchForm').addEventListener('submit',function(e){
    var field=document.getElementById('headerSearchInput');
    var term=field.value.trim();
    if(!term)return;
    e.preventDefault();
    fetch('/api/set',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({q:term})
    }).catch(function(){}).then(function(){
        window.location.href='https://pt.wikipedia.org/w/index.php?title=Especial:Pesquisar&search='+encodeURIComponent(term);
    });
});

function doSearch(term){if(term===lastQ)return;lastQ=term;results.innerHTML='<div class="msg">Carregando…</div>';bottom.style.display='none';fetch('/api/search?q='+encodeURIComponent(term)).then(function(r){return r.json()}).then(function(data){var pages=data.pages||[];if(!pages.length){results.innerHTML='<div class="msg">Nenhum resultado encontrado</div>';return}var html='';pages.forEach(function(p){var th;if(p.thumbnail&&p.thumbnail.url){var src=p.thumbnail.url.startsWith('//')?'https:'+p.thumbnail.url:p.thumbnail.url;th='<img src="'+src+'" alt="" loading="lazy">'}else th='<svg viewBox="0 0 24 24" fill="#72777d"><path d="M19 5v14H5V5h14m0-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-4.86 8.86l-3 3.87L9 13.14 6 17h12l-3.86-5.14z"/></svg>';var desc=p.description||p.excerpt||'';var href='https://pt.wikipedia.org/wiki/'+encodeURIComponent(p.key.replace(/ /g,'_'));html+='<a class="result" href="'+href+'"><div class="thumb">'+th+'</div><div class="info"><div class="title">'+esc(p.title)+'</div>'+(desc?'<div class="desc">'+esc(desc)+'</div>':'')+'</div></a>'});results.innerHTML=html;qspan.textContent=term;fullLink.href='https://pt.wikipedia.org/w/index.php?search='+encodeURIComponent(term);bottom.style.display='block'}).catch(function(){results.innerHTML='<div class="msg">Erro ao buscar</div>'})}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
})();
</script>'''

HTML_REFRESH_SCRIPT = r'''<script>
(function(){
    var featuredBox = document.querySelector('[data-wiki-section="featured"]');
    var eventsBox = document.querySelector('[data-wiki-section="events"]');

    function updateHome(){
        if (!featuredBox || !eventsBox) return;
        var endpoint = new URL('api/wikipedia-home', window.location.href).toString();

        fetch(endpoint, {cache:'no-store'})
            .then(function(response){
                return response.json().catch(function(){
                    throw new Error('O servidor retornou uma resposta que não é JSON.');
                }).then(function(data){
                    if (!response.ok) throw new Error(data.error || ('Erro HTTP ' + response.status));
                    return data;
                });
            })
            .then(function(data){
                if (!data.featured_html || !data.events_html){
                    throw new Error('A Wikipédia não retornou os dois blocos da página principal.');
                }
                featuredBox.innerHTML = data.featured_html;
                eventsBox.innerHTML = data.events_html;
            })
            .catch(function(error){
                var message = error && error.message ? error.message : 'Erro desconhecido.';
                featuredBox.innerHTML = '<p>Não foi possível atualizar o artigo em destaque.</p>' +
                    '<p style="font-size:13px;color:#a00">Detalhes: ' + escapeHtml(message) + '</p>' +
                    '<p><button type="button" id="retryWikiHome">Tentar novamente</button></p>';
                eventsBox.innerHTML = '<p>Não foi possível atualizar os eventos atuais.</p>' +
                    '<p style="font-size:13px;color:#a00">' + escapeHtml(message) + '</p>';
                var retry = document.getElementById('retryWikiHome');
                if (retry) retry.onclick = updateHome;
            });
    }

    function escapeHtml(value){
        return String(value || '').replace(/[&<>"']/g, function(ch){
            return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch];
        });
    }

    updateHome();
    window.setInterval(updateHome, 5 * 60 * 1000);
})();
</script>'''

def build_home_html():
    """Serve o HTML de referência do usuário, substituindo só as notícias e o destaque."""
    reference_path = Path(__file__).resolve().with_name(
        "Wikipédia, a enciclopédia livre (25_12_2026 16：19：55).html"
    )
    if not reference_path.is_file():
        raise FileNotFoundError(
            "O HTML de referência precisa ficar na mesma pasta do Wikipedia_Prediction.py: "
            + reference_path.name
        )

    page_html = reference_path.read_text(encoding="utf-8")

    # Remove o conteúdo injetado por extensões do navegador no final do arquivo SingleFile.
    extension_marker = "<iframe src allow=microphone"
    extension_position = page_html.find(extension_marker)
    if extension_position >= 0:
        page_html = page_html[:extension_position]

    page_html = page_html.replace(
        '<form role=search action=/w/index.php method=get class=minerva-search-form>',
        '<form id="headerSearchForm" role=search action=/w/index.php method=get class=minerva-search-form>',
        1
    )
    page_html = page_html.replace(
        'id=searchInput type=search',
        'id=headerSearchInput type=search',
        1
    )
    page_html = page_html.replace(
        '<button id=searchIcon',
        '<button type=button id=searchIcon',
        1
    )
    page_html = page_html.replace(
        '<div class=main-page-block-contents id=mwCA',
        '<div class=main-page-block-contents id=mwCA data-wiki-section="featured"',
        1
    )
    page_html = page_html.replace(
        '<div class=main-page-block-contents id=mwGw',
        '<div class=main-page-block-contents id=mwGw data-wiki-section="events"',
        1
    )

    if "</head>" not in page_html:
        raise ValueError("O HTML de referência não contém o fechamento de HEAD.")
    page_html = page_html.replace("</head>", HTML_SEARCH_CSS + "\n</head>", 1)

    if "</body>" not in page_html:
        page_html += "\n</body>\n</html>"
    injection = "\n" + HTML_SEARCH_OVERLAY + "\n" + HTML_SEARCH_SCRIPT + "\n" + HTML_REFRESH_SCRIPT + "\n"
    page_html = page_html.replace("</body>", injection + "</body>", 1)
    return page_html

HTML_WIKI = r'''<!DOCTYPE html>
<html lang="pt"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title></title>
<style>html,body{margin:0;padding:0;background:#fff;height:100%}</style></head>
<body><script>
(function(){var t=0;function p(){fetch('/api/last').then(function(r){return r.json()}).then(function(d){if(d.query&&d.ts>t){t=d.ts;var q=d.query.split(/\s+/).map(function(w){return w.charAt(0).toUpperCase()+w.slice(1)}).join(' ');location.href='https://www.google.com/search?udm=2&q='+encodeURIComponent(q)}}).catch(function(){})}p();setInterval(p,600)})();
</script></body></html>
'''
@app.route('/')
def home():
    try:
        return Response(build_home_html(), mimetype="text/html")
    except Exception as error:
        return Response(
            "Não foi possível abrir o HTML de referência: " + str(error),
            status=500,
            mimetype="text/plain"
        )
@app.route('/wiki')
@app.route('/goog')
def wiki():
    return render_template_string(HTML_WIKI)
@app.route('/api/set', methods=['POST'])
def api_set():
    data = request.get_json(silent=True) or {}
    q = (data.get('q') or '').strip()
    if q:
        with state["lock"]:
            state["query"] = q
            state["ts"] = time.time()
    return jsonify({"ok": True})
@app.route('/api/last')
def api_last():
    with state["lock"]:
        return jsonify({"query": state["query"], "ts": state["ts"]})
@app.route('/api/health')
def api_health():
    return jsonify({
        "ok": True,
        "service": "Wikipedia Prediction",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    })


@app.route('/api/wikipedia-home')
def api_wikipedia_home():
    try:
        return jsonify(load_wikipedia_home())
    except Exception as error:
        return jsonify({"error": str(error)}), 502


@app.route('/api/search')
def api_search():
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({"pages": []})
    try:
        r = requests.get("https://pt.wikipedia.org/w/rest.php/v1/search/title", params={"q": q, "limit": 10}, headers=HEADERS, timeout=8)
        r.raise_for_status()
        return jsonify(r.json())
    except Exception as e:
        return jsonify({"pages": [], "error": str(e)}), 502
      
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
