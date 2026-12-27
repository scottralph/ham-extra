"""Pace charts for the dashboard: questions seen vs plan, and answers per day vs goal.

Inline SVG with a small hover layer. No dependencies and no network.
Colors follow the dataviz reference palette (one series, so a single categorical slot).
"""
import datetime as dt
import html
import json
import math

W = 960
CSS = """
.viz{--surf:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--s1:#257de0;
 background:var(--surf);color:var(--ink);border:1px solid var(--grid);border-radius:10px;padding:14px 16px 10px;margin-bottom:14px;position:relative}
@media(prefers-color-scheme:dark){.viz{--surf:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--s1:#338ced}}
.viz h2{font-size:15px;margin:0 0 2px;font-weight:600} .viz p.sub{margin:0 0 8px;color:var(--ink2);font-size:13px}
.viz svg{width:100%;height:auto;display:block;overflow:visible} .viz text{font:12px system-ui,sans-serif;fill:var(--ink2)}
.viz text.v{fill:var(--ink);font-weight:600} .viz .grid{stroke:var(--grid);stroke-width:1} .viz .axis{stroke:var(--axis);stroke-width:1}
.viz .ref{stroke:var(--ink2);stroke-width:1.5;stroke-dasharray:6 4;fill:none}
.viz .line{stroke:var(--s1);stroke-width:2;fill:none;stroke-linejoin:round;stroke-linecap:round}
.viz .dot{fill:var(--s1);stroke:var(--surf);stroke-width:2} .viz .bar{fill:var(--s1)} .viz .bar.hot{filter:brightness(1.15)}
.viz .cross{stroke:var(--ink2);stroke-width:1;opacity:0} .viz .hit{fill:transparent;outline:none}
.viz .hit:focus-visible{stroke:var(--ink);stroke-width:1.5}
.viz-tip{position:absolute;pointer-events:none;background:var(--surf);border:1px solid var(--axis);border-radius:8px;
 padding:6px 9px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;white-space:nowrap;z-index:2}
.viz-tip .t{color:var(--ink2)} .viz-tip b{font-size:14px;margin-right:6px}
.viz-tip .k{display:inline-block;width:12px;height:0;border-top:2px solid var(--s1);vertical-align:middle;margin-right:6px}
.viz-tip .k.p{border-top:2px dashed var(--ink2)}
.viz details{margin-top:6px;font-size:12px;color:var(--ink2)} .viz details table{margin-top:6px;width:100%}
.viz details th,.viz details td{padding:3px 8px;border-bottom:1px solid var(--grid);text-align:right}
.viz details th:first-child,.viz details td:first-child{text-align:left}
"""

JS = """
(function(){
function tipFor(card){return card.querySelector('.viz-tip')}
function put(card,tip,e){var r=card.getBoundingClientRect(),x=e.clientX-r.left+14,y=e.clientY-r.top+14;
 tip.style.display='block';x=Math.min(x,r.width-tip.offsetWidth-6);tip.style.left=Math.max(x,4)+'px';tip.style.top=y+'px'}
function fill(tip,title,rows){tip.replaceChildren();var t=document.createElement('div');t.className='t';t.textContent=title;tip.appendChild(t);
 rows.forEach(function(r){var d=document.createElement('div');var k=document.createElement('span');k.className='k'+(r[2]?' p':'');d.appendChild(k);
  var b=document.createElement('b');b.textContent=r[1];d.appendChild(b);var n=document.createElement('span');n.className='t';n.textContent=r[0];d.appendChild(n);tip.appendChild(d)})}
var c1=document.getElementById('viz-seen');
if(c1){var svg=c1.querySelector('svg'),D=JSON.parse(c1.dataset.pts),g=JSON.parse(c1.dataset.geo),tip=tipFor(c1),cross=svg.querySelector('.cross');
 svg.addEventListener('pointermove',function(e){var r=svg.getBoundingClientRect(),x=(e.clientX-r.left)*(g.w/r.width);
  if(x<g.l||x>g.l+g.pw){tip.style.display='none';cross.style.opacity=0;return}
  var i=Math.max(0,Math.min(D.length-1,Math.round((x-g.l)/g.pw*(D.length-1))));
  cross.setAttribute('x1',g.l+g.pw*i/(D.length-1));cross.setAttribute('x2',g.l+g.pw*i/(D.length-1));cross.style.opacity=1;
  var rows=[];if(D[i].seen!==null)rows.push(['seen',D[i].seen,false]);rows.push(['plan',D[i].plan,true]);fill(tip,D[i].label,rows);put(c1,tip,e)});
 svg.addEventListener('pointerleave',function(){tip.style.display='none';cross.style.opacity=0})}
var c2=document.getElementById('viz-daily');
if(c2){var tip2=tipFor(c2);c2.querySelectorAll('.hit').forEach(function(h){
 function show(e){var b=h.previousElementSibling;if(b&&b.classList.contains('bar'))b.classList.add('hot');fill(tip2,h.dataset.label,[['answered',h.dataset.n,false]]);
  if(e.clientX){put(c2,tip2,e)}else{var r=h.getBoundingClientRect(),cr=c2.getBoundingClientRect();tip2.style.display='block';tip2.style.left=(r.left-cr.left)+'px';tip2.style.top=(r.top-cr.top-40)+'px'}}
 function hide(){var b=h.previousElementSibling;if(b)b.classList.remove('hot');tip2.style.display='none'}
 h.addEventListener('pointermove',show);h.addEventListener('focus',show);h.addEventListener('pointerleave',hide);h.addEventListener('blur',hide)})}
})();
"""


