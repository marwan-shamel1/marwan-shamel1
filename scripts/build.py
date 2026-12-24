#!/usr/bin/env python3
"""Render every SVG on github.com/marwan-shamel1 from data/stats.json.

Motion is SMIL, because GitHub serves these through its image proxy into an
<img> tag where scripts and external files are blocked but SMIL still runs.

Run:  python3 scripts/build.py
Data: python3 scripts/fetch_stats.py   (the workflow does this first)
"""
import json, os, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from icons import ICONS  # noqa: E402

D = json.load(open(os.path.join(ROOT, "data", "stats.json")))
for d in ("projects", "titles"):
    os.makedirs(os.path.join(ASSETS, d), exist_ok=True)

REPOS = D["repos_public"]
COMMITS = D["commits_authored"]
STARS = D["stars"]
LANGS_ALL = D["languages_all"]
YEARS = list(D["commits_by_year"].items())
CONTRIB = D["contributions"]
CONTRIB_TOTAL = CONTRIB["total"]
ACTIVE_DAYS = CONTRIB["active_days"]
LONGEST = CONTRIB["longest_streak"]
GEN = D["generated_at"]
FIRST = D["first_commit"]

COLORS = {"Python": "#3776AB", "HTML": "#E34F26", "JavaScript": "#F7DF1E", "CSS": "#8B5CF6",
          "TypeScript": "#3178C6", "Java": "#E76F00", "Other": "#64748B"}
LANGS = [(k, v, COLORS.get(k, "#64748B")) for k, v in D["languages_bytes"].items()]

# ---------- palette ----------
BG1, BG2 = "#0B1220", "#0F1B2E"
PANEL, BAR, STROKE = "#0C1524", "#0E1B2C", "#1E2A3F"
TEXT, MUTED, DIM = "#E6EDF3", "#93A3B8", "#6B7C93"
CYAN, VIOLET, GREEN, AMBER, PINK, SKY = "#22D3EE", "#A78BFA", "#34D399", "#FBBF24", "#F472B6", "#38BDF8"

SANS = "'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
EASE = 'calcMode="spline" keyTimes="0;1" keySplines="0.16 0.84 0.24 1"'
_uid = [0]


def uid(p="u"):
    _uid[0] += 1
    return f"{p}{_uid[0]}"


def esc(s):
    return html.escape(s, quote=True)


def t(x, y, s, size=12, fill=TEXT, weight="400", anchor="start", family=SANS, ls=0, opacity=1):
    e = f' letter-spacing="{ls}"' if ls else ""
    e += f' opacity="{opacity}"' if opacity != 1 else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{e}>{esc(s)}</text>')


def mono(x, y, s, size=11, fill=MUTED, weight="400", anchor="start", ls=0):
    return t(x, y, s, size, fill, weight, anchor, MONO, ls)


def rect(x, y, w, h, fill=PANEL, stroke=None, rx=0, sw=1, opacity=1):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    o = f' opacity="{opacity}"' if opacity != 1 else ""
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}"{s}{o}/>'


def line(x1, y1, x2, y2, stroke=STROKE, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def circle(cx, cy, r, fill, stroke=None, sw=1, opacity=1):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    o = f' opacity="{opacity}"' if opacity != 1 else ""
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}"{s}{o}/>'


def icon(slug, x, y, size, fill):
    return (f'<g transform="translate({x:.2f},{y:.2f}) scale({size/24.0:.4f})">'
            f'<path d="{ICONS[slug]}" fill="{fill}"/></g>')


def grad(gid, c1, c2, x2="100%"):
    return (f'<linearGradient id="{gid}" x1="0%" y1="0%" x2="{x2}" y2="0%">'
            f'<stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/></linearGradient>')


def defs_base():
    return ('<defs>'
            + grad("bg", BG1, BG2)
            + grad("sweep", "rgba(34,211,238,0)", "rgba(34,211,238,0)")
            + '<linearGradient id="sweepg" x1="0%" y1="0%" x2="100%" y2="0%">'
              '<stop offset="0%" stop-color="#22D3EE" stop-opacity="0"/>'
              '<stop offset="50%" stop-color="#22D3EE" stop-opacity="0.35"/>'
              '<stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>'
              '</linearGradient>'
            + '<linearGradient id="sheen" x1="0%" y1="0%" x2="100%" y2="0%">'
              '<stop offset="0%" stop-color="#7FE7FF" stop-opacity="0"/>'
              '<stop offset="45%" stop-color="#7FE7FF" stop-opacity="0.14"/>'
              '<stop offset="55%" stop-color="#FFFFFF" stop-opacity="0.20"/>'
              '<stop offset="100%" stop-color="#7FE7FF" stop-opacity="0"/>'
              '</linearGradient>'
            + '</defs>')


# ---------- motion ----------
def fade(begin, dur=0.5, dy=10, dx=0):
    return (f'<animate attributeName="opacity" values="0;1" begin="{begin:.2f}s" dur="{dur*0.65:.2f}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" values="{dx} {dy};0 0" '
            f'begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze" {EASE}/>')


def group(inner, begin, dur=0.5, dy=10, dx=0):
    return f'<g opacity="0">{fade(begin, dur, dy, dx)}{inner}</g>'


def grow_width(w, begin, dur=0.9):
    return (f'<animate attributeName="width" from="0" to="{w:.2f}" begin="{begin:.2f}s" dur="{dur:.2f}s" '
            f'fill="freeze" {EASE}/>')


def draw(begin, length, dur=0.9):
    return (f' stroke-dasharray="{length}" stroke-dashoffset="{length}">'
            f'<animate attributeName="stroke-dashoffset" from="{length}" to="0" begin="{begin:.2f}s" '
            f'dur="{dur:.2f}s" fill="freeze" {EASE}/></line>')


def counter(x, y, value, size, begin, fill=TEXT, weight="700", anchor="left", dur=1.1):
    digits = [int(c) for c in str(value)]
    cell, lh = size * 0.63, size * 1.02
    total = cell * len(digits)
    x0 = x if anchor == "left" else x - total
    out = []
    for i, target in enumerate(digits):
        cx = x0 + i * cell + cell / 2
        cid = uid("c")
        strip = "".join(t(cx, y + k * lh, str(k), size, fill, weight, "middle") for k in range(target + 1))
        out.append(f'<clipPath id="{cid}"><rect x="{cx-cell/2-1:.2f}" y="{y-size*0.80:.2f}" '
                   f'width="{cell+2:.2f}" height="{size*1.05:.2f}"/></clipPath>'
                   f'<g clip-path="url(#{cid})"><g>'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {-target*lh:.2f}" '
                   f'begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze" {EASE}/>{strip}</g></g>')
    return "".join(out), total


def type_on(x, y, s, size, fill, begin, cps=0.04, family=MONO, weight="400"):
    width = len(s) * size * (0.60 if family == MONO else 0.545)
    cid = uid("ty")
    steps = ";".join(f"{width*i/len(s):.1f}" for i in range(len(s) + 1))
    times = ";".join(f"{i/len(s):.4f}" for i in range(len(s) + 1))
    dur = cps * len(s)
    return (f'<clipPath id="{cid}"><rect x="{x-2}" y="{y-size*1.05}" width="0" height="{size*1.6}">'
            f'<animate attributeName="width" values="{steps}" keyTimes="{times}" calcMode="discrete" '
            f'begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>'
            f'<g clip-path="url(#{cid})">{t(x, y, s, size, fill, weight, "start", family)}</g>', dur)


