#!/usr/bin/env python3
"""Builds the README artwork in assets/ using the fonts, colours and pixel art of samin.me.

    pip install fonttools brotli && python3 scripts/build.py

Fonts (Pixelify Sans, Geist, Geist Mono) are licensed under the SIL Open Font License 1.1.
GitHub strips CSS and web fonts from READMEs, so text is converted to outlines.
Every image is written twice: <name>-dark.svg and <name>-light.svg.
"""
import json, re
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
SPR = json.loads((ROOT / "sprites.json").read_text())
W = 860

# ── Theme tokens (copied from the website's stylesheet) ─────────────────────
DARK = dict(bg="#14151c", card="#1e1f2a", border="#4f46c8", inner="#2b2957", shadow="#0b0c11", textshadow="#0b0c11",
    g1="#ffd700", g2="#f59e0b", fg="#dfe1e7", track="#12131a", trackb="#3b3890", s300="#cad5e2", s400="#90a1b9",
    s500="#8b95a7", s600="#7f899b", cyan="#00d2ef", cyan3="#53eafd", indigo="#7d87ff", line="#312c85", violet3="#c4b4ff",
    violet4="#a685ff", violet8="#5d0ec0", violet9="#2f0d68", yellow4="#fac800", yellow5="#edb200", yellow6="#cd8900",
    green="#05df72", em="#00d294", emb="#34d399", embg="#064e3b", blue3="#90c5ff", blue8="#193cb8", blue9="#162456",
    pink="#fb64b6", btn="#a3afc0", gold="#fbbf24", goldb="#854d0e", bcyan="#67e8f9", bcyanb="#1b6179",
    star="#dfe1e7", sky1="#14151c", sky2="#1d1e49", sky3="#2a2760", moon="#d5dded", mooncut="#14151c",
    m1="#2b2862", m2="#322f7c", b1="#14142e", b2="#181838")
LIGHT = dict(bg="#e6e7eb", card="#eeeff2", border="#6661c9", inner="#c9c9e4", shadow="#aeb0c2", textshadow="#d3cbbb",
    g1="#875400", g2="#744700", fg="#24252e", track="#d3d4dd", trackb="#9d9bd0", s300="#353847", s400="#474b5b",
    s500="#565b6c", s600="#5b6071", cyan="#0c5f78", cyan3="#0c566d", indigo="#4338ca", line="#a9a8d4", violet3="#5b21b6",
    violet4="#6527cc", violet8="#9b85de", violet9="#cfc5ee", yellow4="#805000", yellow5="#805000", yellow6="#7a4c00",
    green="#17663a", em="#07614a", emb="#0b7555", embg="#10825f", blue3="#1e45b8", blue8="#86a3dc", blue9="#bfd0ee",
    pink="#a81c5f", btn="#474b5b", gold="#7d4e00", goldb="#b98224", bcyan="#0c5f78", bcyanb="#4a9db5",
    star="#9a9cc4", sky1="#b5d0e6", sky2="#d5e1ea", sky3="#e2e6ea", moon="#f0b93a", mooncut="none",
    m1="#a3a5cf", m2="#9496c6", b1="#666a92", b2="#7579a0")
BARS = dict(hp=("#14532d", "#4ade80"), mp=("#1e3a8a", "#60a5fa"), xp=("#78350f", "#fbbf24"),
            str=("#7f1d1d", "#f87171"), int=("#4c1d95", "#a78bfa"))
