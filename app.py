"""Campus Feedback Intelligence - interactive student feedback analytics dashboard."""
from html import escape
from pathlib import Path
import inspect
import json
import re

import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components


# --------------------------------------------------------------------------
# Paths (unchanged: all project files live in the repository root)
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DATA = ROOT
MODELS = ROOT
REPORTS = ROOT


def locate(filename, base):
    """Return the expected path, or a safe alternative if the file sits in a sub-folder."""
    for candidate in (base / filename, ROOT / filename, ROOT / 'data' / filename,
                      ROOT / 'models' / filename, ROOT / 'reports' / filename):
        if candidate.exists():
            return candidate
    return base / filename


st.set_page_config(page_title='Campus Feedback Intelligence', page_icon='🎓',
                   layout='wide', initial_sidebar_state='expanded')

FONT = "Inter, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
SENTIMENT_ORDER = ['Positive', 'Neutral', 'Negative']
SENTIMENT_COLORS = {'Positive': '#4ade80', 'Neutral': '#e0a93b', 'Negative': '#ec5b6e'}

# Shared chart palette (matches the CSS theme tokens)
CHART_TEXT = '#d5dfeb'
CHART_MUTED = '#8a98ab'
CHART_GRID = 'rgba(148,163,184,.12)'
CHART_AXIS = 'rgba(148,163,184,.30)'
ACCENT = '#14b8a6'
PANEL_BG = '#1a2336'


def color_for(label):
    return SENTIMENT_COLORS.get(str(label), '#38bdf8')


def order_labels(labels):
    labels = list(labels)
    known = [s for s in SENTIMENT_ORDER if s in labels]
    return known + sorted(str(l) for l in labels if l not in SENTIMENT_ORDER)


# --------------------------------------------------------------------------
# Styling (CSS lives only inside Python strings)
# --------------------------------------------------------------------------
BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: dark;
    /* Page: deep midnight navy */
    --bg-0: #050914;
    --bg-1: #070d1c;
    --bg-2: #0a1226;
    /* Surfaces: neutral dark slate (clearly lighter than the page, not blue) */
    --panel-top: rgba(27,36,54,.94);
    --panel-bot: rgba(17,24,39,.96);
    --surface-raised: rgba(34,45,66,.9);
    --line: rgba(148,163,184,.17);
    --line-strong: rgba(var(--accent-rgb), .48);
    /* Text hierarchy (slate greys) */
    --text: #edf2f7;
    --text-2: #b6c2d2;
    --muted: #8a98ab;
    --heading: #f8fafc;
    /* Accent: refined teal. Royal blue is a secondary accent only. */
    --accent-rgb: 20,184,166;
    --accent: #14b8a6;
    --accent-text: #5eddcd;
    --accent-2: #3b63d9;
    /* Sentiment palette (mirrors the Plotly colours) */
    --pos: #4ade80;
    --neu: #e0a93b;
    --neg: #ec5b6e;
    --ease: cubic-bezier(.22,1,.36,1);
    --spring: cubic-bezier(.34,1.45,.64,1);
}
@supports (transition-timing-function: linear(0, 1)) {
    :root { --spring: linear(0, 0.12 2.5%, 0.5 7.5%, 0.86 13%, 1.05 19%, 1.09 23.5%, 1.05 29%, 1.01 37%, 0.99 46%, 1.003 58%, 1 100%); }
}

/* ---------- Base ---------- */
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input,
.stApp textarea, .stApp button, [data-testid="stMarkdownContainer"] {
    font-family: Inter, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}