def type_reveal(x, y, inner, chars, size, begin, cps=0.009):
    """Reveal an already-built line left to right, with a caret riding the edge."""
    total = chars * size * 0.60
    dur = max(0.18, chars * cps)
    cid = uid("tw")
    return (f'<clipPath id="{cid}"><rect x="{x-2:.1f}" y="{y-size*1.05:.1f}" width="0" height="{size*1.6:.1f}">'
            f'<animate attributeName="width" values="0;{total:.1f}" keyTimes="0;1" '
            f'begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>'
            f'<g clip-path="url(#{cid})">{inner}</g>'
            f'<rect x="{x:.1f}" y="{y-size*0.95:.1f}" width="{size*0.52:.1f}" height="{size*1.25:.1f}" fill="{CYAN}" opacity="0">'
            f'<animate attributeName="x" values="{x:.1f};{x+total:.1f}" keyTimes="0;1" begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
            f'<animate attributeName="opacity" values="1;1;0" keyTimes="0;0.9;1" begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
            f'</rect>'), begin + dur


def caret(x, y, size, begin, width=None):
    w = width or size * 0.55
    return (f'<rect x="{x:.2f}" y="{y-size*0.82:.2f}" width="{w:.2f}" height="{size*1.02:.2f}" fill="{CYAN}" opacity="0">'
            f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.02;0.5;0.52;1" '
            f'begin="{begin:.2f}s" dur="1.1s" repeatCount="indefinite"/></rect>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img">' + body + "</svg>")


def write(rel, content):
    path = os.path.join(ASSETS, rel)
    open(path, "w").write(content)
    print(f"  {rel:34s} {len(content):>7d} bytes")


def wrap(s, width, size, mono_=False):
    per = max(6, int(width / (size * (0.62 if mono_ else 0.545))))
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= per:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------- shell ----------
def card(w, h, n, title, right, body, radius=16):
    """A panel whose section bar carries a light sheen that sweeps across it."""
    num = mono(20, 24, f"// {n:02d}", 12, GREEN, "700") if n else ""
    tx = 64 if n else 34
    sid = uid("sh")
    band = w * 0.55
    head = (rect(0, 0, w, 38, BAR, STROKE, rx=radius)
            + rect(0, 24, w, 14, BAR)
            + line(0, 38, w, 38, STROKE)
            + f'<clipPath id="{sid}"><rect x="0" y="0" width="{w}" height="38" rx="{radius}"/></clipPath>'
            + f'<g clip-path="url(#{sid})">'
              f'<rect x="{-band:.0f}" y="0" width="{band:.0f}" height="38" fill="url(#sheen)">'
              f'<animate attributeName="x" values="{-band:.0f};{w:.0f}" dur="5.4s" begin="0.6s" repeatCount="indefinite"/>'
              f'</rect></g>'
            + mono(16, 24, "›_", 12, GREEN, "700")
            + num
            + t(tx, 24, title, 12.5, TEXT, "600")
            + mono(w - 20, 24, right, 10.5, DIM, anchor="end"))
    sweep = (f'<rect x="-200" y="0" width="200" height="38" fill="url(#sweepg)" opacity="0.55">'
             f'<animate attributeName="x" values="-200;{w}" begin="0.2s" dur="1.6s" fill="freeze"/></rect>')
    shell = (rect(0, 0, w, h, "url(#bg)", STROKE, rx=radius)
             + rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=radius))
    return defs_base() + shell + head + sweep + body


def title_svg(n, label, right, w=1000):
    h = 46
    sid = uid("tsh")
    band = w * 0.5
    body = (rect(0, 0, w, h, "url(#bg)", STROKE, rx=12)
            + rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=12)
            + f'<clipPath id="{sid}"><rect x="0" y="0" width="{w}" height="{h}" rx="12"/></clipPath>'
            + f'<g clip-path="url(#{sid})">'
              f'<rect x="{-band:.0f}" y="0" width="{band:.0f}" height="{h}" fill="url(#sheen)">'
              f'<animate attributeName="x" values="{-band:.0f};{w:.0f}" dur="4.8s" begin="0.4s" repeatCount="indefinite"/>'
              f'</rect></g>'
            + mono(20, 29, "›_", 12, GREEN, "700")
            + mono(44, 29, f"// {n:02d}", 12, GREEN, "700")
            + t(88, 29, label, 13, TEXT, "600")
            + mono(w - 20, 29, right, 10.5, DIM, anchor="end")
            + f'<rect x="0" y="{h-2}" width="0" height="2" fill="url(#sweepg)">'
              f'<animate attributeName="width" values="0;{w}" begin="0.1s" dur="1.4s" fill="freeze"/></rect>')
    return svg(w, h, defs_base() + body)


# =====================================================================
# 1. header
# =====================================================================
def header_svg():
    w, h = 1000, 260
    g = [defs_base(),
         rect(0, 0, w, h, "url(#bg)", STROKE, rx=18),
         rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=18)]
    # drifting light orbs
    for cx, cy, r, col, dur, dx in ((120, 40, 150, CYAN, 16, 60), (880, 220, 170, VIOLET, 19, -70),
                                    (700, 30, 120, GREEN, 22, 40)):
        g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{col}" opacity="0.10">'
                 f'<animate attributeName="cx" values="{cx};{cx+dx};{cx}" dur="{dur}s" repeatCount="indefinite"/></circle>')
    g.append(mono(48, 74, "~/marwan-shamel1 $ whoami", 13, GREEN))
    g.append(t(48, 140, "Marwan Shamel", 56, TEXT, "700", ls=-1))
    g.append(f'<line x1="48" y1="160" x2="628" y2="160" stroke="url(#sweepg)" stroke-width="2"/>')
    g.append(t(48, 190, "Backend developer and AI engineer", 19, "#B7C4D6"))
    g.append(t(48, 216, "Node.js and Python services, and the models that run behind them.", 14, MUTED))
    g.append(circle(52, 238, 4, GREEN) + t(64, 242, "Cairo, Egypt", 12.5, MUTED))
    g.append(f'<circle cx="52" cy="238" r="4" fill="none" stroke="{GREEN}" stroke-width="1.2">'
             f'<animate attributeName="r" values="4;12" dur="2.4s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0.85;0" dur="2.4s" repeatCount="indefinite"/></circle>')
    # monogram
    mon = (rect(w - 220, 58, 150, 150, "#101E33", "#233450", rx=26)
           + t(w - 145, 128, "MS", 42, CYAN, "700", "middle", MONO)
           + t(w - 145, 158, "2022 → now", 10.5, DIM, "400", "middle", MONO))
    g.append(f'<g>{mon}<animateTransform attributeName="transform" type="translate" '
             f'values="0 0;0 -6;0 0" dur="7s" repeatCount="indefinite"/></g>')
    # the sheen that runs across every section bar, here across the whole banner
    hs = uid("hs")
    band = w * 0.42
    g.append(f'<clipPath id="{hs}"><rect x="0" y="0" width="{w}" height="{h}" rx="18"/></clipPath>'
             f'<g clip-path="url(#{hs})"><rect x="{-band:.0f}" y="0" width="{band:.0f}" height="{h}" '
             f'fill="url(#sheen)" opacity="0.55">'
             f'<animate attributeName="x" values="{-band:.0f};{w:.0f}" dur="6.5s" begin="0.9s" repeatCount="indefinite"/>'
             f'</rect></g>')
    return svg(w, h, "".join(g))


