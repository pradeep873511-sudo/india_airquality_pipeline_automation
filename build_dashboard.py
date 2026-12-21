import csv
import glob
import os
import webbrowser
from collections import Counter
from html import escape

BASE = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.join(BASE, "data", "summary")
OUT_FILE = os.path.join(BASE, "dashboard.html")

CATEGORIES = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
CAT_COLORS = ["#2e7d32", "#8bc34a", "#fbc02d", "#fb8c00", "#e53935", "#7b1fa2"]


def read_csv(name):
    files = glob.glob(os.path.join(SUMMARY, name, "part-*.csv"))
    with open(files[0], newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def bar_chart(items, color="#1976d2", colors=None, width=640):
    row_h, left = 28, 150
    height = row_h * len(items) + 10
    max_v = max(v for _, v in items) or 1
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img">']
    for i, (label, v) in enumerate(items):
        y = i * row_h + 5
        w = (width - left - 70) * v / max_v
        fill = colors[i] if colors else color
        parts.append(f'<text x="{left - 8}" y="{y + 17}" text-anchor="end" font-size="13" fill="currentColor">{escape(str(label))}</text>')
        parts.append(f'<rect x="{left}" y="{y + 3}" width="{w:.1f}" height="18" rx="3" fill="{fill}"/>')
        parts.append(f'<text x="{left + w + 6:.1f}" y="{y + 17}" font-size="13" fill="currentColor">{v:g}</text>')
    parts.append("</svg>")
    return "".join(parts)


def line_chart(points, width=640, height=240, color="#e53935"):
    pad_l, pad_r, pad_t, pad_b = 40, 20, 15, 30
    xs = len(points) - 1
    max_v = max(v for _, v in points) or 1

    def px(i):
        return pad_l + (width - pad_l - pad_r) * i / xs

    def py(v):
        return height - pad_b - (height - pad_t - pad_b) * v / max_v

    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img">']
    for k in range(5):
        val = max_v * k / 4
        y = py(val)
        parts.append(f'<line x1="{pad_l}" x2="{width - pad_r}" y1="{y:.1f}" y2="{y:.1f}" stroke="currentColor" opacity="0.15"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="currentColor">{val:.0f}</text>')
    pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, (_, v) in enumerate(points))
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3"/>')
    for i, (label, _) in enumerate(points):
        if i % 3 == 0:
            parts.append(f'<text x="{px(i):.1f}" y="{height - 8}" text-anchor="middle" font-size="11" fill="currentColor">{label}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------- Load the summary tables ----------
ranking = sorted(read_csv("city_ranking"), key=lambda r: float(r["avg_pm25"]), reverse=True)
hourly = sorted((int(r["hour"]), float(r["avg_pm25"])) for r in read_csv("hourly_pattern"))
monthly = sorted((r["month"], float(r["avg_pm25"])) for r in read_csv("monthly_trend"))
daily = read_csv("daily_city")

# ---------- Numbers for the cards and insights ----------
cats = Counter(r["category"] for r in daily)
n_cities = len(ranking)
n_days = len({r["date"] for r in daily})
overall = sum(float(r["avg_pm25"]) for r in daily) / len(daily)
poor_plus = sum(cats.get(c, 0) for c in ("Poor", "Very Poor", "Severe"))
share = poor_plus / len(daily) * 100
top, cleanest = ranking[0], ranking[-1]
top_cities = [r["city"] for r in ranking if r["avg_pm25"] == top["avg_pm25"]]
top_name = " / ".join(top_cities)
low_h, low_v = min(hourly, key=lambda t: t[1])
high_h, high_v = max(hourly, key=lambda t: t[1])
first_m, last_m = monthly[0], monthly[-1]
first_days = len({r["date"] for r in daily if r["date"].startswith(first_m[0])})
last_days = len({r["date"] for r in daily if r["date"].startswith(last_m[0])})

kpis = [
    (str(n_cities), "Indian cities"),
    (str(n_days), "days covered"),
    (f"{overall:.1f}", "average PM2.5 (µg/m³)"),
    (f"{share:.1f}%", "city-days Poor or worse"),
    (top_name, "most polluted (tie)" if len(top_cities) > 1 else "most polluted city"),
]
kpis_html = "".join(f'<div class="kpi"><div class="v">{escape(v)}</div><div class="l">{l}</div></div>' for v, l in kpis)

insights = [
    f"<b>{escape(top_name)}</b> had the highest average PM2.5 ({top['avg_pm25']} µg/m³). Cities with the same value probably share one model grid cell. The cleanest was <b>{escape(cleanest['city'])}</b> ({cleanest['avg_pm25']}).",
    f"Average PM2.5 went from {first_m[1]:g} in {first_m[0]} to {last_m[1]:g} in {last_m[0]}, about {last_m[1] / first_m[1]:.1f} times higher. The first month has {first_days} days and the last has {last_days}, so both are partial.",
    f"The air is cleanest around {low_h}:00 ({low_v:g}) and dirtiest around {high_h}:00 ({high_v:g}), in India time.",
    f"{share:.1f}% of city-days had a daily average PM2.5 above 90 µg/m³ (Poor or worse).",
]
insights_html = "".join(f"<li>{i}</li>" for i in insights)

cleanest_5 = sorted(ranking, key=lambda r: float(r["avg_pm25"]))[:5]

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>India Air Quality Dashboard</title>
<style>
:root{--bg:#fff;--fg:#1b1f24;--card:#f5f7fa;--muted:#5b6670}
@media (prefers-color-scheme: dark){:root{--bg:#14181d;--fg:#e8ecf0;--card:#1e242b;--muted:#9aa5b0}}
body{margin:0;font-family:system-ui,Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--fg)}
main{max-width:980px;margin:0 auto;padding:24px 16px}
h1{margin:0 0 4px;font-size:26px}
.sub{color:var(--muted);margin:0 0 20px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:20px}
.kpi{background:var(--card);border-radius:10px;padding:14px}
.kpi .v{font-size:24px;font-weight:700}
.kpi .l{color:var(--muted);font-size:13px}
.card{background:var(--card);border-radius:10px;padding:16px;margin-bottom:16px}
.card h2{font-size:17px;margin:0 0 10px}
ul{padding-left:20px;line-height:1.6;margin:0}
.note{color:var(--muted);font-size:13px}
</style></head><body><main>
<h1>Air Quality in 40 Indian Cities</h1>
<p class="sub">Hourly PM2.5 and other pollutants, cleaned and summarised with a PySpark pipeline</p>
<div class="kpis">%%KPIS%%</div>
<div class="card"><h2>Key insights</h2><ul>%%INSIGHTS%%</ul></div>
<div class="card"><h2>10 most polluted cities (average PM2.5, µg/m³)</h2>%%TOP10%%</div>
<div class="card"><h2>5 cleanest cities (average PM2.5, µg/m³)</h2>%%CLEAN5%%</div>
<div class="card"><h2>Average PM2.5 by month</h2>%%MONTHLY%%</div>
<div class="card"><h2>Average PM2.5 by hour of day (India time)</h2>%%HOURLY%%</div>
<div class="card"><h2>City-days by pollution level</h2>%%CATS%%
<p class="note">Levels use Indian PM2.5 bands on the daily average: Good up to 30, Satisfactory up to 60, Moderate up to 90, Poor up to 120, Very Poor up to 250, Severe above.</p></div>
<p class="note">Data: modelled air quality from the Open-Meteo Air Quality API, not sensor readings. Levels use PM2.5 only and are not the official AQI.</p>
</main></body></html>"""

page = (TEMPLATE
        .replace("%%KPIS%%", kpis_html)
        .replace("%%INSIGHTS%%", insights_html)
        .replace("%%TOP10%%", bar_chart([(r["city"], float(r["avg_pm25"])) for r in ranking[:10]], "#e53935"))
        .replace("%%CLEAN5%%", bar_chart([(r["city"], float(r["avg_pm25"])) for r in cleanest_5], "#2e7d32"))
        .replace("%%MONTHLY%%", bar_chart(monthly, "#1976d2"))
        .replace("%%HOURLY%%", line_chart([(str(h), v) for h, v in hourly]))
        .replace("%%CATS%%", bar_chart([(c, cats.get(c, 0)) for c in CATEGORIES], colors=CAT_COLORS)))

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(page)

print("Dashboard saved to", OUT_FILE)
webbrowser.open("file:///" + OUT_FILE.replace("\\", "/"))