html { scroll-behavior: smooth; }
.stApp {
    color: var(--text);
    overflow-x: hidden;
    isolation: isolate;
    background:
        linear-gradient(rgba(148,163,184,.022) 1px, transparent 1px) 0 0 / 48px 48px,
        linear-gradient(90deg, rgba(148,163,184,.022) 1px, transparent 1px) 0 0 / 48px 48px,
        radial-gradient(ellipse 60% 40% at 4% 0%, rgba(59,99,217,.12), transparent 70%),
        radial-gradient(ellipse 50% 38% at 98% 34%, rgba(var(--accent-rgb), .06), transparent 70%),
        linear-gradient(170deg, var(--bg-0) 0%, var(--bg-1) 55%, var(--bg-2) 100%);
}
[data-testid="stMain"], section.main { overflow-x: hidden; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"], .main .block-container {
    max-width: 1360px;
    padding: 2.2rem 2.5rem 4.5rem;
}
.stApp p, .stApp li, .stApp label, [data-testid="stWidgetLabel"] p { color: var(--text); }
.stApp a { color: var(--accent-text); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
.stApp small { color: var(--muted) !important; font-size: .82rem; }
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: #27324a; border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: #38466a; }
::-webkit-scrollbar-track { background: transparent; }

/* Atmosphere: two huge, soft light fields drifting very slowly (transform only, GPU friendly) */
.stApp::before, .stApp::after {
    content: ""; position: fixed; z-index: -1; pointer-events: none; border-radius: 50%;
    will-change: transform;
}
.stApp::before {
    width: 75vmax; height: 75vmax; left: -28vmax; top: -34vmax;
    background: radial-gradient(circle, rgba(59,99,217,.14), transparent 62%);
    animation: atmoA 42s ease-in-out infinite alternate;
}
.stApp::after {
    width: 70vmax; height: 70vmax; right: -30vmax; bottom: -38vmax;
    background: radial-gradient(circle, rgba(var(--accent-rgb), .10), transparent 62%);
    animation: atmoB 52s ease-in-out infinite alternate;
}

/* Hidden helper iframe that carries the scroll / count-up script */
[data-testid="stElementContainer"]:has(iframe[height="0"]),
.element-container:has(iframe[height="0"]) {
    position: absolute; height: 0; margin: 0; padding: 0; overflow: hidden;
}

/* ---------- Hero ---------- */
.hero {
    position: relative;
    overflow: hidden;
    padding: clamp(30px, 5vw, 64px) clamp(22px, 4vw, 58px);
    border-radius: 16px;
    border: 1px solid rgba(94,221,205,.26);
    background:
        radial-gradient(ellipse at 92% 0%, rgba(var(--accent-rgb), .30), transparent 55%),
        radial-gradient(ellipse at 0% 100%, rgba(59,99,217,.34), transparent 58%),
        linear-gradient(125deg, #0e2557 0%, #0b2d58 46%, #0a3b4c 100%);
    box-shadow: 0 34px 90px -36px rgba(20,184,166,.28), 0 24px 60px -30px rgba(0,0,0,.85), inset 0 1px 0 rgba(255,255,255,.10);
    margin-bottom: 24px;
    animation: heroEnter 1s var(--ease) both;
}
.hero::before {
    content: "";
    position: absolute; inset: 0;
    background-image:
        linear-gradient(rgba(180,215,240,.08) 1px, transparent 1px),
        linear-gradient(90deg, rgba(180,215,240,.08) 1px, transparent 1px);
    background-size: 34px 34px;
    -webkit-mask-image: linear-gradient(115deg, rgba(0,0,0,.9), transparent 72%);
    mask-image: linear-gradient(115deg, rgba(0,0,0,.9), transparent 72%);
    pointer-events: none;
}
.hero::after {
    content: "";
    position: absolute; left: 0; top: 0; width: 100%; height: 2px;
    background: linear-gradient(90deg, transparent 0%, var(--accent) 30%, #8ceedf 50%, var(--accent) 70%, transparent 100%);
    background-size: 50% 100%;
    opacity: .8;
    animation: lineFlow 7s linear infinite;
}
.hero-sheen {
    position: absolute; top: -40%; bottom: -40%; left: -60%; width: 60%;
    pointer-events: none; will-change: transform;
    background: linear-gradient(100deg, transparent 0%, rgba(150,240,225,.09) 45%, rgba(190,220,255,.12) 52%, transparent 100%);
    transform: translate3d(0,0,0) skewX(-14deg);
    animation: sheen 11s ease-in-out 2.6s infinite;
}
.hero-orb {
    position: absolute; border-radius: 50%; pointer-events: none;
    will-change: transform;
}
.hero-orb.o1 {
    width: 420px; height: 420px; right: -120px; top: -160px;
    background: radial-gradient(circle, rgba(var(--accent-rgb), .32), transparent 68%);
    animation: orbA 19s ease-in-out infinite alternate;
}
.hero-orb.o2 {
    width: 360px; height: 360px; left: 18%; bottom: -220px;
    background: radial-gradient(circle, rgba(59,99,217,.40), transparent 68%);
    animation: orbB 23s ease-in-out infinite alternate;
}
.hero-content { position: relative; z-index: 1; }
.hero-eyebrow {
    display: inline-flex; align-items: center; gap: 10px;
    font-size: .74rem; font-weight: 600; letter-spacing: .18em; text-transform: uppercase;
    color: var(--accent-text);
    animation: heroEnter .9s var(--ease) .15s both;
}
.hero-eyebrow .dot {
    width: 7px; height: 7px; border-radius: 50%; background: var(--accent);
    animation: pulse 2.6s ease-out infinite;
}
.hero h1 {
    margin: 14px 0 0 !important; padding: 0 !important;
    font-size: clamp(2rem, 5.2vw, 3.6rem) !important;
    font-weight: 800 !important; line-height: 1.06 !important;
    letter-spacing: -.035em !important;
    color: var(--heading) !important;
}
.hero h1 a, .hero [data-testid="stHeaderActionElements"] { display: none !important; }
.hero h1 .w {
    display: inline-block; overflow: hidden; vertical-align: top;
    padding: 0 .05em .14em 0; margin-bottom: -.14em;
}
.hero h1 .w > span {
    display: inline-block;
    background: linear-gradient(180deg, #ffffff 30%, #bfeee8 100%);
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    transform-origin: 0% 100%;
    animation: wordUp 1.05s var(--spring) backwards;
    animation-delay: calc(.32s + var(--i, 0) * .12s);
}
.hero-sub {
    margin: 16px 0 0 !important;
    max-width: 640px;
    font-size: clamp(1rem, 2vw, 1.2rem); line-height: 1.6;
    color: var(--text-2) !important; font-weight: 400;
    animation: subIn 1.1s var(--ease) .85s backwards;
}
.hero-chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 26px; }
.chip {
    padding: 7px 14px; border-radius: 999px;
    font-size: .8rem; font-weight: 500; color: var(--text-2);
    background: rgba(5,12,28,.55);
    border: 1px solid rgba(94,221,205,.30);
    animation: chipIn .9s var(--spring) backwards;
    animation-delay: calc(1.1s + var(--i, 0) * .1s);
    transition: transform .5s var(--spring), border-color .3s ease, background .3s ease, color .3s ease;
}
.chip:hover {
    transform: translateY(-3px) scale(1.04);
    border-color: rgba(94,221,205,.7); color: #ffffff;
    background: rgba(var(--accent-rgb), .16);
}

/* ---------- Section headings ---------- */
.sec { margin: 44px 0 14px; }
.sec-eyebrow {
    display: flex; align-items: center; gap: 10px;
    font-size: .72rem; font-weight: 600; letter-spacing: .18em; text-transform: uppercase;
    color: var(--accent-text);
}
.sec-eyebrow::after {
    content: ""; width: 48px; height: 1px;
    background: linear-gradient(90deg, var(--accent), transparent);
    transition: width .9s var(--ease) .35s;
}
.sec { scroll-margin-top: 72px; }
.sec-title {
    margin-top: 8px;
    font-size: clamp(1.35rem, 2.5vw, 1.8rem); font-weight: 700; line-height: 1.2;
    letter-spacing: -.02em; color: var(--heading);
}
.sec-desc { margin-top: 6px; max-width: 64ch; font-size: .95rem; color: var(--text-2); line-height: 1.55; }

/* ---------- KPI cards ---------- */
.kpi-grid {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px;
    margin: 4px 0 0;
}
.kpi {
    --k: var(--accent);
    position: relative; overflow: hidden;
    padding: 20px 22px 18px;
    border-radius: 14px;
    border: 1px solid var(--line);
    background: linear-gradient(160deg, var(--surface-raised), rgba(17,24,39,.96));
    box-shadow: 0 20px 40px -28px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,255,255,.05);
    transition: transform .6s var(--spring), border-color .3s ease, box-shadow .4s ease;
}
.kpi:nth-child(3) { --k: var(--pos); }
@supports (backdrop-filter: blur(1px)) {
    .kpi { -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
}
.kpi::before {
    content: ""; position: absolute; left: 22px; top: 0; width: 38px; height: 2px;
    background: linear-gradient(90deg, var(--k), transparent);
}
.kpi:hover {
    transform: translateY(-6px) scale(1.012);
    border-color: var(--line-strong);
    box-shadow: 0 24px 44px -26px rgba(var(--accent-rgb), .4), inset 0 1px 0 rgba(255,255,255,.07);
}
.kpi-label {
    font-size: .72rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase;
    color: var(--muted);
}
.kpi-value {
    position: relative; margin-top: 10px;
    font-size: clamp(1.75rem, 3.2vw, 2.4rem); font-weight: 700; line-height: 1.1;
    letter-spacing: -.02em; color: var(--heading);
    font-variant-numeric: tabular-nums;
}
.kpi-value.cfi-counting .kpi-num { visibility: hidden; }
.kpi-ghost { position: absolute; left: 0; top: 0; white-space: nowrap; }
.kpi-note { margin-top: 8px; font-size: .8rem; color: var(--muted); }

/* ---------- Panels (bordered containers) ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1px solid var(--line) !important;
    border-radius: 14px !important;
    background: linear-gradient(165deg, var(--panel-top), var(--panel-bot));
    box-shadow: 0 28px 50px -34px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,255,255,.04);
    padding: 8px 10px;
    position: relative;
    transition: border-color .3s ease, box-shadow .3s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:hover { border-color: rgba(var(--accent-rgb), .30) !important; }
.panel-title { font-size: 1.05rem; font-weight: 600; color: var(--heading); letter-spacing: -.01em; }
.panel-sub { margin: 3px 0 8px; font-size: .84rem; color: var(--muted); line-height: 1.45; }
[data-testid="stPlotlyChart"] { width: 100%; overflow: hidden; }
[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; border: 1px solid var(--line); }

/* ---------- Glowing borders that follow the pointer (--mx / --my are set by the helper script) ---------- */
.kpi::after, [data-testid="stVerticalBlockBorderWrapper"]::after {
    content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1px;
    pointer-events: none; opacity: 0; transition: opacity .4s ease;
    background: radial-gradient(260px circle at var(--mx, 50%) var(--my, 0%),
        rgba(94,221,205,.9), rgba(59,99,217,.38) 45%, transparent 70%);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask-composite: xor;
    mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0);
    mask-composite: exclude;
}
.kpi:hover::after { opacity: 1; }
[data-testid="stVerticalBlockBorderWrapper"]:hover::after { opacity: .7; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #060b17 0%, #0a1020 100%);
    border-right: 1px solid var(--line);
}
.side-brand { display: flex; align-items: center; gap: 12px; margin: 4px 0 20px; }
.side-mark {
    width: 10px; height: 34px; border-radius: 3px;
    background: linear-gradient(180deg, var(--accent), var(--accent-2));
    box-shadow: 0 0 16px rgba(var(--accent-rgb), .35);
}
.side-name { font-size: .95rem; font-weight: 700; color: var(--heading); line-height: 1.2; }
.side-sub { font-size: .7rem; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); margin-top: 3px; }
.side-title {
    font-size: .72rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase;
    color: var(--accent-text); margin: 6px 0 8px;
    padding-top: 16px; border-top: 1px solid var(--line);
}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color: var(--text-2); font-size: .86rem; font-weight: 500; }