# =====================================================================
# 2. typing line (loops through three phrases)
# =====================================================================
def typing_svg():
    w, h = 1000, 56
    phrases = [("backend developer  ·  Node.js, Express, Flask, FastAPI", CYAN),
               ("AI engineer  ·  Arabic NLP, RAG guardrails, computer vision", VIOLET),
               ("what I care about: an answer that cites its source, or none", GREEN)]
    g = [defs_base(), rect(0, 0, w, h, "url(#bg)", STROKE, rx=12)]
    g.append(mono(22, 34, "$", 14, GREEN, "700"))
    cycle = 21.0
    for i, (s, col) in enumerate(phrases):
        begin = i * (cycle / len(phrases))
        size, cps = 14, 0.035
        width = len(s) * size * 0.60
        cid = uid("tp")
        steps = ";".join(f"{width*j/len(s):.1f}" for j in range(len(s) + 1))
        times = ";".join(f"{j/len(s):.4f}" for j in range(len(s) + 1))
        dur = cps * len(s)
        g.append(f'<clipPath id="{cid}"><rect x="40" y="{34-size*1.1:.1f}" width="0" height="{size*1.5:.1f}">'
                 f'<animate attributeName="width" values="0;{steps};{width:.1f}" keyTimes="0;{times.replace(";", ";")};1" '
                 f'calcMode="discrete" begin="{begin:.2f}s" dur="{cycle:.1f}s" repeatCount="indefinite"/></rect></clipPath>')
        g.append(f'<g clip-path="url(#{cid})" opacity="1">{t(40, 34, s, size, col, "500", "start", MONO)}'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.02;0.92;1" begin="{begin:.2f}s" '
                 f'dur="{cycle:.1f}s" repeatCount="indefinite"/></g>')
    g.append(f'<rect x="{40 + 74*0:.1f}" y="{34-14*0.82:.1f}" width="8" height="14" fill="{CYAN}">'
             f'<animate attributeName="x" values="40;420;420;760;760;900;900;40" keyTimes="0;0.12;0.31;0.45;0.64;0.78;0.9;1" '
             f'dur="{cycle:.1f}s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;1;0;1;0;1;0;1" keyTimes="0;0.12;0.13;0.45;0.46;0.78;0.79;1" '
             f'dur="{cycle:.1f}s" repeatCount="indefinite"/></rect>')
    return svg(w, h, "".join(g))


# =====================================================================
# 3. developer id card
# =====================================================================
def id_card_svg():
    w, h = 380, 330
    g = [defs_base(), rect(0, 0, w, h, "url(#bg)", STROKE, rx=18),
         rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=18)]
    g.append(rect(0, 0, w, 62, "#0E1B2C", STROKE, rx=18))
    g.append(rect(0, 44, w, 18, "#0E1B2C"))
    g.append(mono(20, 28, "// developer", 11, GREEN, "700"))
    g.append(mono(w - 20, 28, "ID 2022-2026", 9.5, DIM, anchor="end"))
    g.append(group(f'<g opacity="1">{rect(24, 82, 84, 84, "#101E33", "#233450", rx=16)}'
                   f'<animate attributeName="opacity" values="1;0.5;1" dur="4s" begin="0.8s" repeatCount="indefinite"/></g>'
                   + t(66, 132, "MS", 26, CYAN, "700", "middle", MONO), 0.2, dur=0.5, dy=6))
    g.append(group(t(126, 108, "Marwan Shamel", 18, TEXT, "700")
                   + t(126, 130, "Backend developer", 11.5, MUTED)
                   + t(126, 148, "AI engineer", 11.5, MUTED), 0.3, dur=0.5, dy=6))
    rows = [("location", "Cairo, Egypt"), ("education", "B.Sc. CS, Helwan 2025"),
            ("backend", "Node.js · Express · Flask"), ("data", "MongoDB · MySQL · PostgreSQL"),
            ("focus", "Arabic NLP · RAG · CV")]
    y = 190
    for i, (k, v) in enumerate(rows):
        g.append(group(mono(24, y, k, 9.5, DIM) + t(120, y, v, 11, "#B7C4D6"), 0.45 + i * 0.09, dur=0.4, dy=5))
        y += 22
    bx = 24
    bars = ""
    for i, wid in enumerate([2, 4, 1, 3, 2, 1, 4, 2, 3, 1, 2, 4, 1, 2, 3]):
        bars += f'<rect x="{bx}" y="{h-32}" width="{wid}" height="16" fill="#243449"/>'
        bx += wid + 3
    g.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" begin="0.95s" dur="0.4s" fill="freeze"/>{bars}'
             f'<circle cx="{w - 62}" cy="{h - 24}" r="2.6" fill="{GREEN}">'
             f'<animate attributeName="opacity" values="1;0.15;1" dur="2.2s" begin="1.2s" repeatCount="indefinite"/></circle>'
             f'{mono(w - 24, h - 20, "verified", 9.5, GREEN, anchor="end")}</g>')
    sid = uid("ids")
    g.append(f'<defs><linearGradient id="{sid}" x1="0" y1="0" x2="0" y2="1">'
             f'<stop offset="0" stop-color="#8FF0FF" stop-opacity="0"/>'
             f'<stop offset="0.5" stop-color="#8FF0FF" stop-opacity="0.5"/>'
             f'<stop offset="1" stop-color="#8FF0FF" stop-opacity="0"/></linearGradient>'
             f'<clipPath id="{sid}c"><rect x="0" y="0" width="{w}" height="{h}" rx="18"/></clipPath></defs>'
             f'<g clip-path="url(#{sid}c)"><rect x="0" y="0" width="{w}" height="46" fill="url(#{sid})" opacity="0">'
             f'<animate attributeName="y" values="0;284" dur="7s" begin="1.4s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;0.4;0.4;0" keyTimes="0;0.1;0.85;1" dur="7s" begin="1.4s" '
             f'repeatCount="indefinite"/></rect></g>')
    return svg(w, h, "".join(g))

# =====================================================================
# 4. impact strip
# =====================================================================
def impact_svg():
    w, h = 1000, 132
    g = [defs_base(), rect(0, 0, w, h, "url(#bg)", STROKE, rx=16),
         rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=16)]
    tiles = [(str(REPOS), "public repositories", CYAN), (str(COMMITS), "commits authored", AMBER),
             (str(LANGS_ALL), "languages", VIOLET), (str(STARS), "stars", GREEN),
             ("2", "Hugging Face models", SKY), (FIRST[:4], "on GitHub since", PINK)]
    tw = (w - 32) / len(tiles)
    for i, (val, label, col) in enumerate(tiles):
        x = 16 + i * tw
        b = 0.15 + i * 0.1
        inner = rect(x + 6, 16, tw - 12, h - 32, "#0E1A2B", "#1A2740", rx=12)
        cnt, _ = counter(x + 22, 68, int(val) if val.isdigit() else val, 26, b + 0.1,
                         fill=TEXT, weight="700")
        g.append(group(inner, b, dur=0.5, dy=10))
        g.append(group(cnt + t(x + 22, 92, label, 10.5, MUTED), b + 0.05, dur=0.45, dy=8))
        g.append(f'<rect x="{x + 6}" y="16" width="3" height="{h-32}" fill="{col}" rx="1.5" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1;0.3;1" keyTimes="0;0.06;0.5;1" '
                 f'dur="3.6s" begin="{0.3 + i * 0.55:.2f}s" repeatCount="indefinite"/></rect>')
    cid = uid("im")
    g.append(f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{w}" height="{h}" rx="16"/></clipPath></defs>'
             f'<g clip-path="url(#{cid})"><rect x="-180" y="0" width="180" height="{h}" fill="url(#sheen)" opacity="0">'
             f'<animate attributeName="x" values="-180;1080" dur="7.5s" begin="1.2s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;0.45;0.45;0" keyTimes="0;0.08;0.9;1" '
             f'dur="7.5s" begin="1.2s" repeatCount="indefinite"/></rect></g>')
    return svg(w, h, "".join(g))

