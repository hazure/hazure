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

W, H = 810, 405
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

