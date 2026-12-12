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

def make_pie(theme, totals):
    PW, PH = 440, 220
    bg = "#0d1117" if theme == "dark" else "#ffffff"
    fg = "#e6edf3" if theme == "dark" else "#1f2328"
    total = sum(totals.values()) or 1
    items = sorted(totals.items(), key=lambda kv: -kv[1])[:6]
    cx, cy, rx, ry, depth = 118, 104, 92, 58, 16
    slices, legend = "", ""
    start = -90.0
    # side walls first (extrusion), then top faces
    walls, tops = "", ""
    for name, val in items:
        frac = val / total
        sweep = frac * 360
        a0, a1 = math.radians(start), math.radians(start + sweep)
        color = LANG_COLORS.get(name, "#8b949e")
        if sweep >= 359.9:
            tops += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{color}"/>'
            walls += f'<path d="M {cx-rx} {cy} A {rx} {ry} 0 0 0 {cx+rx} {cy} L {cx+rx} {cy+depth} A {rx} {ry} 0 0 1 {cx-rx} {cy+depth} Z" fill="{shade(color)}"/>'
        else:
            x0, y0 = cx + rx*math.cos(a0), cy + ry*math.sin(a0)
            x1, y1 = cx + rx*math.cos(a1), cy + ry*math.sin(a1)
            large = 1 if sweep > 180 else 0
            tops += (f'<path d="M {cx} {cy} L {x0:.1f} {y0:.1f} A {rx} {ry} 0 {large} 1 {x1:.1f} {y1:.1f} Z" '
                     f'fill="{color}" stroke="{bg}" stroke-width="1.5"/>')
            # visible side wall for lower half segments
            if math.sin(a0) > -0.2 or math.sin(a1) > -0.2:
                walls += (f'<path d="M {x0:.1f} {y0:.1f} A {rx} {ry} 0 {large} 1 {x1:.1f} {y1:.1f} '
                          f'L {x1:.1f} {y1+depth:.1f} A {rx} {ry} 0 {large} 0 {x0:.1f} {y0+depth:.1f} Z" fill="{shade(color)}"/>')
        start += sweep
    ly = 62
    for name, val in items:
        pct = val / total * 100
        color = LANG_COLORS.get(name, "#8b949e")
        legend += (f'<rect x="238" y="{ly-10}" width="12" height="12" rx="2" fill="{color}"/>'
                   f'<text x="258" y="{ly}" font-size="13" fill="{fg}" font-family="Segoe UI, Helvetica, Arial, sans-serif">{name} {pct:.2f}%</text>')
        ly += 26
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 {PW} {PH}">
<rect width="{PW}" height="{PH}" rx="8" fill="{bg}"/>
<text x="20" y="30" font-size="16" font-weight="600" fill="{fg}" font-family="Segoe UI, Helvetica, Arial, sans-serif">Most Used Languages</text>
{walls}{tops}{legend}
</svg>'''

try:
    _totals = fetch_languages()
    for _theme in ("dark", "light"):
        _path = os.path.join(outdir, f"language-pie-{_theme}.svg")
        with open(_path, "w") as _f: _f.write(make_pie(_theme, _totals))
        print(_path, os.path.getsize(_path))
except Exception as e:
    print("pie generation failed:", e)