# =====================================================================
# 5. api card
# =====================================================================
def api_svg():
    w, h = 1000, 268
    body = []
    body.append(group(mono(28, 74, "REQUEST", 9.5, GREEN, "700"), 0.15, dur=0.4, dy=4))
    reqs = ["GET /v1/engineers/marwan", "Host: github.com", "Accept: application/json"]
    b = 0.25
    for i, line_s in enumerate(reqs):
        frag, dur = type_on(28, 96 + i * 17, line_s, 11, TEXT if i == 0 else MUTED, b, cps=0.014)
        body.append(frag)
        b += dur + 0.08
    body.append(group(rect(28, 152, 240, 24, "#0B1626", "#1E2A3F", rx=6) + circle(44, 164, 4, GREEN)
                      + mono(58, 168, "200 OK · 3 ms · 1.2 KB", 9.5, GREEN), 1.5, dur=0.4, dy=4))
    body.append(group(mono(28, 208, f"{REPOS} repos · {COMMITS} commits · since {FIRST[5:7]}/{FIRST[:4]}", 10, DIM),
                      1.4, dur=0.4, dy=4))
    wf = []
    x = 28
    for i in range(34):
        h1 = 4 + (i * 7) % 13
        h2 = 4 + (i * 5 + 3) % 16
        dur = 1.1 + (i % 5) * 0.18
        wf.append(f'<rect x="{x:.1f}" y="{238 - h1/2:.1f}" width="2.6" height="{h1:.1f}" rx="1.3" fill="{CYAN}" opacity="0.6">'
                  f'<animate attributeName="height" values="{h1};{h2};{h1}" dur="{dur:.2f}s" begin="{i*0.04:.2f}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="y" values="{238 - h1/2:.1f};{238 - h2/2:.1f};{238 - h1/2:.1f}" dur="{dur:.2f}s" begin="{i*0.04:.2f}s" repeatCount="indefinite"/>'
                  f'</rect>')
        x += 6.6
    body.append(group("".join(wf), 1.5, dur=0.5, dy=6))
    body.append(group(line(300, 58, 300, h - 26, "#1A2740"), 0.9, dur=0.5, dy=0))
    rows = [("{", ""),
            ('  "login": ', '"marwan-shamel1",'),
            ('  "role": ', '"backend developer, AI engineer",'),
            ('  "location": ', '"Cairo, Egypt",'),
            ('  "education": ', '"B.Sc. Computer Science, Helwan 2025",'),
            ('  "focus": ', '["arabic NLP", "RAG guardrails", "computer vision"],'),
            ('  "backend": ', '["Node.js", "Express", "Flask", "FastAPI", "Django"],'),
            ('  "data": ', '["MongoDB", "MySQL", "PostgreSQL"],'),
            ('  "models": ', '["Qwen2.5 + QLoRA", "IDM-VTON", "Keras"],'),
            ('  "shipped": ', '["arabic-medical-rag", "E-PROVA", "nile-thread"],'),
            ('  "open_to": ', '"backend and applied-AI roles"'),
            ("}", "")]
    y = 74
    tb = 1.7
    for k, v in rows:
        line_s = mono(320, y, k, 10.8, "#7DD3FC")
        if v:
            line_s += mono(320 + len(k) * 6.5, y, v, 10.8, "#A5E3B0" if v.startswith('"') else AMBER)
        frag, tb = type_reveal(320, y, line_s, len(k) + len(v), 10.8, tb)
        body.append(frag)
        y += 15.6
    body.append(caret(320, 74 + len(rows) * 15.6 + 6, 10.8, tb + 0.15, width=6))
    return svg(w, h, card(w, h, 2, "Query Me", "a real response, not a real server", "".join(body)))


# =====================================================================
# 6. project cards
# =====================================================================
PROJECTS = [
    dict(slug="arabic-medical-rag", title="arabic-medical-rag", tag="RESEARCH · AI", color=CYAN,
         desc="Arabic drug reference over 77 FDA labels. Every answer quotes the label passage it came from; "
              "dose numbers not in the retrieved text are rejected; anything outside the corpus is refused.",
         chips=["Python", "BM25", "Qwen2.5", "Guardrails"],
         stats=[("0/18", "invented doses"), ("20/20", "out of scope refused")]),
    dict(slug="E-PROVA", title="E-PROVA", tag="GRADUATION · 96%", color=AMBER,
         desc="Virtual try-on on IDM-VTON, plus the Flask API that serves the model to a client. "
              "Led the team and did the integration work.",
         chips=["PyTorch", "CLIP", "Flask", "Colab"],
         stats=[("96%", "final grade"), ("2", "models fused")]),
    dict(slug="socialMedia", title="socialMedia", tag="BACKEND", color=GREEN,
         desc="Social backend on Express 5 and MongoDB: JWT auth, posts, comments, friend requests, validation, "
              "and Socket.IO chat on the same server.",
         chips=["Express 5", "MongoDB", "Socket.IO", "JWT"],
         stats=[("TypeScript", "typed end to end"), ("1", "server, 2 transports")]),
    dict(slug="follwing_workers_vacance", title="follwing_workers_vacance", tag="OPERATIONS · DJANGO", color=VIOLET,
         desc="Leave system for a military unit's civilian staff: a worker files, the personnel manager endorses or "
              "returns it with reasons, the commander approves and prints the order. Six leave types, Arabic right "
              "to left, offline.",
         chips=["Django", "SQLite", "PySide6", "RTL"],
         stats=[("3", "approval levels"), ("6", "leave types")]),
    dict(slug="modern-store", title="Modern Store", tag="DESKTOP · ERP", color=SKY,
         desc="Windows desktop ERP for an equipment and spare-parts retailer, built with the team: Electron, React and "
              "TypeScript, an Express API on local PostgreSQL with Prisma. Stock ledger, POS, assembly from BOMs, "
              "workshop repairs.",
         chips=["Electron", "React", "Prisma", "PostgreSQL"],
         stats=[("39", "passing tests"), ("4", "payment methods")]),
    dict(slug="AI_PROJ_HE", title="AI_PROJ_HE", tag="GAME AI", color=PINK,
         desc="4×4×4 tic-tac-toe against a minimax search with alpha-beta pruning over the cube's 76 winning lines, "
              "scored by a line heuristic and capped by a time budget so it answers fast. Tkinter desktop build, "
              "same engine served over HTTP for the web version.",
         chips=["Python", "Minimax", "Alpha-Beta", "Tkinter"],
         stats=[("76", "winning lines"), ("3", "difficulty levels")]),
]