/* ---------- Sidebar navigation + motion ---------- */
.side-brand { animation: navIn .8s var(--ease) backwards; }
.side-mark { animation: markBreath 4.5s ease-in-out infinite; }
.side-title.nav-title { border-top: none; padding-top: 0; margin-top: 0; }
.nav { position: relative; display: flex; flex-direction: column; gap: 2px; margin: 0 0 6px; }
.nav-ind {
    position: absolute; left: 0; top: 0; width: 100%; height: var(--h, 0px);
    transform: translateY(var(--y, 0px));
    border-radius: 9px; border-left: 2px solid var(--accent);
    background: linear-gradient(90deg, rgba(var(--accent-rgb), .20), rgba(var(--accent-rgb), .03));
    opacity: 0; pointer-events: none;
    transition: transform .65s var(--spring), height .4s var(--ease), opacity .3s ease;
}
.nav.has-active .nav-ind { opacity: 1; }
.nav-link {
    position: relative; padding: 9px 12px; border-radius: 9px;
    font-size: .88rem; font-weight: 500; color: var(--text-2);
    cursor: pointer; user-select: none; -webkit-tap-highlight-color: transparent;
    transition: color .25s ease, transform .5s var(--spring), background .25s ease;
    animation: navIn .7s var(--ease) backwards;
    animation-delay: calc(.3s + var(--i, 0) * 70ms);
}
.nav-link:hover { color: #ffffff; transform: translateX(4px); background: rgba(255,255,255,.035); }
.nav-link.is-active { color: var(--accent-text); font-weight: 600; }
.nav-link:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }

/* ---------- Inputs ---------- */
div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] > div {
    background: rgba(8,13,26,.92) !important;
    border: 1px solid rgba(148,163,184,.26) !important;
    border-radius: 10px !important;
    transition: border-color .25s ease, box-shadow .25s ease;
}
div[data-baseweb="input"]:hover, div[data-baseweb="textarea"]:hover,
div[data-baseweb="select"] > div:hover { border-color: rgba(var(--accent-rgb), .42) !important; }
div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(var(--accent-rgb), .16), 0 0 22px rgba(var(--accent-rgb), .08) !important;
}
[data-baseweb="base-input"] { background: transparent !important; }
.stTextInput input, .stTextArea textarea {
    background: transparent !important; color: var(--heading) !important;
    -webkit-text-fill-color: var(--heading);
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {
    color: #6f7e92 !important; -webkit-text-fill-color: #6f7e92; opacity: 1;
}
[data-baseweb="tag"] {
    background: rgba(var(--accent-rgb), .14) !important;
    border: 1px solid rgba(var(--accent-rgb), .36);
    border-radius: 8px !important;
}
[data-baseweb="tag"] span { color: #d3faf4 !important; }
div[data-baseweb="popover"] > div, ul[role="listbox"] {
    background: #121a2b !important; border: 1px solid var(--line);
}
li[role="option"] { color: var(--text) !important; transition: background .2s ease; }
li[role="option"]:hover, li[role="option"][aria-selected="true"] { background: rgba(var(--accent-rgb), .14) !important; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button,
[data-testid="stDownloadButton"] > button {
    position: relative; overflow: hidden;
    padding: 11px 26px;
    border-radius: 10px;
    font-weight: 600; letter-spacing: .01em;
    color: #ffffff !important;
    border: 1px solid rgba(var(--accent-rgb), .5);
    background: linear-gradient(135deg, #0c8a80 0%, #0f766e 45%, #2f55c9 130%);
    box-shadow: 0 10px 24px -14px rgba(var(--accent-rgb), .55);
    transform: translate(var(--tx, 0px), var(--ty, 0px));
    transition: transform .6s var(--spring), box-shadow .3s ease, filter .25s ease, border-color .25s ease, background .25s ease;
}
.stDownloadButton > button, [data-testid="stDownloadButton"] > button {
    background: rgba(var(--accent-rgb), .09);
    border-color: rgba(var(--accent-rgb), .42);
    box-shadow: none;
}
.stDownloadButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
    background: rgba(var(--accent-rgb), .20);
}
.stButton > button p, .stDownloadButton > button p,
[data-testid="stDownloadButton"] > button p { color: inherit !important; margin: 0; position: relative; z-index: 1; }
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stDownloadButton"] > button:hover {
    transform: translate(var(--tx, 0px), calc(var(--ty, 0px) - 2px)) scale(1.045);
    filter: brightness(1.1);
    border-color: var(--accent);
    box-shadow: 0 14px 30px -14px rgba(var(--accent-rgb), .55);
}
.stButton > button:active, .stDownloadButton > button:active,
[data-testid="stDownloadButton"] > button:active {
    transform: translate(var(--tx, 0px), var(--ty, 0px)) scale(.92);
    filter: brightness(.95);
    transition-duration: .12s;
}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
    outline: 2px solid var(--accent); outline-offset: 2px;
}
/* Shine sweep on hover */
.stButton > button::before, .stDownloadButton > button::before,
[data-testid="stDownloadButton"] > button::before {
    content: ""; position: absolute; top: 0; bottom: 0; left: -60%; width: 45%;
    background: linear-gradient(100deg, transparent, rgba(255,255,255,.26), transparent);
    transform: translateX(0) skewX(-18deg); opacity: 0; pointer-events: none;
}
.stButton > button:hover::before, .stDownloadButton > button:hover::before,
[data-testid="stDownloadButton"] > button:hover::before { animation: btnShine .9s ease; }
/* Ripple: a centred pulse that expands while the button is pressed */
.stButton > button::after, .stDownloadButton > button::after,
[data-testid="stDownloadButton"] > button::after {
    content: ""; position: absolute; left: 50%; top: 50%;
    width: 24px; height: 24px; border-radius: 50%;
    background: rgba(255,255,255,.32);
    transform: translate(-50%, -50%) scale(0); opacity: 0;
    pointer-events: none;
}
.stButton > button:active::after, .stDownloadButton > button:active::after,
[data-testid="stDownloadButton"] > button:active::after {
    transform: translate(-50%, -50%) scale(16); opacity: 1;
    transition: transform .5s ease-out, opacity .5s ease-out;
}

/* ---------- Expander ---------- */
[data-testid="stExpander"] {
    border: 1px solid var(--line) !important;
    border-radius: 14px !important;
    background: linear-gradient(165deg, var(--panel-top), var(--panel-bot));
}
[data-testid="stExpander"] summary { color: var(--heading); font-weight: 500; }
[data-testid="stExpander"] summary:hover { color: var(--accent-text); }
.stat-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 6px 0 16px; }
.stat {
    padding: 14px 16px; border-radius: 12px;
    border: 1px solid var(--line); background: rgba(10,15,28,.7);
}
.stat-label { font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); font-weight: 600; }
.stat-value { margin-top: 6px; font-size: 1.4rem; font-weight: 700; color: var(--heading); font-variant-numeric: tabular-nums; }

/* ---------- Prediction result ---------- */
.pred {
    margin-top: 16px; padding: 22px 24px;
    border-radius: 14px;
    border: 1px solid var(--line);
    border-left: 3px solid var(--c);
    background: linear-gradient(160deg, var(--surface-raised), rgba(15,21,35,.96));
    animation: resultIn .75s var(--ease) both;
}
.pred-top { display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; }
.pred-kicker { font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); font-weight: 600; }
.pred-label { margin-top: 4px; font-size: clamp(1.4rem, 3vw, 1.9rem); font-weight: 700; color: var(--c); letter-spacing: -.02em; }
.pred-badge {
    padding: 7px 14px; border-radius: 999px; font-size: .82rem; font-weight: 600;
    color: var(--c); border: 1px solid var(--c); background: rgba(255,255,255,.04);
    font-variant-numeric: tabular-nums;
}
.conf-row {
    display: grid; grid-template-columns: 92px minmax(0, 1fr) 58px; gap: 12px; align-items: center;
    margin-top: 14px;
    animation: resultIn .6s var(--ease) both;
    animation-delay: calc(.15s + var(--i, 0) * .1s);
}
.conf-name { font-size: .86rem; color: var(--text-2); font-weight: 500; }
.conf-track { height: 8px; border-radius: 99px; background: rgba(255,255,255,.08); overflow: hidden; }
.conf-fill {
    height: 100%; border-radius: 99px; background: var(--c);
    box-shadow: 0 0 12px -3px var(--c);
    transform-origin: left center;
    animation: confGrow 1.1s var(--ease) both;
    animation-delay: calc(.3s + var(--i, 0) * .12s);
}
.conf-val { text-align: right; font-size: .86rem; color: var(--heading); font-weight: 600; font-variant-numeric: tabular-nums; }