CSS = """
.near{animation:w 25s linear infinite}.mid{animation:w 60s linear infinite}.far{animation:w 140s linear infinite}
@keyframes w{to{transform:translateX(-1200px)}}
.legs{animation:l .6667s steps(8,end) infinite}@keyframes l{to{transform:translateX(-384px)}}
.body{animation:b .33335s step-end infinite}@keyframes b{0%,to{transform:translateY(2px)}50%{transform:translateY(0)}}
.tw{animation:twinkle 3s ease-in-out infinite}@keyframes twinkle{0%,to{opacity:.9}50%{opacity:.2}}
.float{animation:f 2.8s ease-in-out infinite}@keyframes f{0%,to{transform:translateY(0)}50%{transform:translateY(-7px)}}
.idle{animation:i 1.2s steps(2,end) infinite}@keyframes i{0%,to{transform:translateY(0)}50%{transform:translateY(-3px)}}
.boat{animation:bo 1.6s ease-in-out infinite}@keyframes bo{0%,to{transform:translateY(0)}50%{transform:translateY(3px)}}
.wave{animation:wa 2.4s linear infinite}@keyframes wa{to{transform:translateX(40px)}}
.pulse{animation:p 2s ease-in-out infinite}@keyframes p{50%{opacity:.4}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""

# ── Text as outlines ────────────────────────────────────────────────────────
def load(name, wght):
    f = instantiateVariableFont(TTFont(ROOT / "fonts" / f"{name}.woff2"), {"wght": wght})
    return f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
FONTS = dict(pixel=load("PixelifySans", 400), mono=load("GeistMono", 500), sans=load("Geist", 400))

# Symbols the web fonts lack: paths in em/1000 units, y down, baseline at 0.
def star(r=330, cx=300, cy=-350):
    from math import sin, cos, pi
    return "M" + "L".join(f"{cx+(r if i%2==0 else r*.42)*sin(i*pi/5):.0f} {cy-(r if i%2==0 else r*.42)*cos(i*pi/5):.0f}" for i in range(10)) + "Z"
SYM = {
    "▶": "M60 -640L560 -350L60 -60Z", "▼": "M10 -600L590 -600L300 -100Z", "●": "M300 -590a240 240 0 1 0 1 0Z",
    "◆": "M300 -650L560 -350L300 -50L40 -350Z",
    "◈": "M300 -680L580 -350L300 -20L20 -350ZM300 -580L105 -350L300 -120L495 -350ZM300 -490L420 -350L300 -210L180 -350Z",
    "★": star(), "☆": star() + star(195), "─": "M0 -385H600V-315H0Z",
    "✓": "M60 -330L130 -400L240 -280L480 -620L560 -560L250 -130Z",
    "⬡": "M300 -650L555 -500V-200L300 -50L45 -200V-500ZM300 -565L120 -460V-240L300 -135L480 -240V-460Z",
    "⚔": "M0 -680H90L350 -360L440 -450L500 -390L440 -320L590 -130L510 -50L350 -240L280 -170L220 -230L290 -305L0 -600Z"
         "M600 -680H510L340 -470L395 -400L600 -600ZM245 -350L160 -450L100 -390L160 -320L10 -130L90 -50L250 -240L320 -170L335 -190L210 -310Z",
    "✉": "M0 -600H600V-100H0ZM60 -500V-160H540V-500L300 -300ZM100 -545L300 -380L500 -545Z",
    "⚑": "M80 -700H150V0H80ZM170 -680L560 -500L170 -320Z",
    "⚙": "M240 -680H360V-590L430 -560L495 -625L575 -545L510 -480L540 -410H630V-290H540L510 -220L575 -155L495 -75L430 -140L360 -110V-20H240V-110L170 -140L105 -75L25 -155L90 -220L60 -290H-30V-410H60L90 -480L25 -545L105 -625L170 -560L240 -590ZM200 -450V-250H400V-450Z",
    "▤": "M0 -620H270L300 -590L330 -620H600V-120H330L300 -90L270 -120H0ZM60 -560V-180H265V-560ZM335 -560V-180H540V-560Z",
    "♛": "M120 -680H480V-620H600V-420H470L350 -290V-160H450V-80H150V-160H250V-290L130 -420H0V-620H120ZM60 -560V-480H120V-560ZM480 -560V-480H540V-560Z",
    "☠": "M100 -680H500V-600H560V-330H470V-180H130V-330H40V-600H100ZM150 -530V-400H260V-530ZM340 -530V-400H450V-530Z",
    "✝": "M250 -680H350V-520H480V-420H350V-60H250V-420H120V-520H250Z",
}
def measure(s, size, font="mono", track=0):
    _, cmap, hm = FONTS[font]
    return sum((600 if c in SYM else hm[cmap[ord(c)]][0]) * size / 1000 + track for c in s) - track

def text(x, y, s, size, fill, font="mono", track=0, anchor="start", shadow=None, cls=""):
    gs, cmap, hm = FONTS[font]
    w = measure(s, size, font, track)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    k, d = size / 1000, []
    for c in s:
        if c in SYM:
            d.append(sym_path(SYM[c], x, y, k)); adv = 600
        else:
            pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
            gs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            d.append(pen.getCommands()); adv = hm[cmap[ord(c)]][0]
        x += adv * k + track
    # Symbols rely on evenodd for holes; font outlines may overlap and need nonzero.
    sy = "".join(p for p, c in zip(d, s) if c in SYM); fo = "".join(p for p, c in zip(d, s) if c not in SYM)
    def draw(f, extra=""):
        return (f'<path{extra} fill="{f}" d="{fo}"/>' if fo else "") + (f'<path{extra} fill="{f}" fill-rule="evenodd" d="{sy}"/>' if sy else "")
    c = f' class="{cls}"' if cls else ""
    return (draw(shadow, ' transform="translate(2 2)"') if shadow else "") + draw(fill, c)

def sym_path(p, x, y, k):
    out = []
    for cmd, args in re.findall(r"([MLHVZa])([^MLHVZa]*)", p):
        n = [float(v) for v in args.split()]
        if cmd in "ML": n = [x + n[0] * k, y + n[1] * k]
        elif cmd == "H": n = [x + n[0] * k]
        elif cmd == "V": n = [y + n[0] * k]
        elif cmd == "a": n = [n[0] * k, n[1] * k, *n[2:5], n[5] * k, n[6] * k]
        out.append(cmd + " ".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in n))
    return "".join(out)

def wrap(s, size, width, font="sans"):
    lines, cur = [], ""
    for w in s.split():
        t = f"{cur} {w}".strip()
        if cur and measure(t, size, font) > width: lines.append(cur); cur = w
        else: cur = t
    return lines + [cur]
def para(x, y, s, size, fill, width, lh=24):
    ls = wrap(s, size, width)
    return "".join(text(x, y + i * lh, l, size, fill, "sans") for i, l in enumerate(ls)), len(ls) * lh

# ── Components ──────────────────────────────────────────────────────────────
def rect(x, y, w, h, fill, stroke=None, sw=1, op=None, extra=""):
    if stroke: x, y, w, h = x + sw / 2, y + sw / 2, w - sw, h - sw
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "")
            + (f' fill-opacity="{op}"' if op is not None else "") + extra + "/>")
def box(t, x, y, w, h):
    return rect(x + 4, y + 4, w, h, t["shadow"]) + rect(x, y, w, h, t["card"], t["border"], 3) + rect(x + 3, y + 3, w - 6, h - 6, "none", t["inner"], 1)
def bar(t, x, y, w, pct, kind):
    return rect(x, y, w, 14, t["track"], t["trackb"], 2) + rect(x + 2, y + 2, (w - 4) * pct / 100, 10, f"url(#{kind})")
def chips(t, x, y, items, width):
    out, cx, cy = "", x, y
    for s in items:
        w = measure(s, 14) + 18
        if cx + w > x + width: cx, cy = x, cy + 36
        out += rect(cx, cy, w, 28, t["violet9"], t["violet8"], 1, .4) + text(cx + 9, cy + 19, s, 14, t["violet3"])
        cx += w + 8
    return out, cy + 28 - y
def gold(x, y, s, size, t, font="mono", **k):
    return text(x, y, s, size, "url(#gold)", font, shadow=t["textshadow"], **k)
def icon(name, x, y, size, color):
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{SPR[name]}</svg>')
def sprite(name, x, y, w, h, vw, vh, cls=""):
    return f'<g class="{cls}"><svg x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" viewBox="0 0 {vw} {vh}" shape-rendering="crispEdges">{SPR[name]}</svg></g>'
def themed(s, t):
    for k, v in {"--sky-star": "star", "--mountain-1": "m1", "--mountain-2": "m2", "--building-1": "b1", "--building-2": "b2"}.items():
        s = s.replace(f"var({k})", "none" if k == "--sky-star" and t is LIGHT else t[v])
    return s

def save(name, w, h, label, draw):
    for mode, t in (("dark", DARK), ("light", LIGHT)):
        body = draw(t)
        grads = f'<linearGradient id="gold" x2="1" y2="1"><stop stop-color="{t["g1"]}"/><stop offset="1" stop-color="{t["g2"]}"/></linearGradient>'
        grads += f'<linearGradient id="sky" x2="0" y2="1"><stop stop-color="{t["sky1"]}"/><stop offset=".6" stop-color="{t["sky2"]}"/><stop offset="1" stop-color="{t["sky3"]}"/></linearGradient>'
        grads += '<linearGradient id="river" x2="0" y2="1"><stop stop-color="#1d4ed8"/><stop offset=".6" stop-color="#1e3a8a"/><stop offset="1" stop-color="#172554"/></linearGradient>'
        grads += "".join(f'<linearGradient id="{k}"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>' for k, (a, b) in BARS.items())
        css = f"<style>{CSS}</style>" if 'class="' in body or "animation:" in body else ""
        grads = "".join(g for g in re.findall(r"<linearGradient.*?</linearGradient>", grads) if f'url(#{re.search(chr(34)+"(.*?)"+chr(34), g).group(1)})' in body)
        (OUT / f"{name}-{mode}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}" role="img">'
            f"<title>{escape(label)}</title>{css}<defs>{grads}</defs>{body}</svg>\n")

# ── Images ──────────────────────────────────────────────────────────────────
def world(t, y):
    """The scrolling pixel-art world with the walking hero, 175px tall."""
    layer = lambda n, c: f'<g class="{c}">{themed(SPR[n], t)}<g transform="translate(1200 0)">{themed(SPR[n], t)}</g></g>'
    walker = "".join(f'<g class="{c}"><svg width="{w}" height="72" viewBox="0 0 {w//2} 36" shape-rendering="crispEdges">{SPR[n]}</svg></g>'
                     for n, c, w in (("legs_back", "legs", 384), ("body", "body", 48), ("legs_front", "legs", 384)))
    return (f'<svg y="{y}" width="{W}" height="175">{rect(0, 0, W, 175, "url(#sky)")}{themed(SPR["stars"], t)}'
            f'<circle cx="720" cy="32" r="20" fill="{t["moon"]}" opacity=".75"/><circle cx="728" cy="26" r="16" fill="{t["mooncut"]}"/>'
            f'{layer("mountains","far")}{layer("city","mid")}{layer("ground","near")}<svg x="86" y="91" width="48" height="72">{walker}</svg></svg>')

def hero(t):
    o = rect(0, 0, W, 905, t["bg"])
    for i, (x, y, r) in enumerate([(60,40,1),(190,90,1.5),(300,30,1),(560,50,1),(690,110,1.5),(800,60,1),(20,220,1),(835,300,1.5),(25,480,1.5),(840,560,1),(18,660,1),(700,30,1),(110,150,1)]):
        o += f'<circle class="tw" style="animation-delay:{i*.3:.1f}s" cx="{x}" cy="{y}" r="{r}" fill="{t["star"]}"/>'
    c = W / 2
    o += text(c, 56, "▶ PLAYER ONE — SELECT CHARACTER", 18, t["cyan"], track=1.8, anchor="middle")
    o += gold(c, 128, "SAMIN SHARAR", 60, t, "pixel", track=2.4, anchor="middle")
    o += text(c, 170, "── Welcome to my world ──", 16, t["indigo"], track=1.6, anchor="middle")
    X, Y = 46, 204
    o += box(t, X, Y, 768, 490)
    o += sprite("hero", X + 50, Y + 32, 96, 144, 24, 36, "float")
    o += box(t, X + 35, Y + 194, 126, 194)
    m = X + 98
    for i, (k, v, col) in enumerate([("CLASS", "Full Stack", t["cyan3"]), ("GUILD", "Dhaka, BD", t["violet3"])]):
        o += text(m, Y + 224 + i * 56, k, 14, t["s500"], anchor="middle") + text(m, Y + 250 + i * 56, v, 16, col, anchor="middle")
    o += text(m, Y + 336, "LVL", 14, t["s500"], anchor="middle") + text(m, Y + 367, "7", 20, "url(#gold)", anchor="middle")
    x, w = X + 193, 540
    o += text(x, Y + 55, "◆ CHARACTER STATS", 18, "url(#gold)")
    for i, (k, v, p, kind) in enumerate([("HP", "100/100", 100, "hp"), ("MP", "87/100", 87, "mp"), ("XP", "LVL 7", 80, "xp")]):
        y = Y + 88 + i * 60
        o += text(x, y, k, 16, t["s400"]) + text(x + w, y, v, 16, t["s500"], anchor="end") + bar(t, x, y + 12, w, p, kind)
    o += rect(x, Y + 256, w, 2, t["line"])
    o += text(x, Y + 292, "Building products that scale — from concept to deployment.", 16, t["s300"], "sans")
    for i, (k, v, d) in enumerate([("INT", "S", "Tech Breadth"), ("DEX", "A+", "Dev Speed"), ("CHA", "A+", "Collaboration")]):
        bx = x + i * 184
        o += box(t, bx, Y + 320, 172, 96)
        o += text(bx + 86, Y + 346, k, 14, t["s500"], anchor="middle") + text(bx + 86, Y + 375, v, 20, "url(#gold)", anchor="middle") + text(bx + 86, Y + 401, d, 14, t["s600"], anchor="middle")
    o += rect(x, Y + 430, 300, 40, t["embg"], t["emb"], 2, .25)
    o += f'<circle class="pulse" cx="{x+18}" cy="{Y+450}" r="4" fill="{t["emb"]}"/>' + text(x + 33, Y + 455, "AVAILABLE FOR NEW QUESTS ▶", 16, t["em"])
    return o + world(t, 730)

def heading(name, top, title, sub, color):
    def d(t):
        return (text(W / 2, 34, top, 18, t[color], track=1.8, anchor="middle") + gold(W / 2, 82, title, 40, t, "pixel", track=1.6, anchor="middle")
                + text(W / 2, 116, sub, 16, t["s500"], track=1.6, anchor="middle"))
    save(f"heading-{name}", W, 130, f"{title}: {sub}", d)

BACKSTORY = ("Senior Software Engineer with 7+ years of experience building web applications across fintech, e-commerce, hotel/hospitality, and SaaS domains. "
    "Passionate about clean architecture, exceptional user experiences, and cross-functional team collaboration. I've led frontend teams, acted as Scrum Master, "
    "and shipped products end-to-end — from ideation to production.")
TRAITS = [("code", "violet4", "FULL-STACK EXPERTISE", "Frontend-first engineer with deep knowledge of backend and infrastructure."),
    ("rocket", "cyan", "PRODUCT MINDSET", "Led projects end-to-end — from ideation and architecture to deployment."),
    ("users", "pink", "TEAM LEADERSHIP", "Led cross-functional teams as Scrum Master and Senior Engineer."),
    ("zap", "violet4", "PERFORMANCE FOCUS", "Obsessed with fast, optimized user experiences through code splitting and caching.")]
def profile(t):
    o = box(t, 0, 0, 856, 200) + text(30, 46, "▶ BACKSTORY", 18, t["yellow5"]) + para(30, 84, BACKSTORY, 16, t["s400"], 796, 26)[0]
    for i, (ic, col, h, d) in enumerate(TRAITS):
        x, y = (i % 2) * 436, 220 + (i // 2) * 156
        o += box(t, x, y, 420, 138) + rect(x + 22, y + 20, 40, 40, t["bg"], t["line"], 1) + icon(ic, x + 33, y + 31, 18, t[col])
        o += text(x + 78, y + 46, h, 18, "url(#gold)") + para(x + 22, y + 88, d, 16, t["s400"], 376, 25)[0]
    return o

QUESTS = [
    ("mians", 3, "Jan 2023 — Present", "5,000", "Mians", "Project Manager", "Next.js React.js Express.js MongoDB Docker SQL WordPress Supabase Tailwind_CSS Figma"),
    ("adventure-dhaka", 3, "Feb 2025 — Mar 2026", "3,500", "Adventure Dhaka Limited", "Software Engineer, Scrum Master", "Next.js Tailwind_CSS tRPC Zod Zustand Jira GitHub"),
    ("becho", 3, "Jan 2024 — Dec 2024", "4,000", "Becho Ltd", "Senior Software Engineer", "SvelteKit Tailwind_CSS Zod GitHub Linear"),
    ("felicity", 2, "Apr 2020 — Dec 2022", "10,000", "Felicity Digital", "Senior Software Engineer", "JavaScript Next.js Nest.js Ant_Design CSS/SCSS GitHub Figma"),
    ("elo", 1, "Mar 2019 — Mar 2020", "2,500", "ELO", "Full Stack Developer", "React.js Firebase Firestore Angular JavaScript Material_UI GitLab Adobe_XD"),
    ("dsp", 1, "Jan 2018 — Jul 2018", "1,000", "Digital Swiss Partners DSP SA", "Researcher in Cryptocurrency (Intern)", "Google_Docs Google_Sheets"),
]
def quest(slug, stars, dates, xp, name, role, tech):
    items = [s.replace("_", " ") for s in tech.split()]
    h = 210 + chips(DARK, 26, 0, items, 800)[1]
    def d(t):
        live = "Present" in dates
        o = box(t, 0, 0, 856, h - 6) + rect(3, 56, 850, 2, t["line"])
        st = "▶ ONGOING" if live else "✓ COMPLETE"
        o += text(26, 35, st, 16, t["cyan"] if live else t["green"])
        sx = 26 + measure(st, 16)
        o += rect(sx + 14, 22, 1.5, 16, t["s600"]) + text(sx + 30, 35, "★" * stars + "☆" * (3 - stars), 16, t["yellow5"])
        xs = f"+{xp} XP"
        o += text(830, 35, xs, 16, t["yellow4"], anchor="end") + text(830 - measure(xs, 16) - 18, 35, dates, 16, t["s500"], anchor="end")
        o += gold(26, 98, name, 24, t) + text(26, 126, role, 16, t["cyan"])
        o += rect(26, 146, 804, 1, t["line"], op=.6) + text(26, 174, "⬡ REWARDS EARNED", 16, t["yellow6"])
        return o + chips(t, 26, 188, items, 800)[0]
    save(f"quest-{slug}", W, h, f"{name}, {role}, {dates}, +{xp} XP. {', '.join(items)}", d)

def total(t):
    return (box(t, 0, 0, 856, 130) + text(428, 38, "TOTAL XP ACCUMULATED", 16, t["s500"], anchor="middle", track=1.6)
        + gold(428, 74, "26,000 XP", 26, t, anchor="middle") + text(428, 106, "▶ ACHIEVEMENT UNLOCKED: VETERAN ENGINEER", 16, t["green"], anchor="middle"))

ARTIFACTS = [
    ("shei-hoise", "Shei Hoise", "Multi-tenant e-commerce platform for social-commerce sellers, with isolated storefronts, built-in ad tracking and automated courier fulfillment.", "Next.js Supabase PostgreSQL Docker Tailwind_CSS"),
    ("fintech", "Fintech Platform", "Full-scale fintech app built from MVP at Felicity Digital.", "Next.js Nest.js PostgreSQL Figma"),
    ("chauffeur", "Luxury Chauffeur Car", "Booking platform for an Australian chauffeur service, with fleet selection, fixed pricing and live flight tracking for airport transfers.", "Next.js Tailwind_CSS"),
    ("pawfect", "Pawfect", "Pet e-commerce business I founded and built from the ground up, including the full branding: logo, color palette, typography, web design and social media.", "Figma React.js Express.js MongoDB"),
    ("marketplace", "Multivendor Marketplace", "Marketplace and business management platform with independent vendor dashboards, a central admin and one checkout across vendors.", "Next.js React Nest.js PostgreSQL Tailwind_CSS"),
    ("sales-agent", "Pet Store Sales Agent", "Bilingual AI chat assistant that recommends real products, quotes exact prices and places cash-on-delivery orders, with all the money math done in code.", "Gemini React Node.js MongoDB Zod"),
]
def artifact(i, slug, name, desc, tech):
    items = [s.replace("_", " ") for s in tech.split()]
    def d(t):
        X = 4
        o = box(t, X, 4, 416, 340) + rect(X + 3, 50, 410, 2, t["line"])
        o += text(X + 22, 33, "◈", 16, t["violet4"]) + rect(X + 44, 20, 1.5, 16, t["s600"]) + text(X + 58, 33, f"ARTIFACT {i}", 16, t["s500"])
        o += gold(X + 22, 90, name, 20, t) + para(X + 22, 124, desc, 16, t["s400"], 374, 25)[0]
        o += rect(X + 22, 218, 372, 1, t["line"], op=.6) + text(X + 22, 246, "⬡ FORGED WITH", 16, t["yellow6"])
        return o + chips(t, X + 22, 260, items, 376)[0]
    save(f"artifact-{slug}", 430, 352, f"Artifact {i}: {name}. {desc} Forged with {', '.join(items)}", d)

def button(name, label, kind="", w=None):
    """w=None hugs the label; otherwise a fixed-width cell that lines up under the artifact cards."""
    bw = (w - 10) if w else measure(label, 16) + 38
    def d(t):
        col, bd = {"": (t["btn"], t["border"]), "gold": (t["gold"], t["goldb"]), "cyan": (t["bcyan"], t["bcyanb"]), "off": (t["s500"], t["line"])}[kind]
        x = 4 if w else 0
        if kind == "off":
            return rect(x, 1, bw, 44, "none", bd, 2, extra=' stroke-dasharray="6 4"') + text(x + bw / 2, 28, label, 14, col, anchor="middle")
        return rect(x + 3, 4, bw, 44, t["shadow"]) + rect(x, 1, bw, 44, t["card"], bd, 2) + text(x + bw / 2, 28.5, label, 16, col, anchor="middle")
    save(f"btn-{name}", w or round(bw + 4), 60 if w else 49, label.strip("◈⚔✉▤▶ "), d)

def river(t):
    w, h = 428, 300
    s = rect(0, 0, w, h, "url(#sky)") + f'<circle cx="366" cy="50" r="19" fill="{t["moon"]}" opacity=".8"/>'
    wy = h * .66
    s += rect(0, wy, w, h - wy, "url(#river)") + rect(0, wy, w, 3, "#0b0b1a")
    s += '<g class="wave">' + "".join(rect(x, wy + 3, 10, 28, "#93c5fd", op=.35) + rect(x + 22, wy + 17, 10, 28, "#60a5fa", op=.25) for x in range(98, 300, 40)) + "</g>"
    by, bh, bw = h * .48, h * .52, w * .32
    for x, edge in ((0, bw - 3), (w - bw, w - bw)):
        for a, b, c in ((0, .05, "#22c55e"), (.05, .4, "#15803d"), (.4, .45, "#0f3a0f"), (.45, 1, "#5b3416")): s += rect(x, by + bh * a, bw, bh * (b - a) + .5, c)
        s += rect(x, by, bw, 3, "#0b0b1a") + rect(edge, by, 3, bh, "#0b0b1a")
    sw, sh = w * .09, w * .12
    for i, (l, b, n) in enumerate([(4.5, 43, "missionary"), (14, 43, "missionary"), (23.5, 43, "missionary"), (2, 33, "cannibal"), (11.5, 33, "cannibal"), (21, 33, "cannibal")]):
        s += sprite(n, w * l / 100, h * (1 - b / 100) - sh, sw, sh, 12, 16, "idle")
    s += sprite("boat", w * .36, h * .92 - 28, 112, 28, 24, 6, "boat") + text(14, 28, "▶ PRESS START", 14, t["cyan3"], cls="pulse")
    x = 456
    o = box(t, 0, 0, 856, h + 6) + f'<svg x="3" y="3" width="{w}" height="{h}">{s}</svg>' + rect(w + 3, 3, 2, h, t["line"])
    o += text(x, 44, "⚑ QUEST BRIEFING", 16, t["yellow6"])
    o += para(x, 80, "Ferry 3 missionaries and 3 cannibals across the river in a boat that holds two. If the cannibals ever outnumber the missionaries on a bank, it's game over.", 16, t["s400"], 376, 25)[0]
    for i, (k, v) in enumerate([("DIFFICULTY", "★★☆"), ("PARTY", "3 ✝ + 3 ☠"), ("BEST RUN", "11 MOVES")]):
        bx = x + i * 126
        o += rect(bx, 170, 118, 62, t["card"], t["line"], 1) + text(bx + 59, 194, k, 14, t["s500"], anchor="middle") + text(bx + 59, 219, v, 16, "url(#gold)", anchor="middle")
    return o + rect(x + 3, 249, 370, 42, t["shadow"]) + rect(x, 246, 370, 42, t["card"], t["goldb"], 2) + text(x + 185, 272.5, "▶ ACCEPT QUEST", 16, t["gold"], anchor="middle")

def stats(t):
    o = box(t, 0, 0, 512, 592) + text(28, 46, "▶ SKILL PROFICIENCY", 18, t["cyan"])
    y = 88
    for title, kind, rows in (("FRONTEND MAGIC", "hp", [("React / Next.js", 95), ("CSS / Tailwind CSS", 93), ("TypeScript", 90), ("SvelteKit", 82)]),
                              ("BACKEND SORCERY", "mp", [("Node.js / Express", 85), ("MongoDB / MySQL", 82), ("Nest.js", 78), ("Docker / Linux", 70)])):
        o += text(28, y, f"── {title} ──", 16, t["yellow5"]); y += 34
        for k, v in rows:
            o += text(28, y, k, 16, t["s400"]) + text(484, y, f"{v}/100", 16, t["s500"], anchor="end") + bar(t, 28, y + 9, 456, v, kind); y += 50
        y += 14
    X = 532
    o += box(t, X, 0, 324, 372) + text(X + 24, 42, "▶ ATTRIBUTES", 18, t["yellow5"])
    for i, (k, v, d, kind) in enumerate([("STR", 90, "Output Quality", "xp"), ("INT", 92, "Tech Breadth", "int"), ("DEX", 87, "Dev Speed", "xp"), ("WIS", 88, "Leadership", "str"), ("CHA", 90, "Collaboration", "mp")]):
        y = 76 + i * 60
        o += text(X + 24, y, k, 16, t["yellow4"]) + text(X + 62, y, d, 14, t["s600"]) + text(X + 300, y, str(v), 16, t["s500"], anchor="end") + bar(t, X + 24, y + 10, 276, v, kind)
    o += box(t, X, 388, 324, 204) + text(X + 24, 424, "▶ CURRENTLY EQUIPPED", 18, t["yellow5"])
    for i, k in enumerate("Next.js TypeScript React Tailwind Node.js Docker MongoDB Figma".split()):
        x, y = X + 24 + (i % 2) * 141, 440 + (i // 2) * 35
        o += rect(x, y, 135, 30, t["violet9"], t["violet8"], 1, .4) + text(x + 67.5, y + 20, k, 14, t["violet3"], anchor="middle")
    o += box(t, 0, 612, 856, 152) + text(28, 650, "▶ ACHIEVEMENTS", 18, t["yellow5"])
    for i, (yr, n) in enumerate([("2023", "Google UX Design"), ("2026", "Anthropic Education, Claude 101")]):
        x = 28 + i * 406
        o += rect(x, 668, 394, 76, t["blue9"], t["blue8"], 1, .3) + text(x + 14, 692, f"{yr} · CERTIFIED", 14, t["s500"])
        o += text(x + 380, 692, "♛ RARE BADGE", 14, t["yellow5"], anchor="end") + text(x + 14, 724, n, 16, t["blue3"])
    return o

def main():
    OUT.mkdir(exist_ok=True)
    save("hero", W, 905, "Samin Sharar — Full Stack engineer, Dhaka, Bangladesh, level 7", hero)
    heading("profile", "◈ CHARACTER PROFILE ◈", "PLAYER INFO", "THE HERO BEHIND THE KEYBOARD", "cyan")
    heading("quests", "⚔ QUEST LOG ⚔", "COMPLETED QUESTS", "6 QUESTS COMPLETED — ALL OBJECTIVES MET", "yellow5")
    heading("artifacts", "◆ ARTIFACTS ◆", "NOTABLE ITEMS CRAFTED", "6 ARTIFACTS FORGED — INSPECT TO VIEW", "violet4")
    heading("river", "! SIDE QUEST UNLOCKED !", "RIVER CROSSING", "TAKE A BREAK — SOLVE A CLASSIC", "cyan")
    heading("stats", "⚙ SYSTEM MENU", "CHARACTER STATS", "SKILLS, ATTRIBUTES AND EQUIPMENT", "violet4")
    heading("activity", "▶ LIVE FEED", "GITHUB ACTIVITY", "XP EARNED IN THE FIELD", "yellow5")
    heading("contact", "◆ MISSION BOARD ◆", "SEND A MESSAGE", "HERO IS AVAILABLE — POST YOUR MISSION BELOW", "cyan")
    save("profile", W, 520, BACKSTORY, profile)
    for q in QUESTS: quest(*q)
    save("total-xp", W, 136, "Total XP: 26,000. Achievement unlocked: Veteran Engineer", total)
    for i, a in enumerate(ARTIFACTS, 1): artifact(i, *a)
    save("river", W, 312, "Play River Crossing", river)
    save("stats", W, 770, "Skill proficiency, attributes, equipment and achievements", stats)
    save("world", W, 175, "Pixel-art hero walking through a night city", lambda t: world(t, 0))
    button("adventure", "⚔ BEGIN ADVENTURE", "gold"); button("chronicles", "▤ CHRONICLES", "cyan")
    button("message", "✉ MESSAGE"); button("play", "▶ PLAY")
    button("live", "◈ LIVE SITE", "cyan", 215); button("case", "◈ CASE STUDY", "cyan", 215)
    button("case-wide", "◈ CASE STUDY", "cyan", 430); button("brand", "◈ BRAND BOOK (PDF)", "cyan", 430)
    button("build", "◈ READ THE BUILD", "cyan", 430); button("none", "NO PUBLIC LINK", "off", 430)
    button("email", "✉ EMAIL", "gold"); button("portfolio", "◈ SAMIN.ME", "cyan"); button("linkedin", "LINKEDIN", "cyan")
    for n in ("github", "x", "threads", "codepen"): button(n, n.upper())
    button("stackoverflow", "STACK OVERFLOW")

if __name__ == "__main__":
    main()