def project_svg(p):
    w, h = 432, 196
    col = p["color"]
    gid, clip = uid("pg"), uid("pc")
    grad_def = (f'<linearGradient id="{gid}" x1="0%" y1="0%" x2="95%" y2="100%">'
                f'<stop offset="0%" stop-color="{col}" stop-opacity="0.26"/>'
                f'<stop offset="52%" stop-color="{col}" stop-opacity="0.07"/>'
                f'<stop offset="100%" stop-color="{BG1}" stop-opacity="0"/></linearGradient>'
                f'<clipPath id="{clip}"><rect x="0" y="0" width="{w}" height="{h}" rx="14"/></clipPath>')
    g = [defs_base().replace("</defs>", grad_def + "</defs>"),
         rect(0, 0, w, h, BG1, rx=14),
         rect(0, 0, w, h, f"url(#{gid})", rx=14),
         f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{col}" stroke-opacity="0.35"/>',
         f'<g clip-path="url(#{clip})"><rect x="{-w*0.35:.0f}" y="{h-2}" width="{w*0.35:.0f}" height="2" fill="{col}" opacity="0.85">'
         f'<animate attributeName="x" values="{-w*0.35:.0f};{w:.0f}" dur="3.8s" begin="0.9s" repeatCount="indefinite"/>'
         f'</rect>'
         f'<rect x="{-w*0.45:.0f}" y="0" width="{w*0.45:.0f}" height="{h}" fill="url(#sheen)" opacity="0.35">'
         f'<animate attributeName="x" values="{-w*0.45:.0f};{w:.0f}" dur="7.2s" begin="{0.6 + (len(p["slug"]) % 5) * 0.7:.1f}s" repeatCount="indefinite"/>'
         f'</rect></g>',
         rect(0, 0, 3, h, col, rx=1.5)]
    g.append(t(20, 32, p["title"], 14, col, "700", MONO))
    pw = 12 + len(p["tag"]) * 6.0
    g.append(f'<rect x="{w-16-pw:.0f}" y="18" width="{pw:.0f}" height="18" rx="9" fill="#0B1626" '
             f'stroke="{col}" stroke-opacity="0.55"/>')
    g.append(t(w - 16 - pw / 2, 30.5, p["tag"], 8.2, col, "700", "middle", MONO))
    y = 56
    lines = wrap(p["desc"], w - 40, 11)
    if len(lines) > 4:
        raise SystemExit(f'description for {p["slug"]} needs {len(lines)} lines, card fits 4 - shorten it')
    for ln in lines:
        g.append(t(20, y, ln, 10.6, "#C3CEDD"))
        y += 14.5
    sy = h - 66
    for i, (val, label) in enumerate(p["stats"]):
        sx = 20 + i * 150
        g.append(t(sx, sy + 12, val, 15, col, "700", MONO))
        g.append(t(sx, sy + 26, label, 9, MUTED))
    cxp = 20
    for c in p["chips"]:
        cwid = 14 + len(c) * 5.8
        g.append(f'<rect x="{cxp:.0f}" y="{h-28}" width="{cwid:.0f}" height="17" rx="8.5" fill="#111E31" '
                 f'stroke="{col}" stroke-opacity="0.28"/>')
        g.append(t(cxp + cwid / 2, h - 16, c, 8.4, "#B7C4D6", "500", "middle", MONO))
        cxp += cwid + 5
    return svg(w, h, "".join(g))


# =====================================================================
# 7. career
# =====================================================================
CAREER = [
    ("Helwan University", "B.Sc. Computer Science", "10/2021 – 06/2025", CYAN),
    ("IEEE Cairo", "Volunteer instructor", "09/2023 – 12/2023", VIOLET),
    ("almentor", "Coordinator and instructor", "07/2024 – 06/2026", GREEN),
    ("Udacity", "Instructor", "07/2024 – 06/2026", AMBER),
    ("iSchool", "Instructor", "01/2025 – 06/2026", PINK),
    ("AI Vision", "AI and computer vision engineer", "06/2025 – 10/2025", SKY),
    ("Military service", "Mandatory service completed", "until 12/2026", "#94A3B8"),
    ("Now", "Arabic medical RAG, Clinical SaaS", "12/2026 –", CYAN),
]


def career_svg():
    w, h = 1000, 330
    axis_y = 178
    n = len(CAREER)
    x0, x1 = 98, w - 98
    step = (x1 - x0) / (n - 1)
    body = [f'<line x1="{x0}" y1="{axis_y}" x2="{x1}" y2="{axis_y}" stroke="#243449" stroke-width="2"'
            f'{draw(0.35, x1-x0, 1.0)}',
            f'<circle cx="{x0}" cy="{axis_y}" r="4" fill="#8FF0FF" opacity="0">'
            f'<animate attributeName="cx" values="{x0};{x1}" dur="9s" begin="1s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.08;0.92;1" dur="9s" '
            f'begin="1s" repeatCount="indefinite"/></circle>']
    cw = 106
    for i, (org, role, dates, col) in enumerate(CAREER):
        cx = x0 + i * step
        above = i % 2 == 0
        b = 0.5 + i * 0.15
        ch = 96
        cy = axis_y - 22 - ch if above else axis_y + 22
        inner = (rect(cx - cw / 2, cy, cw, ch, "#0E1A2B", STROKE, rx=10)
                 + rect(cx - cw / 2, cy, cw, 3, col, rx=1.5))
        ty = cy + 36
        if dates:
            inner += mono(cx, cy + 19, dates, 8.2, col, anchor="middle")
        else:
            ty = cy + 26
        for ln in wrap(org, cw - 14, 10.4)[:2]:
            inner += t(cx, ty, ln, 10.4, TEXT, "700", "middle")
            ty += 12
        for ln in wrap(role, cw - 14, 8.6)[:2]:
            inner += t(cx, ty, ln, 8.6, MUTED, "400", "middle")
            ty += 10
        body.append(group(inner, b, dur=0.5, dy=16 if above else -16))
        ring_begin = 0.9 + i * 0.42
        body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" begin="{b+0.18:.2f}s" '
                    f'dur="0.3s" fill="freeze"/>{circle(cx, axis_y, 5.5, col, "#0B1220", 2)}'
                    f'<circle cx="{cx}" cy="{axis_y}" r="5.5" fill="none" stroke="{col}" stroke-width="1.3" opacity="0.8">'
                    f'<animate attributeName="r" values="5.5;14" dur="3.4s" begin="{ring_begin:.2f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="0.8;0" dur="3.4s" begin="{ring_begin:.2f}s" '
                    f'repeatCount="indefinite"/></circle></g>')
    body.append(group(mono(28, h - 18, "dates from the CV published at portfolio-v2/public/cv", 9.5, DIM),
                      1.9, dur=0.5, dy=4))
    return svg(w, h, card(w, h, 5, "Career Path", "2021 → now", "".join(body)))

# =====================================================================
# 8. tech stack
# =====================================================================
STACK = [
    ("Backend", [("nodedotjs", "Node.js", "#5FA04E"), ("express", "Express", "#E6EDF3"),
                 ("python", "Python", "#3776AB"), ("flask", "Flask", "#4FA8D8"),
                 ("fastapi", "FastAPI", "#009688"), ("django", "Django", "#44B78B"),
                 ("socketdotio", "Socket.IO", "#E6EDF3")]),
    ("Frontend", [("react", "React", "#61DAFB"), ("typescript", "TypeScript", "#3178C6"),
                  ("javascript", "JavaScript", "#F7DF1E"), ("html5", "HTML", "#E34F26"),
                  ("css3", "CSS", "#8B5CF6")]),
    ("Data", [("mongodb", "MongoDB", "#47A248"), ("mysql", "MySQL", "#5FA8D3"),
              ("postgresql", "PostgreSQL", "#5B7FE0"), ("sqlite", "SQLite", "#4FA8D8")]),
    ("AI / ML", [("pytorch", "PyTorch", "#EE4C2C"), ("tensorflow", "TensorFlow", "#FF8F00"),
                 ("huggingface", "Hugging Face", "#FFD21E"), ("keras", "Keras", "#D00000"),
                 ("streamlit", "Streamlit", "#FF4B4B"), ("jupyter", "Jupyter", "#F37626"),
                 ("opencv", "OpenCV", "#5C3EE8")]),
    ("Tools", [("git", "Git", "#F05032"), ("github", "GitHub", "#E6EDF3"),
               ("vercel", "Vercel", "#E6EDF3")]),
]


