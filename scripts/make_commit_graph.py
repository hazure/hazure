#!/usr/bin/env python3
"""Generate commit activity line chart SVGs (810x405, 2:1) for hazure profile."""
import json, urllib.request, datetime, os

URL = "https://github-contributions-api.jogruber.de/v4/hazure?y=last"
with urllib.request.urlopen(URL, timeout=30) as r:
    data = json.loads(r.read().decode())

contribs = data["contributions"][-90:]  # last 90 days
counts = [c["count"] for c in contribs]
dates = [c["date"] for c in contribs]
# 7-day rolling average
smooth = []
for i in range(len(counts)):
    window = counts[max(0, i-6):i+1]
    smooth.append(sum(window)/len(window))

W, H = 1000, 500
PAD_L, PAD_R, PAD_T, PAD_B = 48, 24, 44, 36
plot_w, plot_h = W-PAD_L-PAD_R, H-PAD_T-PAD_B
ymax = max(max(smooth), 1) * 1.15

def points(vals):
    pts = []
    for i, v in enumerate(vals):
        x = PAD_L + plot_w * i / (len(vals)-1)
        y = PAD_T + plot_h * (1 - v/ymax)
        pts.append((x, y))
    return pts

pts = points(smooth)
line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
area = f"{PAD_L},{PAD_T+plot_h} " + line + f" {PAD_L+plot_w},{PAD_T+plot_h}"

