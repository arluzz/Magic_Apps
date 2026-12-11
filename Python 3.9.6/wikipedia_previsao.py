from flask import Flask, request, jsonify, render_template_string
import requests, time, threading
app = Flask(__name__)
state = {"query": None, "ts": 0.0, "lock": threading.Lock()}
HEADERS = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15", "Accept": "application/json", "Accept-Language": "pt-BR,pt;q=0.9"}
HTML_HOME = r'''<!DOCTYPE html>
<html lang="pt" dir="ltr"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#ffffff">
<title>Wikipédia, a enciclopédia livre</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Linux+Libertine:ital,wght@0,400;0,700;1,400&display=swap');
:root{--font-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Lato,Helvetica,Arial,sans-serif;--font-serif:"Linux Libertine",Georgia,"Times New Roman",Times,serif;--color-base:#202122;--color-subtle:#54595d;--color-placeholder:#72777d;--color-link:#3366cc;--border:#c8ccd1;--bg:#fff;--bg-subtle:#f8f9fa}
*{margin:0;padding:0;box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{font-size:100%}
body{font-family:var(--font-sans);background:var(--bg);color:var(--color-base);line-height:1.4;font-size:16px;min-height:100vh;display:flex;flex-direction:column;-webkit-font-smoothing:antialiased;overflow-y:scroll}
@supports (font:-apple-system-body){body{font-size:94.1176%}}
.header-container{
    padding:0 16px;
    background:#eaecf0;
    box-shadow:inset 0 -1px 3px rgba(0,0,0,.08);
}
.minerva-header{
    display:flex;
    align-items:center;
    width:100%;
    height:3.375em;
    white-space:nowrap;
    border-top:1px solid #c8ccd1;
    margin-top:-1px;
}
.navigation-drawer,.toggle-list{position:relative}
.navigation-drawer{flex:0 0 44px}
.toggle-list__checkbox{
    position:absolute;
    z-index:1;
    opacity:0;
    top:0;
    left:0;
    height:100%;
    width:100%;
    margin:0;
    cursor:pointer;
}
.cdx-button{
    display:inline-flex;
    align-items:center;
    justify-content:center;
    gap:6px;
    box-sizing:border-box;
    min-height:32px;
    margin:0;
    border:1px solid transparent;
    border-radius:2px;
    padding:0 11px;
    background:transparent;
    color:#404244;
    font-family:inherit;
    font-size:1rem;
    font-weight:700;
    cursor:pointer;
}
.cdx-button--size-large{min-height:44px;padding:0 15px}
.cdx-button--icon-only{min-width:32px;padding-left:0;padding-right:0}
.cdx-button--icon-only.cdx-button--size-large{min-width:44px}
.cdx-button--weight-quiet{background:transparent;border-color:transparent;color:#54595d}
.cdx-button--weight-quiet:hover{background:#eaecf0}
.minerva-header .navigation-drawer .toggle-list__checkbox,
.minerva-header .navigation-drawer .toggle-list__toggle{margin-left:-12px}
.minerva-header .branding-box a{
    float:left;
    margin-left:5px;
    font-size:1em;
    text-decoration:none;
    color:#202122;
}
.minerva-header .branding-box a span{line-height:0;font-size:inherit}
.minerva-header .branding-box a>*{float:left}
.minerva-header .branding-box a img{opacity:.67;width:7.4375em;height:1.125em}
.branding-box{flex:0 0 auto}
.minerva-search-form{display:flex;width:100%;flex-grow:1;align-items:center;min-width:0}
.minerva-search-form #searchIcon{margin-left:auto;flex:0 0 44px}
.minerva-header .search-box{flex:1 0 auto;display:none}
.minerva-header #headerSearchInput{cursor:text}
.cdx-text-input{position:relative;box-sizing:border-box;min-width:256px;border-radius:2px;overflow:hidden}
.cdx-text-input--has-start-icon{position:relative}
.cdx-text-input__input{
    display:block;box-sizing:border-box;min-height:32px;width:100%;max-height:2rem;
    margin:0;border:1px solid #72777d;border-radius:2px;padding:4px 8px;
    font-family:inherit;font-size:1rem;line-height:1.375rem;
    background:#fff;color:#202122;
}
.cdx-text-input__input:focus{outline:1px solid transparent;border-color:#36c;box-shadow:inset 0 0 0 1px #36c}
.cdx-text-input__input::placeholder{color:#72777d;opacity:1}
.cdx-text-input--has-start-icon .cdx-text-input__input{padding-left:32px}
.cdx-text-input__start-icon{
    position:absolute;top:50%;left:8px;transform:translateY(-50%);
    width:20px;height:20px;display:inline-block;background-color:#202122;
    -webkit-mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"M8 1a7 7 0 015.605 11.191l5.102 5.102-1.414 1.414-5.102-5.102A7 7 0 118 1m0 2a5 5 0 100 10A5 5 0 008 3\"/></svg>");
    mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"M8 1a7 7 0 015.605 11.191l5.102 5.102-1.414 1.414-5.102-5.102A7 7 0 118 1m0 2a5 5 0 100 10A5 5 0 008 3\"/></svg>");
    mask-position:center;mask-repeat:no-repeat;mask-size:20px;
}
.minerva-user-navigation{
    display:flex;
    min-width:auto;
    min-height:3.375em;
    height:100%;
    width:auto;
    align-items:center;
    justify-content:flex-end;
    position:relative;
    flex:0 0 auto;
    margin-right:-12px;
}
.minerva-user-menu .toggle-list__toggle{gap:0;padding-right:11px;padding-left:11px}
.minerva-user-menu .toggle-list__toggle::after{
    content:"";
    min-width:10px;
    min-height:10px;
    width:1rem;
    height:1rem;
    display:inline-block;
    vertical-align:text-bottom;
    background-color:#54595d;
    -webkit-mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"m16.7 8-6 6H9.3l-6-6 1.4-1.4 5.3 5.3 5.3-5.3z\"/></svg>");
    mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"m16.7 8-6 6H9.3l-6-6 1.4-1.4 5.3 5.3 5.3-5.3z\"/></svg>");
    mask-position:center;
    mask-repeat:no-repeat;
    mask-size:1rem;
}
.minerva-icon{
    min-width:10px;
    min-height:10px;
    width:calc(1rem + 4px);
    height:calc(1rem + 4px);
    display:inline-block;
    vertical-align:text-bottom;
    background-color:#54595d;
    -webkit-mask-position:center;
    mask-position:center;
    -webkit-mask-repeat:no-repeat;
    mask-repeat:no-repeat;
    -webkit-mask-size:calc(1rem + 4px);
    mask-size:calc(1rem + 4px);
}
.minerva-icon--menu{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=menu&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=menu&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--search{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=search&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=search&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--userAvatarOutline{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=userAvatarOutline&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=userAvatarOutline&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--die{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=die&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=die&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--mapPin{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=mapPin&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=mapPin&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--userAvatar{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=userAvatar&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=userAvatar&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--logIn{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=logIn&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=logIn&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--settings{
    -webkit-mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=settings&format=original&lang=pt&skin=minerva&version=99j4f");
    mask-image:url("https://pt.wikipedia.org/w/load.php?modules=skins.minerva.icons&image=settings&format=original&lang=pt&skin=minerva&version=99j4f");
}
.minerva-icon--newspaper{
    -webkit-mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"M12 15H8v-1h4zm4 0h-3V8h3zm-4-2H8v-1h4zm0-2H8v-1h4zm0-2H8V8h4zm4-2H8V5h8z\"/><path d=\"M20 19H3a3 3 0 01-3-3V4h2v12a1 1 0 001 1h1V1h16zM6 17h12V3H6z\"/></svg>");
    mask-image:url("data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" fill=\"%23000\"><path d=\"M12 15H8v-1h4zm4 0h-3V8h3zm-4-2H8v-1h4zm0-2H8v-1h4zm0-2H8V8h4zm4-2H8V5h8z\"/><path d=\"M20 19H3a3 3 0 01-3-3V4h2v12a1 1 0 001 1h1V1h16zM6 17h12V3H6z\"/></svg>");
}
.minerva-header .cdx-button--icon-only span+span{
    position:absolute!important;
    width:1px;height:1px;margin:-1px;padding:0;border:0;
    overflow:hidden;clip:rect(1px,1px,1px,1px);
}
#mw-mf-page-left{
    position:fixed;
    top:0;left:0;bottom:0;
    min-width:275px;
    max-width:80%;
    visibility:hidden;
    z-index:202;
    overflow-y:auto;
    background:#eaecf0;
    transform:translate(-100%,0);
    transition:opacity 250ms ease-in-out,visibility 250ms ease-in-out,transform 250ms ease-in-out;
}
#mw-mf-page-left ul{padding:0 0 22px;list-style:none}
#mw-mf-page-left .toggle-list-item{
    display:block;
    position:relative;
    background:#fff;
    border-top:1px solid #dadde3;
    margin-top:-1px;
}
#mw-mf-page-left .toggle-list-item:first-child{border-top:0}
.toggle-list-item__anchor{
    display:flex;
    align-items:center;
    gap:6px;
    padding:.75em .875em;
    text-decoration:none;
}
.toggle-list-item__label{color:#54595d;font-weight:700;font-size:.875rem}
#mw-mf-page-left .hlist{display:flex;flex-wrap:wrap}
#mw-mf-page-left .hlist li{background:transparent;border:0;margin:0;font-size:.75em}
#mw-mf-page-left .hlist a{color:#36c;padding:.7em 12px}
.donate-banner{position:absolute;top:10000px;padding:.75em .875em;display:flex;align-items:center;background:#fff;border-top:1px solid #dadde3;color:#54595d;font-size:.875rem;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.donate-banner__link{display:flex;text-decoration:none;width:100%;align-items:center;justify-content:space-between}
.donate-banner__text-container{display:flex;flex-direction:column;flex-grow:1;max-width:200px}
.donate-banner__text{display:block;margin-bottom:15px}
.donate-banner__subtitle{display:block;color:#54595d;font-weight:400;white-space:normal;overflow-wrap:break-word}
.donate-banner__gif{width:75px;flex-shrink:0}
.main-menu-mask{
    position:fixed;
    inset:0;
    opacity:0;
    background:rgba(0,0,0,.8);
    z-index:201;
    visibility:hidden;
    transition:opacity 100ms ease-in-out,visibility 100ms ease-in-out;
}
#main-menu-input:checked ~ #mw-mf-page-left{visibility:visible;transform:translate(0,0)}
#main-menu-input:checked ~ .main-menu-mask{visibility:visible;opacity:1}
.toggle-list__list--drop-down{
    background:#fff;
    position:absolute;
    overflow-y:auto;
    z-index:203;
    box-shadow:0 5px 17px rgba(0,0,0,.24),0 0 1px #a2a9b1;
    visibility:hidden;
    opacity:0;
    transform:translateY(-8px);
    transition:opacity 100ms ease-in-out,transform 100ms ease-in-out,visibility 100ms ease-in-out;
}
.minerva-user-menu-list{
    top:100%;
    margin-top:2px;
    right:0;
    min-width:200px;
    max-width:21.875em;
    border-radius:2px;
    list-style:none;
    padding:0;
}
#minerva-user-menu-checkbox:checked ~ .minerva-user-menu-list{
    visibility:visible;
    opacity:1;
    transform:translateY(0);
}
.minerva-user-menu-list .toggle-list-item{display:block}
.minerva-user-menu-list .toggle-list-item:hover{background:#eaecf0}
@media screen and (min-width:640px){
    .minerva-header .branding-box{min-width:8.3125em;width:auto}
    .minerva-header .search-box{display:block;width:23.4375em;max-width:23.4375em}
    .minerva-header #searchIcon{display:none}
}
@media screen and (min-width:720px){.minerva-header .branding-box{min-width:10.0625em}}
@media (prefers-reduced-motion:reduce){
    *,*::before,*::after{animation-duration:.01ms!important;transition-duration:0ms!important;scroll-behavior:auto!important}
}
.main{flex:1;margin:0 16px}
.main-page-responsive-columns{display:block}
.main-page-first-row>div{background-color:rgb(240,249,240)}
.main-page-first-row>div+div{margin-top:30px}
.section-heading{
    color:rgb(85,85,85);
    font-size:1.8em;
    font-variant:small-caps;
    padding:10px 10px 10px 25px;
    background-color:#fff;
    border-bottom:1px solid rgb(85,85,85);
}
.main-page-block-contents{
    border-top:3px solid #fff;
    padding:10px;
    line-height:1.65;
    overflow-wrap:break-word;
}
.featured{background:transparent}
.featured-text{font-size:1rem;line-height:1.65;font-family:var(--font-sans)}
.featured-text p{margin:.5em 0 1em}
.featured-text a{color:var(--color-link);text-decoration:none}
.featured-text a:active{text-decoration:underline}
.featured-text b{font-weight:700}
.featured-text i{font-style:italic}
.featured-img{
    float:right;
    width:150px;
    margin:0 0 .6em .6em;
}
.featured-img img{
    width:150px;
    height:200px;
    display:block;
    border:1px solid #c8ccd1;
    background:#f8f9fa;
}
.events-column{background:rgb(240,240,249)}
.events{padding:10px;line-height:1.65}
.events-img{float:right;width:125px;margin:0 0 .6em .6em}
.events-img img{display:block;width:125px;height:83px;border:1px solid #c8ccd1}
.events ul{list-style-type:disc;padding-left:1em;padding-inline:1em 0}
.events li{font-size:1rem;line-height:1.65;margin-bottom:10px}
.events li:last-child{margin-bottom:0}
@media (min-width:901px){
    .main-page-responsive-columns{display:flex;flex-wrap:wrap;justify-content:space-between}
    .main-page-responsive-columns>div:first-of-type{flex:1.18 1 0%;margin-right:2px}
    .main-page-responsive-columns>div:last-of-type{flex:1 1 0%}
    .main-page-first-row>div+div{margin-top:0}
}
@media (max-width:900px){
    .main-page-first-row>div:last-of-type{background-color:rgb(240,240,249)}
}
.events a{color:var(--color-link);text-decoration:none}
.footer{margin-top:auto;padding:16px;background:var(--bg-subtle);border-top:1px solid #eaecf0;font-size:13px;color:var(--color-subtle);text-align:center}
.footer a{color:var(--color-link);text-decoration:none;margin:0 4px}
.overlay{display:none;position:fixed;inset:0;background:#fff;z-index:200;flex-direction:column}
.overlay.on{display:flex}
.search-bar{display:flex;align-items:center;height:3.375rem;padding:0 8px 0 4px;border-bottom:1px solid var(--border);gap:4px;background:#fff}
.search-bar input{flex:1;border:none;outline:none;font-size:16px;font-family:var(--font-sans);padding:10px 4px;background:transparent;color:var(--color-base)}
.search-bar input::placeholder{color:var(--color-placeholder)}
.results{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch}
.result{display:flex;align-items:flex-start;gap:12px;padding:11px 16px;border-bottom:1px solid #f0f0f0;text-decoration:none;color:inherit}
.result:active{background:#f6f6f6}
.thumb{width:48px;height:48px;border-radius:3px;background:#eaecf0;flex-shrink:0;overflow:hidden;display:flex;align-items:center;justify-content:center}
.thumb img{width:100%;height:100%;object-fit:cover}
.thumb svg{width:22px;height:22px;opacity:.45}
.info{flex:1;min-width:0}
.title{font-size:16px;font-weight:500;color:var(--color-base);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:1px}
.desc{font-size:13.5px;color:var(--color-subtle);line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.msg{padding:36px 16px;text-align:center;color:var(--color-placeholder);font-size:15px}
.bottom-link{padding:12px 16px;border-top:1px solid #eaecf0;font-size:14px;display:none}
.bottom-link a{color:var(--color-link);text-decoration:none}

/* Busca móvel: estilos baseados na captura da interface Minerva/MediaWiki. */
.overlay{
    display:none;
    position:fixed;
    inset:0;
    z-index:450;
    width:100vw;
    height:100vh;
    height:100dvh;
    max-width:none;
    max-height:none;
    border:0;
    border-radius:0;
    box-shadow:none;
    background:#fff;
    color:#202122;
    flex-direction:column;
}
.overlay.on{display:flex}
.search-bar{
    display:flex;
    flex:0 0 55px;
    align-items:center;
    box-sizing:border-box;
    width:100%;
    height:55px;
    min-height:55px;
    gap:8px;
    padding:0 8px;
    border:0;
    border-bottom:1px solid #c8ccd1;
    background:#eaecf0;
}
.icon-btn{
    display:inline-flex;
    flex:0 0 32px;
    align-items:center;
    justify-content:center;
    width:32px;
    min-width:32px;
    height:32px;
    margin:0;
    padding:0;
    border:1px solid transparent;
    border-radius:2px;
    background:transparent;
    color:#404244;
    cursor:pointer;
}
.icon-btn:hover{background:#eaecf0}
.icon-btn svg{display:block;flex:0 0 20px}
.search-bar input{
    display:block;
    flex:1 1 auto;
    box-sizing:border-box;
    width:100%;
    min-width:0;
    min-height:32px;
    height:32px;
    max-height:32px;
    margin:0;
    padding:4px 8px;
    border:1px solid #72777d;
    border-radius:2px;
    outline:0;
    background:#fff;
    color:#202122;
    font-family:var(--font-sans);
    font-size:16px;
    line-height:1.375rem;
    box-shadow:inset 0 0 0 1px transparent;
}
.search-bar input:hover{border-color:#27292d}
.search-bar input:focus{
    border-color:#36c;
    box-shadow:inset 0 0 0 1px #36c;
}
.search-bar input::placeholder{color:#72777d;opacity:1}
.results{
    display:block;
    flex:1 1 auto;
    min-height:0;
    width:100%;
    box-sizing:border-box;
    overflow-x:hidden;
    overflow-y:auto;
    padding:0;
    background:#fff;
    -webkit-overflow-scrolling:touch;
}
.result{
    display:flex;
    position:relative;
    align-items:center;
    box-sizing:border-box;
    width:100%;
    min-height:52px;
    margin:0;
    padding:6px 8px;
    border:0;
    border-radius:0;
    background:#fff;
    color:#202122;
    text-decoration:none;
    font-size:16px;
    line-height:1.375rem;
    transition:background-color .1s ease;
}
.result:hover,.result:focus{background:#f8f9fa;text-decoration:none}
.result:active{background:#eaecf0}
.thumb{
    display:inline-flex;
    flex:0 0 40px;
    align-items:center;
    justify-content:center;
    box-sizing:border-box;
    width:40px;
    min-width:40px;
    height:40px;
    min-height:40px;
    margin-right:8px;
    overflow:hidden;
    border:1px solid #c8ccd1;
    border-radius:2px;
    background:#f8f9fa;
}
.thumb img{display:block;width:100%;height:100%;object-fit:cover}
.thumb svg{width:20px;height:20px;opacity:.55}
.info{flex:1 1 auto;min-width:0;max-width:100%}
.title{
    margin:0;
    overflow:hidden;
    color:#202122;
    font-size:16px;
    font-weight:700;
    line-height:1.375rem;
    text-overflow:ellipsis;
    white-space:nowrap;
}
.desc{
    display:block;
    overflow:hidden;
    color:#54595d;
    font-size:14px;
    font-weight:400;
    line-height:1.375rem;
    text-overflow:ellipsis;
    white-space:nowrap;
}
.msg{
    padding:24px 16px;
    color:#54595d;
    text-align:center;
    font-size:14px;
    line-height:1.5;
}
.bottom-link{
    display:none;
    flex:0 0 auto;
    box-sizing:border-box;
    padding:12px 16px;
    border-top:1px solid #c8ccd1;
    background:#fff;
    color:#54595d;
    font-size:14px;
    line-height:1.4;
}
.bottom-link a{color:#36c;text-decoration:none}
.bottom-link a:hover{text-decoration:underline}
@media (prefers-reduced-motion:reduce){
    .result{transition:none}
}

</style>
</head>
<body>
<header class="header-container header-chrome">
<div class="minerva-header">
    <nav class="navigation-drawer toggle-list view-border-box">
        <input type="checkbox" id="main-menu-input" class="toggle-list__checkbox" role="button" aria-haspopup="true" aria-expanded="false" aria-labelledby="mw-mf-main-menu-button">
        <label for="main-menu-input" id="mw-mf-main-menu-button" aria-hidden="true" class="cdx-button cdx-button--size-large cdx-button--fake-button cdx-button--fake-button--enabled cdx-button--icon-only cdx-button--weight-quiet toggle-list__toggle">
            <span class="minerva-icon minerva-icon--menu"></span><span></span>
        </label>
        <div id="mw-mf-page-left" class="menu view-border-box">
            <ul id="p-navigation" class="toggle-list__list">
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/wiki/Wikip%C3%A9dia:P%C3%A1gina_principal"><span class="minerva-icon minerva-icon--newspaper"></span><span class="toggle-list-item__label">Página principal</span></a></li>
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/wiki/Especial:Aleat%C3%B3ria"><span class="minerva-icon minerva-icon--die"></span><span class="toggle-list-item__label">Aleatório</span></a></li>
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/wiki/Especial:Nearby"><span class="minerva-icon minerva-icon--mapPin"></span><span class="toggle-list-item__label">Nas redondezas</span></a></li>
            </ul>
            <ul id="p-personal" class="toggle-list__list">
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/w/index.php?title=Especial:Criar_conta&amp;returnto=Wikip%C3%A9dia%3AP%C3%A1gina+principal"><span class="minerva-icon minerva-icon--userAvatar"></span><span class="toggle-list-item__label">Criar conta</span></a></li>
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/w/index.php?title=Especial:Entrar&amp;returnto=Wikip%C3%A9dia%3AP%C3%A1gina+principal"><span class="minerva-icon minerva-icon--logIn"></span><span class="toggle-list-item__label">Iniciar sessão</span></a></li>
            </ul>
            <ul id="pt-preferences" class="toggle-list__list">
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/w/index.php?title=Especial:MobileOptions&amp;returnto=Wikip%C3%A9dia%3AP%C3%A1gina+principal"><span class="minerva-icon minerva-icon--settings"></span><span class="toggle-list-item__label">Definições</span></a></li>
            </ul>
            <div class="donate-banner">
                <a href="https://donate.wikimedia.org/?wmf_source=donate&amp;wmf_medium=sidebar&amp;wmf_campaign=pt.wikipedia.org&amp;uselang=pt&amp;wmf_key=minerva" class="donate-banner__link">
                    <div class="donate-banner__text-container"><span class="donate-banner__text">Doar agora</span><span class="donate-banner__subtitle">Se a Wikipédia for útil para si, faça um donativo hoje.</span></div>
                    <picture><source srcset="https://pt.wikipedia.org/static/images/donate/donate.png" media="(prefers-reduced-motion)"><img src="https://pt.wikipedia.org/static/images/donate/donate.gif" alt="" class="donate-banner__gif" loading="lazy"></picture>
                </a>
            </div>
            <ul class="hlist">
                <li><a href="https://pt.wikipedia.org/wiki/Wikip%C3%A9dia:Sobre_a_Wikip%C3%A9dia">Sobre a Wikipédia</a></li>
                <li><a href="https://pt.wikipedia.org/wiki/Wikip%C3%A9dia:Aviso_geral">Avisos gerais</a></li>
            </ul>
        </div>
        <label class="main-menu-mask" for="main-menu-input"></label>
    </nav>

    <div class="branding-box">
        <a href="https://pt.wikipedia.org/wiki/Wikip%C3%A9dia:P%C3%A1gina_principal">
            <span><img src="https://pt.wikipedia.org/static/images/mobile/copyright/wikipedia-wordmark-fr.svg" alt="Wikipédia" width="119" height="18" style="width:7.4375em;height:1.125em;"></span>
        </a>
    </div>

    <form role="search" action="https://pt.wikipedia.org/w/index.php" method="get" class="minerva-search-form" id="headerSearchForm">
        <div class="search-box">
            <div class="cdx-typeahead-search cdx-typeahead-search--show-thumbnail cdx-typeahead-search--auto-expand-width">
                <div class="cdx-search-input">
                    <div class="cdx-search-input__input-wrapper">
                        <div class="cdx-text-input cdx-text-input--has-start-icon">
                            <input type="hidden" name="title" value="Especial:Pesquisar">
                            <input class="search cdx-text-input__input" id="headerSearchInput" type="search" name="search" placeholder="Pesquisar na Wikipédia" aria-label="Pesquisar na Wikipédia" autocapitalize="none" spellcheck="false" autocomplete="off" value="">
                            <span class="cdx-text-input__icon cdx-text-input__start-icon"></span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        <button type="button" id="searchIcon" class="cdx-button cdx-button--size-large cdx-button--icon-only cdx-button--weight-quiet" aria-label="Pesquisar">
            <span class="minerva-icon minerva-icon--search"></span><span>Procurar</span>
        </button>
    </form>

    <div class="minerva-badge-container" style="display:none"><button id="minerva-badge" class="cdx-button cdx-button--size-large cdx-button--icon-only cdx-button--weight-quiet"><span class="minerva-icon"></span><span></span></button></div>

    <nav class="minerva-user-navigation" aria-label="Navegação do utilizador">
        <div class="toggle-list minerva-user-menu">
            <input type="checkbox" id="minerva-user-menu-checkbox" class="toggle-list__checkbox" role="button" aria-labelledby="minerva-user-menu-toggle" aria-expanded="false" aria-haspopup="true">
            <label id="minerva-user-menu-toggle" for="minerva-user-menu-checkbox" aria-hidden="true" class="cdx-button cdx-button--size-large cdx-button--fake-button cdx-button--fake-button--enabled cdx-button--icon-only cdx-button--weight-quiet toggle-list__toggle">
                <span class="minerva-icon minerva-icon--userAvatarOutline"></span><span>Menu do utilizador</span>
            </label>
            <ul class="toggle-list__list new minerva-user-menu-list toggle-list__list--drop-down" id="user-menu-list">
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/w/index.php?title=Especial:Criar_conta&amp;returnto=Wikip%C3%A9dia%3AP%C3%A1gina+principal"><span class="minerva-icon minerva-icon--userAvatar"></span><span class="toggle-list-item__label">Criar conta</span></a></li>
                <li class="toggle-list-item"><a class="toggle-list-item__anchor" href="https://pt.wikipedia.org/w/index.php?title=Especial:Entrar&amp;returnto=Wikip%C3%A9dia%3AP%C3%A1gina+principal"><span class="minerva-icon minerva-icon--logIn"></span><span class="toggle-list-item__label">Iniciar sessão</span></a></li>
            </ul>
        </div>
    </nav>
</div>
</header>
<main class="main">
<div class="main-page-responsive-columns main-page-first-row">
    <div class="featured-column">
        <div class="section-heading">Artigo em destaque</div>
        <div class="main-page-block-contents featured">
            <figure class="featured-img">
                <a href="https://pt.wikipedia.org/wiki/Pombo-passageiro" title="Pombo-passageiro">
                    <img src="https://thumb.wikimedia.org/wikipedia/commons/thumb/0/03/Bird_lore_%281913%29_%2814562557107%29.jpg/250px-Bird_lore_%281913%29_%2814562557107%29.jpg?utm_source=pt.wikipedia.org&amp;utm_campaign=parser&amp;utm_content=thumbnail" srcset="https://thumb.wikimedia.org/wikipedia/commons/thumb/0/03/Bird_lore_%281913%29_%2814562557107%29.jpg/330px-Bird_lore_%281913%29_%2814562557107%29.jpg?utm_source=pt.wikipedia.org&amp;utm_campaign=parser&amp;utm_content=thumbnail 2x" alt="Pombo-passageiro" width="150" height="200" loading="lazy">
                </a>
            </figure>
            <div class="featured-text">
                <p><b><a href="https://pt.wikipedia.org/wiki/Pombo-passageiro">Pombo-passageiro</a></b> ou <b>pombo-viajante</b> (<a href="https://pt.wikipedia.org/wiki/Nome_cient%C3%ADfico">nome científico</a>: <i><b>Ectopistes migratorius</b></i>) é uma espécie <a href="https://pt.wikipedia.org/wiki/Extin%C3%A7%C3%A3o">extinta</a> de <a href="https://pt.wikipedia.org/wiki/Pombo">pombo</a> que era <a href="https://pt.wikipedia.org/wiki/Endemismo">endêmica</a> da <a href="https://pt.wikipedia.org/wiki/Am%C3%A9rica_do_Norte">América do Norte</a>. Único membro do gênero <i><b>Ectopistes</b></i>, a ave desapareceu na natureza por volta do ano 1900, e o último exemplar conhecido, uma fêmea chamada <a href="https://pt.wikipedia.org/wiki/Martha_(pombo-passageiro)">Martha</a>, morreu no <a href="https://pt.wikipedia.org/wiki/Zool%C3%B3gico_de_Cincinnati">Zoológico de Cincinnati</a> em 1 de setembro de 1914.</p>
                <p>O pombo-passageiro apresentava <a href="https://pt.wikipedia.org/wiki/Dimorfismo_sexual">dimorfismo sexual</a>: tamanho e coloração dos machos eram diferentes das fêmeas. O macho tinha 39 a 41 cm de comprimento, e eram principalmente cinza nas partes superiores, mais claro na parte inferior, com penas <a href="https://pt.wikipedia.org/wiki/Iridesc%C3%AAncia">iridescentes</a> cor de bronze no pescoço e manchas pretas nas asas. A fêmea media 38 a 40 cm e era mais opaca e marrom do que o macho de um modo geral. Os jovens eram semelhantes à fêmea, mas sem iridescência. Habitava principalmente as florestas decíduas do leste da <a href="https://pt.wikipedia.org/wiki/Am%C3%A9rica_do_Norte">América do Norte</a> e também foi registrado em outros lugares, mas se reproduzia principalmente em torno dos <a href="https://pt.wikipedia.org/wiki/Grandes_Lagos_da_Am%C3%A9rica_do_Norte">Grandes Lagos</a>. <i>(<b><a href="https://pt.wikipedia.org/wiki/Pombo-passageiro">Artigo completo...</a></b>)</i></p>
            </div>
        </div>
    </div>

    <div class="events-column">
        <div class="section-heading">Eventos atuais</div>
        <div class="main-page-block-contents events">
            <figure class="events-img">
                <a href="https://pt.wikipedia.org/wiki/Inc%C3%AAndios_nos_estados_do_Amazonas_e_Par%C3%A1_em_2026" title="Incêndios nos estados do Amazonas e Pará em 2026">
                    <img src="https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e0/Amazofires_amo_20261012.jpg/250px-Amazofires_amo_20261012.jpg?utm_source=pt.wikipedia.org&amp;utm_campaign=parser&amp;utm_content=thumbnail" alt="Imagem de satélite dos incêndios" width="125" height="83" loading="lazy">
                </a>
            </figure>
            <ul>
                <li><b><a href="https://pt.wikipedia.org/wiki/Inc%C3%AAndios_nos_estados_do_Amazonas_e_Par%C3%A1_em_2026">Onda de incêndios florestais clandestinos</a></b> <i>(imagem de satélite)</i> nos estados brasileiros do <a href="https://pt.wikipedia.org/wiki/Amazonas">Amazonas</a> e do <a href="https://pt.wikipedia.org/wiki/Par%C3%A1">Pará</a> encobre cidades como <a href="https://pt.wikipedia.org/wiki/Manaus">Manaus</a>, <a href="https://pt.wikipedia.org/wiki/Parintins">Parintins</a> e <a href="https://pt.wikipedia.org/wiki/Santar%C3%A9m_(Par%C3%A1)">Santarém</a> com densas nuvens de fumaça.</li>
                <li><b><a href="https://pt.wikipedia.org/wiki/Nidal_Hasan">Nidal Hasan</a></b>, responsável pelo <a href="https://pt.wikipedia.org/wiki/Tiroteio_de_Fort_Hood_de_2009">tiroteio de Fort Hood de 2009</a>, é executado por <a href="https://pt.wikipedia.org/wiki/Fuzilamento">fuzilamento</a>, na primeira execução realizada pelas <a href="https://pt.wikipedia.org/wiki/For%C3%A7as_Armadas_dos_Estados_Unidos">Forças Armadas dos Estados Unidos</a> desde 1961.</li>
                <li>Nas <b><a href="https://pt.wikipedia.org/wiki/Elei%C3%A7%C3%B5es_gerais_na_Espanha_em_2026">eleições gerais espanholas</a></b>, o <a href="https://pt.wikipedia.org/wiki/Partido_Popular_(Espanha)">Partido Popular</a>, liderado por <a href="https://pt.wikipedia.org/wiki/Alberto_N%C3%BA%C3%B1ez_Feij%C3%B3o">Alberto Núñez Feijóo</a>, conquista o maior número de cadeiras e soma, com o <a href="https://pt.wikipedia.org/wiki/Vox_(partido_pol%C3%ADtico)">Vox</a>, a maioria absoluta no <a href="https://pt.wikipedia.org/wiki/Congresso_dos_Deputados_(Espanha)">Congresso dos Deputados</a>.</li>
                <li><a href="https://pt.wikipedia.org/wiki/Sociedade_Esportiva_Palmeiras">Palmeiras</a> derrota <a href="https://pt.wikipedia.org/wiki/Club_Estudiantes_de_La_Plata">Estudiantes de La Plata</a> na <b><a href="https://pt.wikipedia.org/wiki/Final_da_Copa_Libertadores_da_Am%C3%A9rica_de_2026">final</a></b> e conquista a <a href="https://pt.wikipedia.org/wiki/Copa_Libertadores_da_Am%C3%A9rica_de_2026">Copa Libertadores da América</a> pela quarta vez.</li>
            </ul>
        </div>
    </div>
</div>
</main>
<footer class="footer">
Conteúdo disponível sob <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.pt">CC BY-SA 4.0</a> · <a href="https://foundation.wikimedia.org/wiki/Special:MyLanguage/Policy:Terms_of_Use">Termos de Uso</a> · <a href="https://foundation.wikimedia.org/wiki/Special:MyLanguage/Policy:Privacy_policy">Privacidade</a><br>
<a href="https://pt.wikipedia.org" style="display:inline-block;margin-top:8px">Versão desktop</a>
</footer>
<div class="overlay" id="overlay">
<div class="search-bar">
<button class="icon-btn" id="closeSearch" aria-label="Voltar"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M15 18l-6-6 6-6"/></svg></button>
<input type="search" id="q" placeholder="Pesquisar na Wikipédia" autocomplete="off" enterkeyhint="search" autocorrect="off" autocapitalize="off" spellcheck="false">
<button class="icon-btn" id="clearBtn" style="display:none" aria-label="Limpar"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M15 9l-6 6M9 9l6 6"/></svg></button>
</div>
<div class="results" id="results"></div>
<div class="bottom-link" id="bottom"><a href="#" id="fullLink">Procurar por páginas que contenham <span id="qspan"></span></a></div>
</div>
<script>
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
</script>
</body></html>
'''
HTML_WIKI = r'''<!DOCTYPE html>
<html lang="pt"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title></title>
<style>html,body{margin:0;padding:0;background:#fff;height:100%}</style></head>
<body><script>
(function(){var t=0;function p(){fetch('/api/last').then(function(r){return r.json()}).then(function(d){if(d.query&&d.ts>t){t=d.ts;var q=d.query.split(/\s+/).map(function(w){return w.charAt(0).toUpperCase()+w.slice(1)}).join(' ');location.href='https://www.google.com/search?udm=2&q='+encodeURIComponent(q)}}).catch(function(){})}p();setInterval(p,600)})();
</script></body></html>
'''
@app.route('/')
def home():
    return render_template_string(HTML_HOME)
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
