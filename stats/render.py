"""Draw the profile images. Usage: render.py data.json outdir. Standard library only.

hero-*.svg   every year of contributions as a mountain ridge, one point per week
stats-*.svg  headline numbers, contributions per year, languages
Each comes in light/dark and wide/narrow (phone) versions.
"""
import base64, json, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
data = json.load(open(sys.argv[1]))
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
langs = json.load(open(HERE / "languages.json"))
FONT = base64.b64encode((HERE / "archivo.woff2").read_bytes()).decode()

today = date.fromisoformat(data["today"])
days = {date.fromisoformat(k): v for k, v in data["days"].items() if date.fromisoformat(k) <= today}
years = sorted(int(y) for y in data["totals"])
totals = {y: sum(v for d, v in days.items() if d.year == y) for y in years}

THEMES = {
    "light": dict(
        ink="#1f2328", muted="#59636e", line="#d1d9e0", bar="#1f77b0", accent="#e2492a",
        sky=("#bfdcf0", "#eaf3f8"), glow="#ffb48a", glow_op=.95, sun="#ff5a36", title="#10293c", sub="#2f4a5e",
        back="#a9c5d8", front="#143349", ridge="#ffffff", ridge_op=(0.55, 0.35), label_dark="#10293c", label_light="#e8f1f7",
    ),
    "dark": dict(
        ink="#f0f6fc", muted="#9198a1", line="#3d444d", bar="#3f94cf", accent="#ee6740",
        sky=("#0a1725", "#1b3a52"), glow="#ff7d4d", glow_op=.62, sun="#ff9266", title="#f3f8fc", sub="#b9cddc",
        back="#3f6480", front="#0a1620", ridge="#cfe6f7", ridge_op=(0.35, 0.75), label_dark="#0a1620", label_light="#dcebf6",
    ),
}


def mix(a, b, t):
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def lum(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def text(x, y, s, size, fill, weight=400, anchor="start", width=100, extra=""):
    s = str(s).replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'style="font-weight:{weight};font-stretch:{width}%"{extra}>{s}</text>')


def svg(w, h, title, desc, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{title}</title><desc id="d">{desc}</desc><style>'
            f'@font-face{{font-family:A;src:url(data:font/woff2;base64,{FONT}) format("woff2");font-weight:100 900;font-stretch:62% 125%}}'
            f'text{{font-family:A,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}}{css}</style>{body}</svg>')