def make(theme):
    if theme == "dark":
        bg, fg, grid, accent = "#0d1117", "#e6edf3", "#30363d", "#58a6ff"
    else:
        bg, fg, grid, accent = "#ffffff", "#1f2328", "#d1d9e0", "#0969da"
    # y gridlines: 4
    grid_svg = ""
    for i in range(5):
        val = ymax * i / 4
        y = PAD_T + plot_h * (1 - i/4)
        grid_svg += f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{PAD_L+plot_w}" y2="{y:.1f}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 4" opacity="0.7"/>'
        grid_svg += f'<text x="{PAD_L-8}" y="{y+4:.1f}" font-size="11" fill="{fg}" opacity="0.65" text-anchor="end" font-family="Segoe UI, Helvetica, Arial, sans-serif">{val:.0f}</text>'
    # x labels: first, middle, last date
    xlabels = ""
    for idx in (0, len(dates)//2, len(dates)-1):
        x = PAD_L + plot_w * idx / (len(dates)-1)
        anchor = "start" if idx == 0 else ("end" if idx == len(dates)-1 else "middle")
        xlabels += f'<text x="{x:.1f}" y="{H-12}" font-size="11" fill="{fg}" opacity="0.65" text-anchor="{anchor}" font-family="Segoe UI, Helvetica, Arial, sans-serif">{dates[idx]}</text>'
    total = sum(counts)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<rect width="{W}" height="{H}" rx="8" fill="{bg}"/>
<text x="{PAD_L}" y="28" font-size="16" font-weight="600" fill="{fg}" font-family="Segoe UI, Helvetica, Arial, sans-serif">Commit Activity (last 90 days, 7-day average)</text>
<text x="{W-PAD_R}" y="28" font-size="13" fill="{fg}" opacity="0.75" text-anchor="end" font-family="Segoe UI, Helvetica, Arial, sans-serif">{total} contributions</text>
{grid_svg}
<polygon points="{area}" fill="{accent}" opacity="0.18"/>
<polyline points="{line}" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
{xlabels}
</svg>'''
    return svg

outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
os.makedirs(outdir, exist_ok=True)
for theme in ("dark", "light"):
    path = os.path.join(outdir, f"commit-graph-{theme}.svg")
    with open(path, "w") as f:
        f.write(make(theme))
    print(path, os.path.getsize(path))

# --- 3D language pie chart ---
import math, urllib.request as _u
LANG_COLORS = {"Python":"#3572A5","Shell":"#89e051","Makefile":"#427819","HTML":"#e34c26",
  "JavaScript":"#f1e05a","TypeScript":"#3178c6","Go":"#00ADD8","Kotlin":"#A97BFF",
  "Java":"#b07219","C":"#555555","C++":"#f34b7d","Rust":"#dea584","CSS":"#663399"}
def fetch_languages():
    req = _u.Request("https://api.github.com/users/hazure/repos?per_page=100",
                     headers={"Accept":"application/vnd.github+json","User-Agent":"hazure-profile"})
    repos = json.loads(_u.urlopen(req, timeout=30).read().decode())
    totals = {}
    for repo in repos:
        if repo.get("fork"): continue
        r = _u.Request(repo["languages_url"],
                       headers={"Accept":"application/vnd.github+json","User-Agent":"hazure-profile"})
        langs = json.loads(_u.urlopen(r, timeout=30).read().decode())
        for k, v in langs.items(): totals[k] = totals.get(k, 0) + v
    return totals

def shade(hex_color, f=0.65):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return f"#{int(r*f):02x}{int(g*f):02x}{int(b*f):02x}"

def lighten(hex_color, f=1.35):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return f"#{min(255,int(r*f)):02x}{min(255,int(g*f)):02x}{min(255,int(b*f)):02x}"

def make_pie(theme, totals):
    PW, PH = 440, 220
    bg = "#0d1117" if theme == "dark" else "#ffffff"
    fg = "#e6edf3" if theme == "dark" else "#1f2328"
    muted = "#8b949e" if theme == "dark" else "#59636e"
    total = sum(totals.values()) or 1
    items = sorted(totals.items(), key=lambda kv: -kv[1])[:6]
    cx, cy, rx, ry, depth = 116, 96, 96, 52, 26
    def slice_path(a0d, a1d, cy_):
        a0, a1 = math.radians(a0d), math.radians(a1d)
        x0, y0 = cx + rx*math.cos(a0), cy_ + ry*math.sin(a0)
        x1, y1 = cx + rx*math.cos(a1), cy_ + ry*math.sin(a1)
        large = 1 if (a1d - a0d) > 180 else 0
        return (f"M {cx} {cy_} L {x0:.1f} {y0:.1f} A {rx} {ry} 0 {large} 1 {x1:.1f} {y1:.1f} Z")
    angles, start = [], 99.5  # small slices end up at the front-bottom so the side wall shows
    for name, val in items:
        sweep = val / total * 360
        angles.append((name, val, start, start + sweep))
        start += sweep
    defs, side, top, legend = "", "", "", ""
    # side layer: full pie shifted down, darker shades (only rim shows)
    for i, (name, val, a0, a1) in enumerate(angles):
        color = LANG_COLORS.get(name, "#8b949e")
        if a1 - a0 >= 359.9:
            side += f'<ellipse cx="{cx}" cy="{cy+depth}" rx="{rx}" ry="{ry}" fill="{shade(color,0.42)}"/>'
        else:
            side += f'<path d="{slice_path(a0, a1, cy+depth)}" fill="{shade(color,0.42)}"/>'
    # top layer with radial gradients
    for i, (name, val, a0, a1) in enumerate(angles):
        color = LANG_COLORS.get(name, "#8b949e")
        defs += (f'<radialGradient id="g{i}" cx="38%" cy="32%" r="85%">'
                 f'<stop offset="0%" stop-color="{lighten(color,1.6)}"/>'
                 f'<stop offset="55%" stop-color="{color}"/>'
                 f'<stop offset="100%" stop-color="{shade(color,0.72)}"/></radialGradient>')
        if a1 - a0 >= 359.9:
            top += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#g{i})"/>'
        else:
            top += (f'<path d="{slice_path(a0, a1, cy)}" fill="url(#g{i})" '
                    f'stroke="{bg}" stroke-width="2" stroke-linejoin="round"/>')
    ly = 66
    for name, val, a0, a1 in angles:
        pct = val / total * 100
        color = LANG_COLORS.get(name, "#8b949e")
        legend += (f'<rect x="240" y="{ly-11}" width="13" height="13" rx="3" fill="{color}"/>'
                   f'<text x="261" y="{ly}" font-size="13.5" fill="{fg}" font-family="Segoe UI, Helvetica, Arial, sans-serif">{name}</text>'
                   f'<text x="424" y="{ly}" font-size="13.5" text-anchor="end" fill="{muted}" font-family="Segoe UI, Helvetica, Arial, sans-serif">{pct:.2f}%</text>')
        ly += 27
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 {PW} {PH}">
<defs>{defs}<filter id="blur" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"/></filter></defs>
<rect width="{PW}" height="{PH}" rx="8" fill="{bg}"/>
<text x="20" y="30" font-size="16" font-weight="600" fill="{fg}" font-family="Segoe UI, Helvetica, Arial, sans-serif">Most Used Languages</text>
<ellipse cx="{cx}" cy="{cy+ry+depth+4}" rx="{rx*0.92:.0f}" ry="10" fill="#000000" opacity="0.28" filter="url(#blur)"/>
{side}{top}
<ellipse cx="{cx-rx*0.34:.0f}" cy="{cy-ry*0.42:.0f}" rx="{rx*0.42:.0f}" ry="{ry*0.34:.0f}" fill="#ffffff" opacity="0.16"/>
{legend}
</svg>'''

try:
    _totals = fetch_languages()
    for _theme in ("dark", "light"):
        _path = os.path.join(outdir, f"language-pie-{_theme}.svg")
        with open(_path, "w") as _f: _f.write(make_pie(_theme, _totals))
        print(_path, os.path.getsize(_path))
except Exception as e:
    print("pie generation failed:", e)