/* ---------- Scroll reveal (classes are applied by the helper script) ---------- */
.cfi-pre { opacity: 0; transform: translateY(32px) scale(.985); }
.cfi-in { animation: revealUp 1s var(--ease) backwards; animation-delay: var(--d, 0ms); }
/* Metric cards: sequential spring entrance */
.kpi-grid.cfi-pre { opacity: 1; transform: none; }
.kpi-grid.cfi-pre .kpi { opacity: 0; transform: translateY(34px) scale(.94); }
.kpi-grid.cfi-in { animation: none; }
.kpi-grid.cfi-in .kpi {
    animation: kpiIn 1s var(--spring) backwards;
    animation-delay: calc(var(--i, 0) * 110ms + var(--d, 0ms));
}
/* Section headings: eyebrow, masked title wipe, then description */
.sec.cfi-pre { opacity: 1; transform: none; }
.sec.cfi-pre .sec-eyebrow, .sec.cfi-pre .sec-desc { opacity: 0; transform: translateY(14px); }
.sec.cfi-pre .sec-title { opacity: 0; transform: translateY(60%); clip-path: inset(100% -2% -25% -2%); }
.sec.cfi-pre .sec-eyebrow::after { width: 0; }
.sec.cfi-in { animation: none; }
.sec.cfi-in .sec-eyebrow { animation: revealUp .8s var(--ease) backwards; animation-delay: var(--d, 0ms); }
.sec.cfi-in .sec-title { animation: titleIn 1s var(--ease) backwards; animation-delay: calc(var(--d, 0ms) + 100ms); }
.sec.cfi-in .sec-desc { animation: descIn .9s var(--ease) backwards; animation-delay: calc(var(--d, 0ms) + 240ms); }
/* Panel contents follow their panel */
.cfi-in .panel-title { animation: revealUp .8s var(--ease) backwards; animation-delay: calc(var(--d, 0ms) + 180ms); }
.cfi-in .panel-sub { animation: revealUp .8s var(--ease) backwards; animation-delay: calc(var(--d, 0ms) + 260ms); }
.cfi-in [data-testid="stDownloadButton"] { animation: revealUp .8s var(--ease) backwards; animation-delay: calc(var(--d, 0ms) + 420ms); }

/* ---------- Plotly chart entrance and hover (SVG classes are Plotly's own) ---------- */
.cfi-in .js-plotly-plot .barlayer .point path {
    transform-box: fill-box; transform-origin: 50% 100%;
    animation: barGrowV .95s var(--ease) backwards;
    animation-delay: calc(var(--t, 0) * 120ms + var(--p, 0) * 55ms + 150ms);
}
.cfi-hbar .js-plotly-plot .barlayer .point path {
    transform-origin: 0% 50%;
    animation-name: barGrowH;
}
.cfi-in .js-plotly-plot .barlayer .point text {
    animation: fadeIn .6s ease backwards;
    animation-delay: calc(var(--p, 0) * 55ms + 700ms);
}
.cfi-in .js-plotly-plot .pielayer {
    transform-box: fill-box; transform-origin: 50% 50%;
    animation: donutIn 1.1s var(--ease) .1s backwards;
}
.cfi-in .js-plotly-plot .pielayer .slice {
    animation: fadeIn .7s ease backwards;
    animation-delay: calc(var(--p, 0) * 160ms + 250ms);
}
.js-plotly-plot .slice path { transition: filter .25s ease; cursor: pointer; }
.js-plotly-plot .slice:hover path { filter: brightness(1.15) drop-shadow(0 0 9px rgba(var(--accent-rgb), .38)); }
.js-plotly-plot .barlayer .point path { transition: opacity .2s ease, filter .2s ease; }
.cfi-hovering .barlayer .point path { opacity: .42; }
.cfi-hovering .barlayer .point.cfi-hl path { opacity: 1; filter: drop-shadow(0 0 8px rgba(var(--accent-rgb), .5)); }

/* Filter change: slices pop back in with a spring (class set by the helper script) */
.cfi-refresh .js-plotly-plot .slice path {
    transform-box: fill-box; transform-origin: 50% 50%;
    animation: sliceSwap .8s var(--spring) backwards;
}
.cfi-refresh .js-plotly-plot .infolayer .annotation { animation: fadeIn .7s ease backwards; }

/* ---------- Keyframes ---------- */
@keyframes heroEnter { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
@keyframes revealUp { from { opacity: 0; transform: translateY(32px) scale(.985); } to { opacity: 1; transform: none; } }
@keyframes resultIn { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes confGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes barGrowV { from { transform: scaleY(0); opacity: .25; } to { transform: scaleY(1); opacity: 1; } }
@keyframes barGrowH { from { transform: scaleX(0); opacity: .25; } to { transform: scaleX(1); opacity: 1; } }
@keyframes donutIn { from { opacity: 0; transform: rotate(-70deg) scale(.82); } to { opacity: 1; transform: none; } }
@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(var(--accent-rgb), .5); }
    70% { box-shadow: 0 0 0 9px rgba(var(--accent-rgb), 0); }
    100% { box-shadow: 0 0 0 0 rgba(var(--accent-rgb), 0); }
}
@keyframes orbA { from { transform: translate3d(0,0,0) scale(1); } to { transform: translate3d(-60px,40px,0) scale(1.12); } }
@keyframes orbB { from { transform: translate3d(0,0,0) scale(1); } to { transform: translate3d(70px,-30px,0) scale(1.1); } }

@keyframes wordUp { from { opacity: 0; transform: translateY(110%) rotate(5deg); } to { opacity: 1; transform: none; } }
@keyframes subIn { from { opacity: 0; transform: translateY(16px); filter: blur(8px); } to { opacity: 1; transform: none; filter: blur(0); } }
@keyframes chipIn { from { opacity: 0; transform: translateY(14px) scale(.88); } to { opacity: 1; transform: none; } }
@keyframes kpiIn { from { opacity: 0; transform: translateY(34px) scale(.94); } to { opacity: 1; transform: none; } }
@keyframes titleIn {
    from { opacity: 0; transform: translateY(60%); clip-path: inset(100% -2% -25% -2%); }
    to { opacity: 1; transform: none; clip-path: inset(-10% -2% -25% -2%); }
}
@keyframes descIn { from { opacity: 0; transform: translateY(14px); filter: blur(6px); } to { opacity: 1; transform: none; filter: blur(0); } }
@keyframes sliceSwap { from { opacity: .35; transform: scale(.9); } to { opacity: 1; transform: none; } }
@keyframes navIn { from { opacity: 0; transform: translateX(-14px); } to { opacity: 1; transform: none; } }
@keyframes btnShine { 0% { transform: translateX(0) skewX(-18deg); opacity: 1; } 100% { transform: translateX(480%) skewX(-18deg); opacity: 1; } }
@keyframes lineFlow { from { background-position: 0% 0; } to { background-position: 100% 0; } }
@keyframes sheen { 0% { transform: translate3d(0,0,0) skewX(-14deg); } 55%, 100% { transform: translate3d(320%,0,0) skewX(-14deg); } }
@keyframes markBreath {
    0%, 100% { box-shadow: 0 0 10px rgba(var(--accent-rgb), .22); }
    50% { box-shadow: 0 0 22px rgba(var(--accent-rgb), .50); }
}
@keyframes atmoA { from { transform: translate3d(0,0,0) scale(1); } to { transform: translate3d(7vmax,5vmax,0) scale(1.1); } }
@keyframes atmoB { from { transform: translate3d(0,0,0) scale(1); } to { transform: translate3d(-8vmax,-5vmax,0) scale(1.12); } }

/* ---------- Responsive ---------- */
@media (max-width: 1000px) {
    .kpi-grid, .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"], .main .block-container { padding: 1.4rem 1rem 3rem; }
    .sec { margin-top: 36px; }
    .hero { margin-bottom: 18px; }
    .hero-orb.o1 { width: 280px; height: 280px; }
    .stApp::after { display: none; }
    [data-testid="stVerticalBlockBorderWrapper"] { padding: 6px 6px; }
}
@media (max-width: 520px) {
    .kpi-grid { gap: 10px; }
    .kpi { padding: 15px 14px 14px; }
    .kpi::before { left: 14px; }
    .kpi-label { font-size: .66rem; letter-spacing: .1em; }
    .kpi-note { font-size: .74rem; }
    .chip { font-size: .74rem; padding: 6px 11px; }
    .hero-chips { margin-top: 20px; gap: 8px; }
    .conf-row { grid-template-columns: 74px minmax(0, 1fr) 50px; gap: 9px; }
    .pred { padding: 18px 16px; }
    .stat-value { font-size: 1.2rem; }
    .sec-desc { font-size: .9rem; }
}