def stack_svg():
    row_h = 88
    h = 38 + 26 + row_h * len(STACK) + 12
    grid_top = 62
    grid_bot = 66 + row_h * (len(STACK) - 1) + 78
    body = []
    y = 66
    k = 0
    for r, (label, items) in enumerate(STACK):
        rb = 0.2 + r * 0.12
        body.append(group(rect(28, y + 16, 86, 26, "#0E1A2B", STROKE, rx=13)
                          + t(71, y + 33, label, 10, "#B7C4D6", "600", "middle"), rb, dur=0.45, dy=6, dx=-8))
        x = 150
        for i, (slug, name, col) in enumerate(items):
            b = rb + 0.06 + i * 0.05
            fl = 0.35 + ((k * 0.37 + r * 0.9) % 4.2)
            cell = (rect(x - 8, y + 2, 72, 68, "#0E1A2B", "#1A2740", rx=11)
                    + icon(slug, x + 12, y + 11, 32, col)
                    + t(x + 28, y + 61, name, 8.6, MUTED, "500", "middle"))
            inner = (f'<g>{cell}'
                     f'<animateTransform attributeName="transform" type="translate" '
                     f'values="0 0;0 -6;0 0" dur="4.2s" begin="{fl:.2f}s" repeatCount="indefinite"/></g>'
                     f'<ellipse cx="{x + 28}" cy="{y + 76}" rx="20" ry="2.8" fill="{col}" opacity="0.26">'
                     f'<animate attributeName="rx" values="20;13;20" dur="4.2s" begin="{fl:.2f}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values="0.26;0.09;0.26" dur="4.2s" begin="{fl:.2f}s" '
                     f'repeatCount="indefinite"/></ellipse>')
            body.append(group(inner, b, dur=0.4, dy=10))
            x += 80
            k += 1
        y += row_h
    sid = uid("sc")
    body.append(
        f'<defs><linearGradient id="{sid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#8FF0FF" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="#8FF0FF" stop-opacity="0.4"/>'
        f'<stop offset="1" stop-color="#8FF0FF" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="{sid}c"><rect x="24" y="{grid_top}" width="952" '
        f'height="{grid_bot - grid_top + 8}" rx="12"/></clipPath></defs>'
        f'<g clip-path="url(#{sid}c)"><rect x="24" y="{grid_top}" width="952" height="86" fill="url(#{sid})" opacity="0">'
        f'<animate attributeName="y" values="{grid_top};{grid_bot - 4}" dur="8s" begin="1s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0.55;0.55;0" keyTimes="0;0.08;0.92;1" dur="8s" begin="1s" '
        f'repeatCount="indefinite"/></rect></g>')
    return svg(1000, h, card(1000, h, 6, "Tech Stack", "what the repos actually use", "".join(body)))

# =====================================================================
# 9. stats
# =====================================================================
def stats_svg():
    w, h = 1000, 410
    body = []
    tiles = [("repositories", REPOS, "public", "github", CYAN),
             ("commits authored", COMMITS, f"since {FIRST[5:7]}/{FIRST[:4]}", "git", AMBER),
             ("languages", LANGS_ALL, "distinct", "python", VIOLET)]
    x = 28
    for i, (label, value, sub, ic, col) in enumerate(tiles):
        b = 0.15 + i * 0.12
        glow = (f'<g opacity="1">{icon(ic, x + 18, 78, 24, col)}'
                f'<animate attributeName="opacity" values="1;0.4;1" dur="3.8s" begin="{0.5 + i * 0.7:.2f}s" '
                f'repeatCount="indefinite"/></g>')
        inner = (rect(x, 58, 300, 66, "#0E1A2B", STROKE, rx=12) + glow
                 + t(x + 56, 98, label, 11, MUTED)
                 + mono(x + 282, 98, sub, 9, DIM, anchor="end"))
        cnt, _ = counter(x + 56, 84, value, 24, b + 0.1)
        body.append(group(inner + cnt, b, dur=0.5, dy=12, dx=-6))
        x += 314
    total = sum(v for _, v, _ in LANGS)
    x0, bw = 28, w - 56
    body.append(group(t(x0, 154, "Languages across all my public repos", 12.5, "#B7C4D6", "600")
                      + mono(x0 + bw, 154, "notebooks excluded", 9.5, DIM, anchor="end"), 0.3, dur=0.5, dy=6))
    body.append(f'<defs><clipPath id="barclip"><rect x="{x0}" y="166" width="{bw}" height="16" rx="8"/></clipPath></defs>')
    body.append(rect(x0, 166, bw, 16, "#131C2B", rx=8))
    cx = x0
    for i, (name, v, col) in enumerate(LANGS):
        seg = bw * v / total
        body.append(f'<rect x="{cx:.1f}" y="166" width="0" height="16" fill="{col}" clip-path="url(#barclip)">'
                    f'{grow_width(seg, 0.45 + i*0.07, dur=0.9)}</rect>')
        cx += seg
    body.append(f'<g clip-path="url(#barclip)"><rect x="-150" y="166" width="150" height="16" fill="url(#sheen)" opacity="0">'
                f'<animate attributeName="x" values="-150;{bw}" dur="5.5s" begin="1.2s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0.5;0.5;0" keyTimes="0;0.08;0.85;1" dur="5.5s" '
                f'begin="1.2s" repeatCount="indefinite"/></rect></g>')
    for i, (name, v, col) in enumerate(LANGS):
        col_i, row = i % 4, i // 4
        px, py = x0 + col_i * 236, 208 + row * 26
        body.append(group(circle(px + 4, py - 4, 4.5, col) + t(px + 15, py, name, 11.5, TEXT)
                          + mono(px + 218, py, f"{100*v/total:.1f}%", 10.5, MUTED, anchor="end"),
                          0.95 + i * 0.05, dur=0.4, dy=5))
    base = 372
    body.append(group(mono(28, 272, "commits authored per year", 9.5, DIM)
                      + mono(w - 28, 272, f"{COMMITS} in total", 9.5, DIM, anchor="end"), 0.7, dur=0.5, dy=5))
    slot = (w - 56) / len(YEARS)
    body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" begin="0.65s" dur="0.4s" fill="freeze"/>'
                f'{line(28, base, w - 28, base, "#243449", 1)}</g>')
    mx = max(v for _, v in YEARS)
    for i, (label, v) in enumerate(YEARS):
        cx = 28 + slot * i + slot / 2
        bh = max(4, 74 * v / mx)
        b = 0.8 + i * 0.1
        body.append(f'<rect x="{cx-30:.1f}" y="{base-bh:.2f}" width="60" height="{bh:.2f}" rx="3" '
                    f'fill="{CYAN if v == mx else "#1E5F73"}" opacity="0">'
                    f'<animate attributeName="opacity" values="0;1" begin="{b:.2f}s" dur="0.35s" fill="freeze"/>'
                    f'<animate attributeName="height" from="0" to="{bh:.2f}" begin="{b:.2f}s" dur="0.6s" fill="freeze" {EASE}/>'
                    f'<animate attributeName="y" from="{base:.2f}" to="{base-bh:.2f}" begin="{b:.2f}s" dur="0.6s" fill="freeze" {EASE}/>'
                    f'</rect>')
        cnt, _ = counter(cx, base - bh - 8, v, 9, b + 0.2, fill=DIM, weight="400", anchor="middle", dur=0.7)
        body.append(group(cnt + mono(cx, base + 15, label, 9, MUTED, anchor="middle"), b + 0.15, dur=0.4, dy=4))
    return svg(w, h, card(w, h, 7, "GitHub Analytics", f"counted {GEN}", "".join(body)))