def _d(s):
    return dt.date.fromisoformat(s)


def _fmt(d: dt.date):
    return f"{d:%b} {d.day}"


def _seen_chart(daily, plan, projection):
    L, R, T, B, H = 52, 120, 16, 34, 300
    pw, ph = W - L - R, H - T - B
    start, end, total = _d(plan["start"]), _d(plan["end"]), plan["total"]
    span = max((end - start).days, 1)
    step = 100 if total > 300 else 50
    ymax = math.ceil(total / step) * step

    def X(d):
        return L + pw * (d - start).days / span

    def Y(v):
        return T + ph * (1 - v / ymax)

    ticks = list(range(0, ymax + 1, 200 if ymax >= 400 else 100))
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Questions seen over time compared with the plan">']
    for v in ticks:
        out.append(f'<line class="{"axis" if v == 0 else "grid"}" x1="{L}" x2="{L + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    d = dt.date(start.year, start.month, 1)
    xt = []
    while d <= end:
        if d > start:
            xt.append(d)
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    xt = [t for t in xt if (end - t).days > 10] + [end]
    for t in xt:
        lab = f"{t:%b}" if t != end else _fmt(end)
        out.append(f'<text x="{X(t):.1f}" y="{H - 10}" text-anchor="middle">{lab}</text>')
    out.append(f'<line class="ref" x1="{X(start):.1f}" y1="{Y(0):.1f}" x2="{X(end):.1f}" y2="{Y(total):.1f}"/>'
               f'<text x="{X(end) + 8:.1f}" y="{Y(total) + 4:.1f}">Plan {total}</text>')
    pts = [(X(_d(r["date"])), Y(r["seen"])) for r in daily]
    if len(pts) > 1:
        out.append('<polyline class="line" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
    ex, ey = pts[-1]
    out.append(f'<circle class="dot" cx="{ex:.1f}" cy="{ey:.1f}" r="4.5"/>'
               f'<text class="v" x="{ex + 10:.1f}" y="{ey - 8:.1f}">{daily[-1]["seen"]} seen</text>')
    out.append(f'<line class="cross" x1="0" x2="0" y1="{T}" y2="{T + ph}"/>')
    out.append("</svg>")
    seen_by = {r["date"]: r["seen"] for r in daily}
    pts_json = []
    for i in range(span + 1):
        day = start + dt.timedelta(days=i)
        pts_json.append({"label": f"{day:%a %b} {day.day}", "seen": seen_by.get(day.isoformat()),
                         "plan": round(total * i / span)})
    geo = {"w": W, "l": L, "pw": pw}
    return out, pts_json, geo


def _daily_chart(daily, goal):
    rows = daily[-21:]
    L, R, T, B, H = 52, 70, 22, 34, 220
    pw, ph = W - L - R, H - T - B
    peak = max([r["answered"] for r in rows] + [goal])
    ymax = math.ceil(peak / 10) * 10
    step = 10 if ymax <= 40 else 20 if ymax <= 100 else 50
    n = len(rows)
    band = pw / n
    bw = min(24, band * 0.6)

    def Y(v):
        return T + ph * (1 - v / ymax)

    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Questions answered each day compared with the daily goal of {goal}">']
    for v in range(0, ymax + 1, step):
        out.append(f'<line class="{"axis" if v == 0 else "grid"}" x1="{L}" x2="{L + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    stride = max(1, math.ceil(n / 8))
    for i, r in enumerate(rows):
        x = L + band * i + (band - bw) / 2
        a = r["answered"]
        y0, y = Y(0), Y(a)
        if a:
            rad = min(4, y0 - y)
            out.append(f'<path class="bar" d="M{x:.1f},{y0:.1f} V{y + rad:.1f} Q{x:.1f},{y:.1f} {x + rad:.1f},{y:.1f} '
                       f'H{x + bw - rad:.1f} Q{x + bw:.1f},{y:.1f} {x + bw:.1f},{y + rad:.1f} V{y0:.1f} Z"/>')
        else:
            out.append(f'<rect class="bar" x="{x:.1f}" y="{y0:.1f}" width="0" height="0"/>')
        d = _d(r["date"])
        out.append(f'<rect class="hit" tabindex="0" x="{L + band * i:.1f}" y="{T}" width="{band:.1f}" height="{ph}" '
                   f'data-label="{html.escape(f"{d:%a %b} {d.day}")}" data-n="{a}" aria-label="{html.escape(f"{d:%b} {d.day}")}: {a} answered"/>')
        if i % stride == 0 or i == n - 1:
            out.append(f'<text x="{L + band * (i + .5):.1f}" y="{H - 10}" text-anchor="middle">{_fmt(d)}</text>')
    out.append(f'<line class="ref" x1="{L}" x2="{L + pw}" y1="{Y(goal):.1f}" y2="{Y(goal):.1f}"/>'
               f'<text x="{L + pw + 8}" y="{Y(goal) + 4:.1f}">Goal {goal}</text>')
    last = rows[-1]
    out.append(f'<text class="v" x="{L + band * (n - .5):.1f}" y="{Y(last["answered"]) - 6:.1f}" text-anchor="middle">{last["answered"]}</text>')
    out.append("</svg>")
    return out


def render(rep: dict) -> str:
    daily, plan = rep.get("daily") or [], rep.get("plan")
    if not daily:
        return ""
    goal = rep["today"]["goal"]
    parts = [f"<style>{CSS}</style>"]
    table_rows = "".join(
        f'<tr><td>{_fmt(_d(r["date"]))}</td><td>{r["answered"]}</td><td>{r["seen"]}</td></tr>' for r in daily)
    if plan:
        svg, pts, geo = _seen_chart(daily, plan, rep.get("projection"))
        proj = rep.get("projection")
        goal_new = rep["today"].get("new_goal")
        sub = (f'At your recent pace of {proj["rate"]} new a day, the first pass would finish about {html.escape(proj["finish"])}. '
               f'The plan finishes {_fmt(_d(plan["end"]))}.'
               + (f' At your goal of {goal_new} new a day: {html.escape(proj["goal_finish"])}.' if proj.get("goal_finish") else "")) if proj and proj.get("finish") else \
            f'Plan: every question seen once by {_fmt(_d(plan["end"]))}. No recent new questions to project a pace from.'
        parts.append(
            f'<div class="viz" id="viz-seen" data-pts="{html.escape(json.dumps(pts))}" data-geo="{html.escape(json.dumps(geo))}">'
            f'<h2>Questions seen vs plan</h2><p class="sub">{sub}</p>{"".join(svg)}'
            '<div class="viz-tip"></div>'
            f'<details><summary>Table view</summary><table><thead><tr><th>Day</th><th>Answered</th><th>Seen so far</th></tr></thead>'
            f'<tbody>{table_rows}</tbody></table></details></div>')
    parts.append(
        f'<div class="viz" id="viz-daily"><h2>Answers per day vs goal</h2>'
        f'<p class="sub">Daily goal: {goal} questions. Reviews, new questions and singles all count.</p>'
        f'{"".join(_daily_chart(daily, goal))}<div class="viz-tip"></div></div>')
    parts.append(f"<script>{JS}</script>")
    return "\n".join(parts)