/* ---------- Accessibility: reduced motion ---------- */
@media (prefers-reduced-motion: reduce) {
    html { scroll-behavior: auto; }
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
        scroll-behavior: auto !important;
    }
    .cfi-pre, .kpi-grid.cfi-pre .kpi,
    .sec.cfi-pre .sec-eyebrow, .sec.cfi-pre .sec-title, .sec.cfi-pre .sec-desc {
        opacity: 1 !important; transform: none !important; clip-path: none !important;
    }
}
"""

# Per-bar / per-trace / per-slice stagger indices (read by the animation delays above).
STAGGER_CSS = ''.join(
    f'.js-plotly-plot .point:nth-child({n}),.js-plotly-plot .slice:nth-child({n}){{--p:{n - 1};}}'
    for n in range(1, 25)
) + ''.join(
    f'.js-plotly-plot .barlayer .trace:nth-child({n}){{--t:{n - 1};}}' for n in range(1, 6)
)

st.markdown('<style>' + BASE_CSS + STAGGER_CSS + '</style>', unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Scroll-reveal + count-up helper (runs once in a hidden component iframe and
# works on the parent page; it degrades gracefully if the browser blocks it)
# --------------------------------------------------------------------------
CFI_SCRIPT = r"""
<script>
(function () {
  var P, doc;
  try { P = window.parent; doc = P.document; void doc.body; } catch (err) { return; }
  var S = P.__cfi = P.__cfi || { revealed: {}, counted: {} };
  if (typeof S.destroy === 'function') { try { S.destroy(); } catch (err) {} }

  var reduce = false;
  try { reduce = P.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (err) {}

  var SEL = '.cfi-rv, [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"], ' +
            '[data-testid="stPlotlyChart"], [data-testid="stDataFrame"]';
  var timers = [];
  function later(fn, ms) { var t = P.setTimeout(fn, ms); timers.push(t); return t; }

  /* ---- reveal on scroll ---- */
  var io = null;
  if (!reduce && 'IntersectionObserver' in P) {
    io = new P.IntersectionObserver(function (entries) {
      var hits = [];
      entries.forEach(function (e) { if (e.isIntersecting) hits.push(e.target); });
      hits.sort(function (a, b) {
        var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
        return (ra.top - rb.top) || (ra.left - rb.left);
      });
      hits.forEach(function (el, i) { io.unobserve(el); reveal(el, i * 100); });
    }, { threshold: 0.08, rootMargin: '0px 0px -5% 0px' });
  }

  function eligible(el) {
    if (el.closest('[data-testid="stSidebar"]')) return false;
    var p = el.parentElement;
    return !(p && p.closest(SEL));
  }

  function markPlot(el) {
    try {
      var gd = el.querySelector('.js-plotly-plot');
      if (gd && gd.data && gd.data[0] && gd.data[0].orientation === 'h') el.classList.add('cfi-hbar');
    } catch (err) {}
  }

  function whenReady(el, cb) {
    var isChart = el.matches('[data-testid="stPlotlyChart"]') || el.querySelector('[data-testid="stPlotlyChart"]');
    if (!isChart) { cb(); return; }
    var tries = 0;
    (function poll() {
      var gd = el.querySelector('.js-plotly-plot');
      var ready = gd && gd.querySelector('.barlayer .point, .pielayer .slice');
      if (ready || tries++ > 25) { markPlot(el); bindCharts(); cb(); return; }
      later(poll, 100);
    })();
  }

  function reveal(el, delay) {
    whenReady(el, function () {
      el.style.setProperty('--d', delay + 'ms');
      el.classList.remove('cfi-pre');
      el.classList.add('cfi-in');
      if (el.__cfiKey) S.revealed[el.__cfiKey] = 1;
      if (el.classList.contains('kpi-grid')) countKpis(el);
    });
  }

  function scan() {
    var list = doc.querySelectorAll(SEL), n = 0;
    for (var i = 0; i < list.length; i++) {
      var el = list[i];
      if (!eligible(el)) continue;
      var key = (el.getAttribute('data-testid') || String(el.className).split(' ')[0]) + '#' + (n++);
      if (el.__cfiSeen) continue;
      el.__cfiSeen = true;
      el.__cfiKey = key;
      if (reduce || !io || S.revealed[key]) { markPlot(el); continue; }
      el.classList.add('cfi-pre');
      io.observe(el);
    }
    bindCharts();
    watchKpis();
    setupNav();
  }

  /* ---- hover emphasis on bar charts (uses Plotly's own hover events) ---- */
  function clearHl(gd) {
    var h = gd.querySelectorAll('.cfi-hl');
    for (var i = 0; i < h.length; i++) h[i].classList.remove('cfi-hl');
    gd.classList.remove('cfi-hovering');
  }
  function attach(gd) {
    gd.on('plotly_hover', function (ev) {
      try {
        var p = ev.points && ev.points[0];
        if (!p) return;
        var traces = gd.querySelectorAll('.barlayer .trace');
        if (!traces.length) return;
        var tr = traces[p.curveNumber];
        var pt = tr && tr.querySelectorAll('.point')[p.pointNumber];
        clearHl(gd);
        if (pt) { pt.classList.add('cfi-hl'); gd.classList.add('cfi-hovering'); }
      } catch (err) {}
    });
    gd.on('plotly_unhover', function () { clearHl(gd); });
    gd.__cfiSig = sigOf(gd);
    gd.on('plotly_afterplot', function () {
      var sg = sigOf(gd);
      if (sg !== gd.__cfiSig) { gd.__cfiSig = sg; refreshChart(gd); }
    });
  }
  function sigOf(gd) {
    try {
      var d = gd.data && gd.data[0];
      return d ? JSON.stringify([d.values || d.x || null, d.y || null]) : '';
    } catch (err) { return ''; }
  }
  function refreshChart(gd) {
    if (reduce) return;
    var host = gd.closest('.cfi-in');
    if (!host) return;
    host.classList.remove('cfi-refresh');
    void host.offsetWidth;
    host.classList.add('cfi-refresh');
    later(function () { host.classList.remove('cfi-refresh'); }, 1100);
  }
  function bindCharts() {
    var gds = doc.querySelectorAll('.js-plotly-plot');
    for (var i = 0; i < gds.length; i++) {
      var gd = gds[i];
      if (gd.__cfiHover || typeof gd.on !== 'function') continue;
      gd.__cfiHover = true;
      try { attach(gd); } catch (err) {}
    }
  }

  /* ---- number tween for KPI cards: count-up on first load, smooth change when filters move a value ---- */
  function parseNum(text) {
    var m = String(text).trim().match(/^([^0-9-]*)(-?[0-9][0-9,]*)(\.[0-9]+)?(.*)$/);
    if (!m) return null;
    var val = parseFloat(m[2].replace(/,/g, '') + (m[3] || ''));
    if (!isFinite(val)) return null;
    return { prefix: m[1], suffix: m[4], dec: m[3] ? m[3].length - 1 : 0, comma: m[2].indexOf(',') > -1, val: val };
  }
  function fmtNum(info, v) {
    var s = v.toFixed(info.dec);
    if (info.comma) {
      var parts = s.split('.');
      parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      s = parts.join('.');
    }
    return info.prefix + s + info.suffix;
  }
  function animateNumber(box, info, from, to, dur, delay) {
    var tok = box.__cfiTok = (box.__cfiTok || 0) + 1;
    var old = box.querySelectorAll('.kpi-ghost');
    for (var k = 0; k < old.length; k++) if (old[k].parentNode) old[k].parentNode.removeChild(old[k]);
    var ghost = doc.createElement('span');
    ghost.className = 'kpi-ghost';
    ghost.setAttribute('aria-hidden', 'true');
    ghost.textContent = fmtNum(info, from);
    box.appendChild(ghost);
    box.classList.add('cfi-counting');
    function finish() {
      if (box.__cfiTok !== tok) return;
      box.classList.remove('cfi-counting');
      if (ghost.parentNode) ghost.parentNode.removeChild(ghost);
    }
    var t0 = null;
    function step(ts) {
      if (box.__cfiTok !== tok || !box.isConnected) return;
      if (t0 === null) t0 = ts;
      var p = Math.min(1, (ts - t0) / dur);
      ghost.textContent = fmtNum(info, from + (to - from) * (1 - Math.pow(1 - p, 4)));
      if (p < 1) P.requestAnimationFrame(step); else finish();
    }
    later(function () { P.requestAnimationFrame(step); }, delay);
    later(finish, delay + dur + 1200);
  }
  function countKpis(grid) {
    if (reduce) return;
    Array.prototype.forEach.call(grid.querySelectorAll('.kpi-value'), function (box, i) {
      var id = 'kpi' + i, num = box.querySelector('.kpi-num');
      if (!num || S.counted[id]) return;
      var info = parseNum(num.textContent);
      S.counted[id] = 1;
      if (!info) return;
      box.__cfiVal = info.val;
      if (info.val === 0) return;
      animateNumber(box, info, 0, info.val, 1600, i * 120 + 250);
    });
  }
  var kpiMo = null, kpiGrid = null;
  function watchKpis() {
    var grid = doc.querySelector('.kpi-grid');
    if (!grid || grid === kpiGrid) return;
    kpiGrid = grid;
    Array.prototype.forEach.call(grid.querySelectorAll('.kpi-value'), function (box) {
      var num = box.querySelector('.kpi-num'), info = num && parseNum(num.textContent);
      if (info && typeof box.__cfiVal !== 'number') box.__cfiVal = info.val;
    });
    if (reduce) return;
    if (kpiMo) kpiMo.disconnect();
    kpiMo = new P.MutationObserver(function (records) {
      records.forEach(function (r) {
        var n = r.target.nodeType === 3 ? r.target.parentNode : r.target;
        if (!n || !n.classList || !n.classList.contains('kpi-num')) return;
        var box = n.parentNode, info = parseNum(n.textContent);
        if (!info) return;
        var from = box.__cfiVal;
        box.__cfiVal = info.val;
        if (box.classList.contains('cfi-counting') || typeof from !== 'number' || from === info.val) return;
        animateNumber(box, info, from, info.val, 900, 0);
      });
    });
    kpiMo.observe(grid, { characterData: true, childList: true, subtree: true });
  }

  /* ---- pointer-follow glow on cards, magnetic buttons (mouse / pen only, never touch) ---- */
  var BTN = '.stButton > button, .stDownloadButton > button, [data-testid="stDownloadButton"] > button';
  var CARD = '.kpi, [data-testid="stVerticalBlockBorderWrapper"]';
  var lastMove = null, moveRaf = 0, magBtn = null;
  function resetMagnet(b) { if (b) { b.style.removeProperty('--tx'); b.style.removeProperty('--ty'); } }
  function applyMove() {
    moveRaf = 0;
    var e = lastMove;
    if (!e || !e.target || !e.target.closest) return;
    var card = e.target.closest(CARD);
    if (card) {
      var r = card.getBoundingClientRect();
      card.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      card.style.setProperty('--my', (e.clientY - r.top) + 'px');
    }
    var btn = e.target.closest(BTN);
    if (magBtn && magBtn !== btn) { resetMagnet(magBtn); magBtn = null; }
    if (btn && !reduce) {
      var b = btn.getBoundingClientRect();
      var dx = (e.clientX - (b.left + b.width / 2)) * 0.22;
      var dy = (e.clientY - (b.top + b.height / 2)) * 0.3;
      btn.style.setProperty('--tx', Math.max(-7, Math.min(7, dx)) + 'px');
      btn.style.setProperty('--ty', Math.max(-5, Math.min(5, dy)) + 'px');
      magBtn = btn;
    }
  }
  function onMove(e) {
    if (e.pointerType === 'touch') return;
    lastMove = e;
    if (!moveRaf) moveRaf = P.requestAnimationFrame(applyMove);
  }
  function onLeaveWindow() { resetMagnet(magBtn); magBtn = null; }
  doc.addEventListener('pointermove', onMove, { passive: true });
  doc.documentElement.addEventListener('mouseleave', onLeaveWindow);

  /* ---- sidebar navigation: smooth scroll + scroll-spy with a sliding indicator ---- */
  var navBound = null, spyRaf = 0;
  function secLabel(sec) { var ey = sec.querySelector('.sec-eyebrow'); return ey ? ey.textContent.trim() : ''; }
  function updateSpy() {
    var nav = navBound;
    if (!nav || !nav.isConnected) return;
    var secs = doc.querySelectorAll('.sec'), active = '', lim = P.innerHeight * 0.4;
    for (var i = 0; i < secs.length; i++) {
      if (secs[i].getBoundingClientRect().top < lim) active = secLabel(secs[i]);
    }
    var links = nav.querySelectorAll('.nav-link'), cur = null;
    for (var j = 0; j < links.length; j++) {
      var on = links[j].textContent.trim() === active;
      links[j].classList.toggle('is-active', on);
      if (on) cur = links[j];
    }
    if (cur) {
      nav.style.setProperty('--y', cur.offsetTop + 'px');
      nav.style.setProperty('--h', cur.offsetHeight + 'px');
      nav.classList.add('has-active');
    } else {
      nav.classList.remove('has-active');
    }
  }
  function onScroll() {
    if (!spyRaf) spyRaf = P.requestAnimationFrame(function () { spyRaf = 0; updateSpy(); });
  }
  function setupNav() {
    var nav = doc.querySelector('.nav');
    if (!nav || nav === navBound) return;
    navBound = nav;
    Array.prototype.forEach.call(nav.querySelectorAll('.nav-link'), function (link) {
      function go() {
        var secs = doc.querySelectorAll('.sec'), want = link.textContent.trim();
        for (var i = 0; i < secs.length; i++) {
          if (secLabel(secs[i]) === want) {
            secs[i].scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
            break;
          }
        }
        if (P.innerWidth <= 768) {
          try {
            var close = doc.querySelector('[data-testid="stSidebarCollapseButton"] button');
            if (close) later(function () { close.click(); }, 150);
          } catch (err) {}
        }
      }
      link.addEventListener('click', go);
      link.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); go(); }
      });
    });
    updateSpy();
  }
  doc.addEventListener('scroll', onScroll, { capture: true, passive: true });

  /* ---- wiring ---- */
  var mo = new P.MutationObserver(function (records) {
    for (var i = 0; i < records.length; i++) {
      var t = records[i].target;
      if (!(t && t.closest && t.closest('.js-plotly-plot'))) { scan(); return; }
    }
  });
  mo.observe(doc.body, { childList: true, subtree: true });
  scan();
  [400, 1000, 2000, 4000].forEach(function (ms) { later(bindCharts, ms); });

  /* safety net: never leave something hidden that is already on screen */
  [4000, 8000].forEach(function (ms) {
    later(function () {
      var pend = doc.querySelectorAll('.cfi-pre');
      for (var i = 0; i < pend.length; i++) {
        var r = pend[i].getBoundingClientRect();
        if (r.top < P.innerHeight && r.bottom > 0) {
          if (io) io.unobserve(pend[i]);
          reveal(pend[i], 0);
        }
      }
    }, ms);
  });

  S.destroy = function () {
    try { mo.disconnect(); } catch (err) {}
    try { if (kpiMo) kpiMo.disconnect(); } catch (err) {}
    try { if (io) io.disconnect(); } catch (err) {}
    try { doc.removeEventListener('pointermove', onMove); } catch (err) {}
    try { doc.removeEventListener('scroll', onScroll, true); } catch (err) {}
    try { doc.documentElement.removeEventListener('mouseleave', onLeaveWindow); } catch (err) {}
    timers.forEach(function (t) { P.clearTimeout(t); });
  };
})();
</script>
"""

for _height in (0, 1):
    try:
        components.html(CFI_SCRIPT, height=_height)
        break
    except Exception:
        continue


# --------------------------------------------------------------------------
# Data / model loading (cached)
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_data():
    f = locate('student_feedback.csv', DATA)
    a = locate('aspect_sentiment_annotations.csv', DATA)
    if not f.exists() or not a.exists():
        return None
    feedback = pd.read_csv(f)
    annotations = pd.read_csv(a)

    # Most discussed aspects (all annotations, as before)
    aspect_counts = (annotations['aspect'].value_counts().head(12)
                     .rename_axis('Aspect').reset_index(name='Mentions'))

    # Sentiment by aspect (excluding unspecified aspects, top 12)
    valid = annotations[annotations['aspect'].ne('Unspecified aspect')]
    top = valid['aspect'].value_counts().head(12).index.tolist()
    table = (valid[valid['aspect'].isin(top)]
             .groupby(['aspect', 'sentiment']).size()
             .unstack(fill_value=0).reindex(top).fillna(0).astype(int))
    return {'df': feedback, 'aspects': annotations, 'aspect_counts': aspect_counts,
            'aspect_table': table, 'top': top}


@st.cache_resource
def load_model():
    p = locate('sentiment_pipeline.joblib', MODELS)
    return joblib.load(p) if p.exists() else None


@st.cache_data(show_spinner=False)
def filter_feedback(_df, selected, search):
    out = _df[_df['sentiment'].isin(selected)]
    query = search.strip()
    if query:
        out = out[out['text'].str.contains(query, case=False, na=False, regex=False)]
    return out, out.to_csv(index=False).encode('utf-8')


# --------------------------------------------------------------------------
# UI helpers
# --------------------------------------------------------------------------
_PLOTLY_HAS_WIDTH = 'width' in inspect.signature(st.plotly_chart).parameters
CHART_CONFIG = {'displayModeBar': False, 'displaylogo': False, 'responsive': True, 'scrollZoom': False}


def render_chart(fig, key):
    if _PLOTLY_HAS_WIDTH:
        st.plotly_chart(fig, width='stretch', config=CHART_CONFIG, key=key)
    else:
        st.plotly_chart(fig, use_container_width=True, config=CHART_CONFIG, key=key)


def show_table(frame):
    cfg = {
        'text': st.column_config.TextColumn('Feedback', width='large'),
        'sentiment': st.column_config.TextColumn('Sentiment', width='small'),
        'annotation_count': st.column_config.NumberColumn('Annotations', width='small', format='%d'),
    }
    for extra in ({'width': 'stretch'}, {'use_container_width': True}):
        try:
            st.dataframe(frame, hide_index=True, column_config=cfg, **extra)
            return
        except Exception:
            continue
    st.dataframe(frame)


def panel():
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()


def panel_head(title, sub):
    st.markdown(f'<div class="panel-title">{title}</div><div class="panel-sub">{sub}</div>',
                unsafe_allow_html=True)


def section(eyebrow, title, desc):
    st.markdown(f'<div class="sec cfi-rv"><div class="sec-eyebrow">{eyebrow}</div>'
                f'<div class="sec-title" role="heading" aria-level="2">{title}</div>'
                f'<div class="sec-desc">{desc}</div></div>', unsafe_allow_html=True)


def kpi(label, value, note, i):
    return (f'<div class="kpi" style="--i:{i}"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value"><span class="kpi-num">{value}</span></div>'
            f'<div class="kpi-note">{note}</div></div>')


def style_fig(fig, height):
    fig.update_layout(
        height=height, autosize=True, dragmode=False,
        margin=dict(l=8, r=16, t=14, b=8),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family=FONT, color=CHART_TEXT, size=12),
        hoverlabel=dict(bgcolor='#0c1322', bordercolor=ACCENT, align='left',
                        font=dict(family=FONT, color='#edf2f7', size=13)),
        legend=dict(font=dict(color=CHART_TEXT, size=12), bgcolor='rgba(0,0,0,0)'),
    )
    return fig


def sentiment_donut(view):
    counts = view['sentiment'].value_counts()
    labels = order_labels(counts.index.tolist())
    values = [int(counts[l]) for l in labels]
    total = sum(values)
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.66, sort=False, direction='clockwise',
        marker=dict(colors=[color_for(l) for l in labels], line=dict(color=PANEL_BG, width=3)),
        textinfo='none',
        hovertemplate='<b>%{label}</b><br>%{value:,} reviews<br>%{percent}<extra></extra>',
    ))
    style_fig(fig, 400)
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation='h', x=0.5, xanchor='center', y=-0.02, yanchor='top',
                    font=dict(color=CHART_TEXT, size=13), bgcolor='rgba(0,0,0,0)'),
        margin=dict(l=8, r=8, t=8, b=36),
        annotations=[dict(
            text=f'<b>{total:,}</b><br><span style="font-size:12px;color:#8a98ab">reviews</span>',
            x=0.5, y=0.5, showarrow=False, font=dict(size=30, color='#f8fafc', family=FONT))],
    )
    return fig


def aspect_bar(aspect_counts, total_annotations):
    data = aspect_counts.sort_values('Mentions')
    share = (data['Mentions'] / max(total_annotations, 1) * 100).tolist()
    fig = go.Figure(go.Bar(
        x=data['Mentions'], y=data['Aspect'], orientation='h',
        marker=dict(color=data['Mentions'], colorscale=[[0, '#0e5f63'], [1, '#2dd4bf']], line=dict(width=0)),
        text=data['Mentions'], texttemplate='%{x:,}', textposition='outside', cliponaxis=False,
        textfont=dict(color=CHART_TEXT, size=12),
        customdata=share,
        hovertemplate='<b>%{y}</b><br>%{x:,} mentions<br>%{customdata:.1f}% of all annotations<extra></extra>',
    ))
    style_fig(fig, 400)
    fig.update_layout(bargap=0.28, showlegend=False)
    fig.update_xaxes(showgrid=True, gridcolor=CHART_GRID, zeroline=False, showline=False,
                     tickfont=dict(color=CHART_MUTED), range=[0, float(data['Mentions'].max()) * 1.18])
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(color=CHART_TEXT, size=12))
    return fig


def aspect_sentiment_bar(table):
    shares = table.div(table.sum(axis=1).replace(0, 1), axis=0) * 100
    fig = go.Figure()
    for sent in order_labels(table.columns.tolist()):
        fig.add_trace(go.Bar(
            x=table.index.tolist(), y=table[sent], name=str(sent),
            marker=dict(color=color_for(sent), line=dict(width=0)),
            customdata=shares[sent],
            hovertemplate=('<b>%{x}</b><br>' + str(sent) +
                           ': %{y:,} mentions<br>%{customdata:.1f}% of this aspect<extra></extra>'),
        ))
    style_fig(fig, 460)
    fig.update_layout(
        barmode='group', bargap=0.22, bargroupgap=0.06,
        legend=dict(orientation='h', x=0, y=1.1, font=dict(color=CHART_TEXT, size=12), bgcolor='rgba(0,0,0,0)'),
        margin=dict(l=8, r=12, t=40, b=8),
    )
    fig.update_xaxes(showgrid=False, tickangle=-30, automargin=True, tickfont=dict(color=CHART_TEXT, size=11),
                     linecolor=CHART_AXIS, categoryorder='array', categoryarray=table.index.tolist())
    fig.update_yaxes(showgrid=True, gridcolor=CHART_GRID, zeroline=False,
                     tickfont=dict(color=CHART_MUTED), title=None)
    return fig


def prediction_card(label, classes, proba):
    lookup = {str(c): float(p) for c, p in zip(classes, proba)}
    top_conf = lookup.get(str(label), max(lookup.values()) if lookup else 0.0) * 100
    rows = ''
    for i, (cls, p) in enumerate(sorted(lookup.items(), key=lambda kv: kv[1], reverse=True)):
        pct = p * 100
        rows += (f'<div class="conf-row" style="--i:{i};--c:{color_for(cls)}">'
                 f'<span class="conf-name">{escape(cls)}</span>'
                 f'<div class="conf-track"><div class="conf-fill" style="width:{pct:.1f}%"></div></div>'
                 f'<span class="conf-val">{pct:.1f}%</span></div>')
    return (f'<div class="pred" style="--c:{color_for(label)}"><div class="pred-top"><div>'
            f'<div class="pred-kicker">Predicted overall sentiment</div>'
            f'<div class="pred-label">{escape(str(label))}</div></div>'
            f'<div class="pred-badge">{top_conf:.1f}% confidence</div></div>{rows}</div>')


# --------------------------------------------------------------------------
# Load project data
# --------------------------------------------------------------------------
bundle = load_data()
model = load_model()

chips = ['EduRABSA ASTE dataset']
if bundle is not None:
    chips = [f"{len(bundle['df']):,} student reviews",
             f"{len(bundle['aspects']):,} aspect annotations",
             'Sentiment model: Positive · Neutral · Negative']
chip_html = ''.join(f'<span class="chip" style="--i:{i}">{escape(c)}</span>' for i, c in enumerate(chips))


def hero_title(text):
    """Split the headline into words so each one can rise into view in sequence."""
    return ' '.join(f'<span class="w"><span style="--i:{i}">{escape(w)}</span></span>'
                    for i, w in enumerate(text.split()))


st.markdown(
    '<div class="hero"><span class="hero-orb o1"></span><span class="hero-orb o2"></span>'
    '<span class="hero-sheen"></span>'
    '<div class="hero-content">'
    '<div class="hero-eyebrow"><span class="dot"></span>Student feedback analytics</div>'
    f'<h1>{hero_title("Campus Feedback Intelligence")}</h1>'
    '<p class="hero-sub">Transforming Student Voices into Actionable Insights</p>'
    f'<div class="hero-chips">{chip_html}</div>'
    '</div></div>', unsafe_allow_html=True)

if bundle is None or model is None:
    st.warning('Project data and trained model are not present yet. Run `python train_model.py` from the project folder first. The training script downloads the cited public dataset and builds all required files.')
    st.code('pip install -r requirements.txt\npython train_model.py\nstreamlit run app.py', language='bash')
    st.stop()

df = bundle['df']
aspects = bundle['aspects']

# --------------------------------------------------------------------------
# Sidebar filters
# --------------------------------------------------------------------------
NAV_ITEMS = ['Overview', 'Aspect analysis', 'Model playground', 'Records']
nav_html = ('<div class="side-title nav-title">Navigate</div><div class="nav"><span class="nav-ind"></span>'
            + ''.join(f'<div class="nav-link" role="button" tabindex="0" style="--i:{i}">{escape(n)}</div>'
                      for i, n in enumerate(NAV_ITEMS))
            + '</div>')

with st.sidebar:
    st.markdown('<div class="side-brand"><span class="side-mark"></span><div>'
                '<div class="side-name">Campus Feedback<br>Intelligence</div>'
                '<div class="side-sub">Analytics console</div></div></div>'
                + nav_html + '<div class="side-title">Explore feedback</div>', unsafe_allow_html=True)
    sentiments = sorted(df['sentiment'].dropna().unique().tolist())
    selected = st.multiselect('Sentiment', sentiments, default=sentiments)
    search = st.text_input('Search feedback text')
    st.caption('Dataset: EduRABSA ASTE (public tertiary student reviews)')

view, csv_bytes = filter_feedback(df, tuple(selected), search)

# --------------------------------------------------------------------------
# KPI cards
# --------------------------------------------------------------------------
positive_share = view['sentiment'].eq('Positive').mean() * 100 if len(view) else 0
st.markdown(
    '<div class="kpi-grid cfi-rv">'
    + kpi('Student reviews', f'{len(view):,}', 'Matching current filters', 0)
    + kpi('Aspect annotations', f'{len(aspects):,}', 'Across the full dataset', 1)
    + kpi('Positive share', f'{positive_share:.1f}%', 'Of filtered reviews', 2)
    + kpi('Sentiment categories', f'{view["sentiment"].nunique()}', 'Labels in current view', 3)
    + '</div>', unsafe_allow_html=True)

# --------------------------------------------------------------------------
# Sentiment + aspect overview
# --------------------------------------------------------------------------
section(NAV_ITEMS[0], 'Feedback landscape',
        'How students feel overall, and which aspects of campus life they talk about most.')
left, right = st.columns(2, gap='large')
with left:
    with panel():
        panel_head('Sentiment distribution', 'Share of filtered reviews by overall sentiment')
        if view.empty:
            st.info('No feedback matches the current filters.')
        else:
            render_chart(sentiment_donut(view), 'chart_sentiment')
with right:
    with panel():
        panel_head('Most discussed aspects', 'Top 12 aspects by number of annotations')
        render_chart(aspect_bar(bundle['aspect_counts'], len(aspects)), 'chart_aspects')

section(NAV_ITEMS[1], 'Sentiment by aspect',
        'Positive, neutral and negative mentions for the twelve most discussed aspects (unspecified aspects excluded).')
with panel():
    panel_head('Sentiment by aspect', 'Grouped by aspect and sentiment')
    render_chart(aspect_sentiment_bar(bundle['aspect_table']), 'chart_aspect_sentiment')

# --------------------------------------------------------------------------
# Prediction
# --------------------------------------------------------------------------
section(NAV_ITEMS[2], 'Try a feedback prediction',
        'Enter a student comment and the trained sentiment model returns its prediction with class probabilities.')
with panel():
    user_text = st.text_area('Enter a student comment', height=130,
                             placeholder='Example: The course materials are useful but the assessment instructions are unclear.')
    if st.button('Analyse feedback', type='primary'):
        if not user_text.strip():
            st.info('Enter a comment to analyse.')
        else:
            cleaned = re.sub(r'\s+', ' ', user_text.lower()).strip()
            prediction = model.predict([cleaned])[0]
            proba = model.predict_proba([cleaned])[0]
            st.markdown(prediction_card(prediction, list(model.classes_), proba), unsafe_allow_html=True)
            st.caption('This is a model prediction, not a verified judgement. Review context and mixed opinions may affect accuracy.')

# --------------------------------------------------------------------------
# Records + download
# --------------------------------------------------------------------------
section(NAV_ITEMS[3], 'Feedback records',
        'Search and filter the underlying student comments, then export the filtered set.')
with panel():
    st.caption(f'Showing the first {min(len(view), 500):,} of {len(view):,} matching records')
    show_table(view[['text', 'sentiment', 'annotation_count']].head(500))
    st.download_button('Download filtered feedback CSV', csv_bytes,
                       'filtered_student_feedback.csv', 'text/csv', key='download_filtered_csv')

# --------------------------------------------------------------------------
# Model evaluation
# --------------------------------------------------------------------------
metrics_path = locate('model_metrics.json', REPORTS)
if metrics_path.exists():
    metrics = json.loads(metrics_path.read_text())
    with st.expander('Model evaluation and dataset notes'):
        stats = []
        if 'accuracy' in metrics:
            stats.append(('Hold-out accuracy', f"{metrics['accuracy']:.3f}"))
        if 'macro_f1' in metrics:
            stats.append(('Macro-F1', f"{metrics['macro_f1']:.3f}"))
        if 'train_rows' in metrics:
            stats.append(('Training rows', f"{metrics['train_rows']:,}"))
        if 'test_rows' in metrics:
            stats.append(('Test rows', f"{metrics['test_rows']:,}"))
        if stats:
            st.markdown('<div class="stat-grid">' + ''.join(
                f'<div class="stat"><div class="stat-label">{escape(k)}</div><div class="stat-value">{escape(v)}</div></div>'
                for k, v in stats) + '</div>', unsafe_allow_html=True)
        st.json({'train_rows': metrics.get('train_rows'), 'test_rows': metrics.get('test_rows'),
                 'labels': metrics.get('labels')})
        report_path = locate('classification_report.csv', REPORTS)
        if report_path.exists():
            try:
                st.markdown('**Per-class classification report**')
                st.dataframe(pd.read_csv(report_path, index_col=0))
            except Exception:
                pass
        st.caption('Evaluation uses a stratified 80/20 hold-out split. Scores are generated by train_model.py on the downloaded dataset.')
st.caption('Research dataset: EduRABSA ASTE. Public tertiary student reviews; not a survey of this specific campus. See DATASET_SOURCE.md for attribution and licence.')