# =====================================================================
# 10. streak + heatmap
# =====================================================================
def streak_svg():
    w, h = 1000, 360
    body = []
    tiles = [("contributions", CONTRIB_TOTAL, "last 12 months", GREEN),
             ("active days", ACTIVE_DAYS, "out of 369", CYAN),
             ("longest streak", LONGEST, "days in a row", AMBER)]
    x = 28
    for i, (label, value, sub, col) in enumerate(tiles):
        b = 0.15 + i * 0.12
        inner = (rect(x, 58, 300, 64, "#0E1A2B", STROKE, rx=12)
                 + t(x + 56, 94, label, 11, MUTED)
                 + mono(x + 282, 94, sub, 9, DIM, anchor="end"))
        cnt, _ = counter(x + 18, 94, value, 24, b + 0.1)
        body.append(group(inner + cnt, b, dur=0.5, dy=12, dx=-6))
        x += 314

    cell, gap = 12.5, 4.2
    hx, hy = 28, 176
    levels = ["#131C2B", "#0E4429", "#006D32", "#26A641", "#39D353"]
    days = CONTRIB["days"]
    # grid: column per week, row per weekday, from the ISO date
    import datetime
    d0 = datetime.date.fromisoformat(CONTRIB["window"]["start"])
    wd0 = (d0.weekday() + 1) % 7  # Sunday = 0
    cells = []
    for date, n in days.items():
        d = datetime.date.fromisoformat(date)
        idx = (d - d0).days
        week = (idx + wd0) // 7
        wd = (d.weekday() + 1) % 7
        cells.append((week, wd, n))
    for i, (week, wd, n) in enumerate(sorted(cells)):
        lvl = 0 if n == 0 else (1 if n <= 1 else 2 if n <= 3 else 3 if n <= 6 else 4)
        b = 0.35 + week * 0.008
        body.append(f'<rect x="{hx + week*(cell+gap):.2f}" y="{hy + wd*(cell+gap):.2f}" width="{cell}" '
                    f'height="{cell}" rx="2.6" fill="{levels[lvl]}" opacity="0">'
                    f'<animate attributeName="opacity" values="0;1" begin="{b:.2f}s" dur="0.3s" fill="freeze"/></rect>')
    gw = (max(c[0] for c in cells) + 1) * (cell + gap)
    gh = 7 * (cell + gap)
    hid = uid("hw")
    body.append(f'<defs><clipPath id="{hid}"><rect x="{hx - 2}" y="{hy - 2}" width="{gw + 2}" '
                f'height="{gh}" rx="3"/></clipPath></defs>'
                f'<g clip-path="url(#{hid})"><rect x="-180" y="{hy}" width="180" height="{gh}" fill="url(#sheen)" opacity="0">'
                f'<animate attributeName="x" values="-180;{gw + 10:.0f}" dur="7s" begin="1.6s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0.5;0.5;0" keyTimes="0;0.08;0.9;1" dur="7s" begin="1.6s" '
                f'repeatCount="indefinite"/></rect></g>')
    # month labels
    seen = set()
    for week, wd, n in sorted(cells, key=lambda c: (c[0], c[1])):
        date = d0 + datetime.timedelta(days=week * 7 + wd - wd0)
        if date.day <= 7 and date.strftime("%b") not in seen:
            seen.add(date.strftime("%b"))
            body.append(mono(hx + week * (cell + gap), hy - 8, date.strftime("%b"), 8.6, DIM))
    body.append(group(mono(28, h - 22, "last 12 months · github.com/users/marwan-shamel1", 9.5, DIM), 1.2, dur=0.4, dy=4))
    lx = w - 28 - 5 * 26 - 44
    body.append(group(mono(lx - 8, h - 22, "less", 9.5, DIM, anchor="end")
                      + "".join(rect(lx + i * 26, h - 31, cell, cell, levels[i], rx=2.6) for i in range(5))
                      + mono(lx + 5 * 26 + 2, h - 22, "more", 9.5, DIM), 1.3, dur=0.4, dy=4))
    return svg(w, h, card(w, h, 8, "Contribution Streak", "last 12 months", "".join(body)))


# =====================================================================
# 11. about code card
# =====================================================================
def about_svg():
    w, h = 560, 330
    g = [defs_base(), rect(0, 0, w, h, "#0A111D", "#1C2A42", rx=14)]
    g.append(rect(0, 0, w, 34, "#0E1B2C", "#1C2A42", rx=14))
    g.append(rect(0, 22, w, 12, "#0E1B2C"))
    for i, col in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        g.append(circle(20 + i * 16, 17, 5, col))
    g.append(mono(w / 2, 21, "marwan-shamel.ts", 10, DIM, anchor="middle"))
    K, T, P, S, F = "#C792EA", "#EEFFFF", "#F07178", "#89DDFF", "#C3E88D"
    rows = [
        [("export class ", K), ("MarwanShamel", "#82AAFF"), (" implements ", K), ("Engineer {", T)],
        [],
        [("  readonly ", K), ("focus", P), (" = ", S), ('["arabic NLP", "RAG guardrails", "computer vision"];', F)],
        [("  readonly ", K), ("backend", P), (" = ", S), ('["Node.js", "Express", "Flask", "FastAPI"];', F)],
        [("  readonly ", K), ("data", P), (" = ", S), ('["MongoDB", "MySQL", "PostgreSQL"];', F)],
        [],
        [("  ", T), ("build", "#82AAFF"), ("(spec: Spec): Shipped {", T)],
        [("    return ", K), ("ship", "#82AAFF"), ("(spec, measure);", T)],
        [("  }", T)],
        [],
        [("  ", T), ("measure", "#82AAFF"), ("(before: Guess, after: Eval) {", T)],
        [("    return ", K), ("after", "#82AAFF"), (".grounded > before.grounded;", T)],
        [("  }", T)],
        [("}", T)],
    ]
    y = 62
    for row in rows:
        if not row:
            y += 10
            continue
        x = 22
        for text, colr in row:
            g.append(mono(x, y, text, 11.5, colr))
            x += len(text) * 11.5 * 0.60
        y += 17
    return svg(w, h, "".join(g))


# =====================================================================
# 12. current work
# =====================================================================
def current_svg():
    w, h = 1000, 206
    g = []
    items = [("arabic-medical-rag", "cited Arabic drug reference over 77 FDA labels", CYAN, "building"),
             ("Clinical-SaaS-system", "clinical SaaS backend, repository being set up", VIOLET, "starting")]
    y = 60
    for i, (name, desc, col, status) in enumerate(items):
        b = 0.2 + i * 0.15
        inner = (rect(28, y, w - 56, 54, "#0E1A2B", "#1A2740", rx=12)
                 + rect(28, y, 3, 54, col, rx=1.5)
                 + t(46, y + 22, name, 12.5, TEXT, "700", MONO)
                 + t(46, y + 40, desc, 10.5, MUTED))
        pw = 10 + len(status) * 6.4
        inner += (rect(w - 46 - pw, y + 18, pw, 18, "#0B1626", col, rx=9)
                  + t(w - 46 - pw / 2, y + 30.5, status, 8.2, col, "700", "middle", MONO)
                  + f'<circle cx="{w - 40 - pw:.1f}" cy="{y + 27}" r="2.4" fill="{col}">'
                  f'<animate attributeName="opacity" values="1;0.2;1" dur="2.4s" begin="{0.6 + i * 0.9:.2f}s" '
                  f'repeatCount="indefinite"/></circle>')
        g.append(group(inner, b, dur=0.5, dy=10))
        cid = uid("cu")
        g.append(f'<defs><clipPath id="{cid}"><rect x="28" y="{y}" width="{w-56}" height="54" rx="12"/></clipPath></defs>'
                 f'<g clip-path="url(#{cid})"><rect x="-160" y="{y}" width="160" height="54" fill="url(#sheen)" opacity="0">'
                 f'<animate attributeName="x" values="-160;1020" dur="6.5s" begin="{1.1 + i * 2.4:.2f}s" '
                 f'repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;0.32;0.32;0" keyTimes="0;0.08;0.6;1" dur="6.5s" '
                 f'begin="{1.1 + i * 2.4:.2f}s" repeatCount="indefinite"/></rect></g>')
        y += 62
    g.append(group(mono(28, h - 12, "military service completed 12/2026 · available now", 9.5, DIM), 0.6, dur=0.4, dy=4))
    return svg(w, h, card(w, h, 4, "Currently Building", "2026 →", "".join(g)))