def weekly(y):
    v = [0] * 53
    for d, n in days.items():
        if d.year == y:
            v[(d.timetuple().tm_yday - 1) // 7] += n
    # The 53rd bucket is only one or two days long, so it joins the week before it.
    v[51] += v[52]
    v = [0] + v[:52] + [0]
    # Light 1-2-1 smoothing, so a busy week reads as a mountain and not as a needle.
    return [(v[k - 1] + 2 * v[k] + v[k + 1]) / 4 for k in range(1, 53)]


def hero(t, narrow):
    w, h = (420, 380) if narrow else (840, 380)
    pad = 24 if narrow else 36
    x0, x1 = (62, w - 20) if narrow else (84, w - 36)
    base_back, base_front = 214, h - 30
    n = len(years)
    step = (base_front - base_back) / max(n - 1, 1)
    weeks = {y: weekly(y) for y in years}
    top = max(max(v) for v in weeks.values()) or 1
    scale = 158 / top
    sx, sy, sr, gr = (w - 96, 172, 32, 300) if narrow else (w - 176, 142, 46, 470)
    b = [f'<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["sky"][0]}"/>'
         f'<stop offset=".6" stop-color="{t["sky"][1]}"/></linearGradient>'
         f'<radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{sx}" cy="{sy + 40}" r="{gr}" gradientTransform="translate({sx} {sy + 40}) scale(1 .52) translate({-sx} {-sy - 40})">'
         f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity="{t["glow_op"]}"/><stop offset=".3" stop-color="{t["glow"]}" stop-opacity="{t["glow_op"] * .62:.2f}"/>'
         f'<stop offset=".65" stop-color="{t["glow"]}" stop-opacity="{t["glow_op"] * .18:.2f}"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient><clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs>',
         f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#s)"/><rect width="{w}" height="{h}" fill="url(#g)"/>']
    b.append(f'<circle class="sun" cx="{sx}" cy="{sy}" r="{sr}" fill="{t["sun"]}"/>')
    labels = []
    for i, y in enumerate(years):
        f = i / max(n - 1, 1)
        base = base_back + step * i
        fill = mix(t["back"], t["front"], f)
        dx = (x1 - x0) / 51
        pts = " ".join(f"{x0 + dx * k:.1f},{base - v * scale:.1f}" for k, v in enumerate(weeks[y]))
        top_line = f"M-2,{base:.1f} L{x0 - dx:.1f},{base:.1f} L" + pts.replace(" ", " L") + f" L{min(x1 + dx, w + 2):.1f},{base:.1f} L{w + 2},{base:.1f}"
        op = t["ridge_op"][0] + (t["ridge_op"][1] - t["ridge_op"][0]) * f
        b.append(f'<g class="r" style="animation-delay:{i * 0.07:.2f}s"><path d="{top_line} V{h + 2} H-2 Z" fill="{fill}"/>'
                 f'<path d="{top_line}" fill="none" stroke="{t["ridge"]}" stroke-opacity="{op:.2f}" stroke-width="1.2" stroke-linejoin="round"/></g>')
        ink = max((t["label_dark"], t["label_light"]), key=lambda c: contrast(c, fill))
        labels.append(text(pad - (8 if narrow else 10), base + step * 0.5 + 4.5 if i < n - 1 else base + 13, y, 12, ink, 600))
    b += labels
    ink = max((t["label_dark"], t["label_light"]), key=lambda c: contrast(c, t["front"]))
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    for m in range(0, 12, 2 if narrow else 1):
        x = x0 + (x1 - x0) * (date(2025, m + 1, 1).timetuple().tm_yday - 1) / 364
        b.append(text(x, h - 9, names[m], 12, ink, 500))
    b.append("</g>")
    if narrow:
        b += [text(pad, 58, "Hi, I’m Rasool", 38, t["title"], 800, width=112),
              text(pad, 86, "Backend developer and DevOps engineer", 16, t["sub"], 500),
              text(pad, 107, "in Vancouver, Canada", 16, t["sub"], 500)]
    else:
        b += [text(pad, 80, "Hi, I’m Rasool", 54, t["title"], 800, width=118, extra=' letter-spacing="-1"'),
              text(pad, 112, "Backend developer and DevOps engineer in Vancouver, Canada", 18, t["sub"], 500)]
    css = ("@keyframes up{from{transform:translateY(60px);opacity:0}}@keyframes sun{from{transform:translateY(70px)}}"
           "@media(prefers-reduced-motion:no-preference){.r{animation:up .9s cubic-bezier(.2,.7,.2,1) backwards}.sun{animation:sun 1.6s cubic-bezier(.2,.7,.2,1) backwards}}")
    desc = f"Mountain ridges drawn from GitHub contributions per week, one ridge for each year from {years[0]} to {years[-1]}. " + \
           ", ".join(f"{y}: {totals[y]}" for y in years) + "."
    return svg(w, h, "Hi, I’m Rasool. Backend developer and DevOps engineer in Vancouver, Canada", desc, "".join(b), css)


def facts():
    longest = run = 0
    for i in range((today - min(days)).days + 1):
        run = run + 1 if days.get(min(days) + timedelta(i), 0) else 0
        longest = max(longest, run)
    best = max(days, key=lambda d: (days[d], d))
    last12 = sum(v for d, v in days.items() if d > today - timedelta(365))
    return [
        (f"{sum(totals.values()):,}", f"contributions since {years[0]}"),
        (f"{last12:,}", "in the last 12 months"),
        (f"{sum(1 for v in days.values() if v):,}", "active days"),
        (f"{longest:,}", "days in a row, my longest streak"),
        (f"{days[best]:,}", f"in one day, {best:%b} {best.day}, {best.year}"),
        (f"{data['repos']:,}", "public repositories of my own"),
        (f"{data['stars']:,}", "stars on them"),
        (f"{data['followers']:,}", "followers"),
    ]


def year_chart(t, x, y, w, h):
    b = [text(x, y, "Contributions by year", 17, t["ink"], 700)]
    top, floor = y + 48, y + h - 22
    slot = w / len(years)
    bw = min(24, slot * 0.62)
    peak = max(totals.values()) or 1
    for i, yr in enumerate(years):
        v = totals[yr]
        cx = x + slot * (i + 0.5)
        bh = max(v / peak * (floor - top), 1.5)
        r = min(4, bh / 2)
        col = t["accent"] if v == peak else t["bar"]
        b.append(f'<path d="M{cx - bw / 2:.1f},{floor} V{floor - bh + r:.1f} q0,-{r} {r},-{r} h{bw - 2 * r:.1f} q{r},0 {r},{r} V{floor} Z" fill="{col}"/>')
        b.append(text(cx, floor - bh - 8, f"{v:,}", 13, t["ink"] if v == peak else t["muted"], 700 if v == peak else 500, "middle"))
        b.append(text(cx, floor + 18, yr, 13, t["muted"], 500, "middle"))
    b.append(f'<path d="M{x},{floor + .5} H{x + w}" stroke="{t["line"]}"/>')
    return "".join(b)


def lang_chart(t, x, y, w, h):
    b = [text(x, y, "Languages I write", 17, t["ink"], 700)]
    rows = langs["languages"][:6]
    other = 100 - sum(r["share"] for r in rows)
    rows = [(r["name"], r["share"]) for r in rows] + [("Others", other)]
    name_w, val_w = 92, 48
    gap = (h - 66) / len(rows)
    peak = max(s for _, s in rows)
    for i, (n, s) in enumerate(rows):
        cy = y + 34 + gap * i
        bw = max((w - name_w - val_w) * s / peak, 2)
        r = min(4, bw / 2)
        b.append(text(x, cy + 5, n, 14, t["ink"], 500))
        b.append(f'<path d="M{x + name_w},{cy - 6:.1f} h{bw - r:.1f} q{r},0 {r},{r} v{12 - 2 * r:.1f} q0,{r} -{r},{r} h-{bw - r:.1f} Z" fill="{t["bar"]}"/>')
        b.append(text(x + name_w + bw + 8, cy + 5, f"{s:.0f}%" if s >= 1 else "<1%", 13, t["muted"], 500))
    b.append(text(x, y + h - 4, "By amount of code in my own public and private repositories", 12.5, t["muted"]))
    return "".join(b)


def stats(t, narrow):
    f = facts()
    cols = 2 if narrow else 4
    w = 420 if narrow else 840
    cw = w / cols
    row = 86 if narrow else 92
    b = []
    for i, (v, lab) in enumerate(f):
        x, y = (i % cols) * cw + 2, (i // cols) * row
        if i % cols == 0:
            b.append(f'<path d="M0,{y + .5} H{w}" stroke="{t["line"]}"/>')
        b.append(text(x, y + 46, v, 36, t["ink"], 800, width=112))
        b.append(text(x, y + 69, lab, 13.5 if narrow else 14, t["muted"], 500))
    end = row * ((len(f) + cols - 1) // cols)
    b.append(f'<path d="M0,{end + .5} H{w}" stroke="{t["line"]}"/>')
    ch = 246
    y = end + 42
    if narrow:
        b += [year_chart(t, 2, y, w - 4, ch), lang_chart(t, 2, y + ch + 40, w - 4, ch)]
        h = y + 2 * ch + 44
    else:
        b += [year_chart(t, 2, y, 392, ch), lang_chart(t, 448, y, 390, ch)]
        h = y + ch + 4
    desc = "; ".join(f"{v} {lab}" for v, lab in f) + ". Contributions by year: " + ", ".join(f"{k}: {v}" for k, v in totals.items()) + \
           ". Languages: " + ", ".join(f"{r['name']} {r['share']:.0f}%" for r in langs["languages"][:6]) + "."
    return svg(w, h, "Rasool’s GitHub numbers", desc, "".join(b))


for name, t in THEMES.items():
    for size in ("wide", "narrow"):
        (out / f"hero-{name}-{size}.svg").write_text(hero(t, size == "narrow"))
        (out / f"stats-{name}-{size}.svg").write_text(stats(t, size == "narrow"))
print("wrote", len(list(out.glob("*.svg"))), "images for", today, "|", "; ".join(" ".join(f) for f in facts()))