# =====================================================================
# 13. what I bring
# =====================================================================
def services_svg():
    w, h = 1000, 250
    items = [("API design", "REST endpoints, JWT auth, validation, rate limits", CYAN, "nodedotjs"),
             ("Model serving", "Flask and FastAPI around a model, on CPU", VIOLET, "fastapi"),
             ("RAG and guardrails", "retrieval, citation, refusal and dose checks", GREEN, "huggingface"),
             ("Data modelling", "schemas, indexes, migrations, query shape", AMBER, "mongodb"),
             ("Computer vision", "detection, classification, diffusion models", PINK, "opencv"),
             ("Teaching", "15 programmes coordinated, 7 taught", SKY, "python")]
    cols, rows = 3, 2
    cw, chh = (w - 56 - 2 * 16) / cols, 88
    g = []
    for i, (title, desc, col, ic) in enumerate(items):
        r, c = divmod(i, cols)
        x = 28 + c * (cw + 16)
        y = 56 + r * (chh + 14)
        b = 0.15 + i * 0.09
        inner = (rect(x, y, cw, chh, "#0E1A2B", "#1A2740", rx=12)
                 + icon(ic, x + 18, y + 18, 22, col)
                 + t(x + 50, y + 34, title, 12, TEXT, "700")
                 + t(x + 18, y + 60, desc, 10, MUTED))
        g.append(group(inner, b, dur=0.5, dy=12))
    return svg(w, h, card(w, h, None, "What I Bring", "backend, models, data, teaching", "".join(g)))


# =====================================================================
# 14. architecture / pipeline
# =====================================================================
def architecture_svg():
    w, h = 1000, 260
    g = []
    stages = [("question", "Arabic question", "text or symptoms", CYAN),
              ("normalise", "normalise + link", "Arabic aliases, 242 names", VIOLET),
              ("retrieve", "retrieve", "BM25 + dense, 3,916 passages", SKY),
              ("guard", "guardrails", "dose check, refusal, emergency", AMBER),
              ("answer", "answer", "Qwen2.5-1.5B GGUF, cites a label", GREEN)]
    n = len(stages)
    boxw, gap = 168, 22
    total = n * boxw + (n - 1) * gap
    x0 = (w - total) / 2
    y = 96
    for i, (key, title, sub, col) in enumerate(stages):
        x = x0 + i * (boxw + gap)
        b = 0.2 + i * 0.18
        inner = (rect(x, y, boxw, 74, "#0E1A2B", "#243449", rx=12)
                 + mono(x + 14, y + 22, f"0{i+1}", 9, col, "700")
                 + t(x + 14, y + 42, title, 11.5, TEXT, "700")
                 + t(x + 14, y + 58, sub, 8.6, MUTED))
        g.append(group(inner, b, dur=0.5, dy=12))
        if i < n - 1:
            ax1, ax2 = x + boxw, x + boxw + gap
            g.append(f'<line x1="{ax1}" y1="{y+37}" x2="{ax2}" y2="{y+37}" stroke="#243449" stroke-width="1.5"'
                     f'{draw(0.4 + i*0.18, gap, 0.3)}')
            # a packet that travels the pipeline, forever
            g.append(f'<circle cx="{ax1}" cy="{y+37}" r="2.6" fill="{col}">'
                     f'<animate attributeName="cx" values="{ax1};{ax2}" dur="1.1s" begin="{1.4 + i*0.18:.2f}s" '
                     f'repeatCount="indefinite"/></circle>')
    g.append(group(mono(28, h - 18, "the layer that makes a 1.5B model usable: it cites a label, refuses what it cannot "
                                  "source, and escalates emergencies", 9.5, DIM), 1.2, dur=0.5, dy=4))
    return svg(w, h, card(w, h, None, "How The Medical RAG Works", "medrag-ar pipeline", "".join(g)))


# =====================================================================
# 15. learning
# =====================================================================
def learning_svg():
    w, h = 1000, 190
    items = [("B.Sc. Computer Science", "Helwan University · 2021–2025", "GPA 3.19, very good", CYAN),
             ("DEPI · AI and Data Science", "AWS Machine Learning Engineer · 05/2025", "Digital Egypt Pioneers", VIOLET),
             ("Huawei internship", "140 hours · 09/2024", "Seeds for the Future", GREEN),
             ("Egypt FWD", "web development track · 04/2023", "complete track", AMBER),
             ("iSchool", "instructor, semester two · 02/2025", "teaching", PINK)]
    cw = (w - 56 - 4 * 12) / 5
    g = []
    for i, (title, sub, note, col) in enumerate(items):
        x = 28 + i * (cw + 12)
        b = 0.15 + i * 0.09
        inner = (rect(x, 58, cw, 104, "#0E1A2B", "#1A2740", rx=12)
                 + rect(x, 58, cw, 3, col, rx=1.5))
        ty = 86
        for ln in wrap(title, cw - 24, 11)[:2]:
            inner += t(x + 14, ty, ln, 11, TEXT, "700")
            ty += 14
        for ln in wrap(sub, cw - 24, 9)[:2]:
            inner += t(x + 14, ty + 4, ln, 9, MUTED)
            ty += 12
        inner += mono(x + 14, 148, note, 8.4, col)
        g.append(group(inner, b, dur=0.5, dy=12))
    return svg(w, h, card(w, h, None, "Learning & Certifications", "from the CV", "".join(g)))


# =====================================================================
# 16. footer
# =====================================================================
def footer_svg():
    w, h = 1000, 96
    g = [defs_base(), rect(0, 0, w, h, "url(#bg)", STROKE, rx=14),
         rect(0.5, 0.5, w - 1, h - 1, "none", STROKE, rx=14)]
    fs = uid("fs")
    fband = w * 0.4
    g.append(f'<clipPath id="{fs}"><rect x="0" y="0" width="{w}" height="{h}" rx="14"/></clipPath>'
             f'<g clip-path="url(#{fs})"><rect x="{-fband:.0f}" y="0" width="{fband:.0f}" height="{h}" '
             f'fill="url(#sheen)" opacity="0.5">'
             f'<animate attributeName="x" values="{-fband:.0f};{w:.0f}" dur="5.6s" begin="0.7s" repeatCount="indefinite"/>'
             f'</rect></g>')
    g.append(f'<rect x="0" y="{h-2}" width="0" height="2" fill="url(#sweepg)">'
             f'<animate attributeName="width" values="0;{w};0" dur="6s" repeatCount="indefinite"/></rect>')
    g.append(t(28, 42, "Open to backend and applied-AI roles.", 13, TEXT, "600"))
    g.append(mono(28, 66, "Cairo, Egypt · portfolio, LinkedIn and Hugging Face below", 10, DIM))
    g.append(mono(w - 28, 42, "marwan-shamel1", 11, CYAN, "700", anchor="end", ls=1))
    g.append(mono(w - 28, 66, f"figures as of {GEN}", 9, DIM, anchor="end"))
    return svg(w, h, "".join(g))


# =====================================================================
def main():
    print("rendering assets")
    write("header.svg", header_svg())
    write("id-card.svg", id_card_svg())
    write("impact.svg", impact_svg())
    write("api.svg", api_svg())
    for p in PROJECTS:
        write(f"projects/{p['slug']}.svg", project_svg(p))
    write("career.svg", career_svg())
    write("tech-stack.svg", stack_svg())
    write("stats.svg", stats_svg())
    write("streak.svg", streak_svg())
    write("current.svg", current_svg())
    write("footer.svg", footer_svg())
    titles = [(1, "About Me", "who I am"), (3, "Selected Work", "6 projects"),
              (9, "Dig Deeper", "the long version"), (10, "Contribution Flow", "the snake"),
              (11, "Connect", "email, CV, links")]
    for n, label, right in titles:
        write(f"titles/{n:02d}.svg", title_svg(n, label, right))
    print("done")


if __name__ == "__main__":
    main()
