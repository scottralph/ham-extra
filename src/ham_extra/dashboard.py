"""Static, self-contained HTML dashboard of progress against exam targets."""
import html

from . import charts

PASS_RATE = 37 / 50   # 74%: the real passing line
GOAL_RATE = 0.90      # study goal: a safety margin above the pass line


def status(points, exam_q, goal=GOAL_RATE):
    if points >= exam_q * goal:
        return "goal", "At goal"
    if points >= exam_q * PASS_RATE:
        return "pass", "Passing"
    return "below", "Below pass line"


def bar(points, exam_q, label, goal=GOAL_RATE):
    pct = min(100, 100 * points / exam_q)
    cls, text = status(points, exam_q, goal)
    return (f'<div class="bar" role="img" aria-label="{html.escape(label)}: {points:.1f} of {exam_q}, {text}">'
            f'<div class="fill {cls}" style="width:{pct:.1f}%"></div>'
            f'<div class="mark" style="left:{100 * PASS_RATE:.1f}%" title="Pass line"></div>'
            f'<div class="mark goal-mark" style="left:{100 * goal:.1f}%" title="Study goal"></div></div>')


def render(rep: dict) -> str:
    goal = rep["goal_rate"]
    total_q, est = rep["exam_size"], rep["estimated_exam_score"]
    cls, text = status(est, total_q, goal)
    rows = []
    for r in sorted(rep["by_subelement"], key=lambda r: (r["subelement"] == "E0", r["subelement"])):
        eq, pts = r["exam_questions"], r["est_exam_points"]
        c, t = status(pts, eq, goal)
        acc = "–" if r["accuracy"] is None else f'{round(100 * r["accuracy"])}%'
        rows.append(
            f'<tr><th scope="row">{r["subelement"]} <span>{html.escape(r["title"].title())}</span></th>'
            f'<td>{eq}</td><td>{PASS_RATE * eq:.1f}</td><td>{goal * eq:.1f}</td>'
            f'<td>{pts:.1f}</td><td class="barcell">{bar(pts, eq, r["title"], goal)}</td>'
            f'<td><b class="tag {c}">{t}</b></td>'
            f'<td>{r["seen"]}/{r["pool"]}</td><td>{r["mastered"]}</td><td>{acc}</td></tr>')
    pc = rep.get("pacing")
    if pc:
        behind = f' <b class="tag below">{pc["first_pass_behind_by"]} behind plan</b>' if pc["first_pass_behind_by"] else ' <b class="tag goal">on plan</b>'
        pace = (f'<div class="panel"><b>Countdown:</b> {pc["days_to_exam"]} days to the exam ({pc["exam_date"]}), ready by {pc["ready_by"]} '
                f'({pc["days_to_ready"]} days). First pass through the pool by {pc["first_pass_deadline"]}: '
                f'<b>{pc["unseen"]}</b> unseen, about <b>{pc["new_per_study_day_needed"]}</b> new per study day (recent pace: <b>{pc.get("new_per_day_last_7", 0)}</b>).{behind}</div>')
    else:
        pace = ""
    eh = rep.get("exam_history") or []
    exams = ("<div class=\"panel\"><b>Mock exams:</b> " + "; ".join(
        f'{e["date"]} {e["correct"]}/{e["answered"]} {"pass" if e["passed"] else "not yet"}' for e in eh) + "</div>") if eh else ""
    pace_charts = charts.render(rep)
    t = rep["today"]
    new_today = (f'<span>New today <b>{t["new"]}/{t["new_goal"]}</b></span>' if t.get("new_goal")
                 else f'<span>New today <b>{t["new"]}</b></span>')
    missed = ", ".join(rep["missed_recently"]) or "none"
    w = rep["last_7_days"]
    wk = "–" if w["accuracy"] is None else f'{round(100 * w["accuracy"])}%'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Extra class dashboard</title>
<style>
:root{{--bg:#fff;--fg:#1c2330;--mut:#5b6575;--line:#d9dee7;--goal:#1a7f4b;--pass:#b7791f;--below:#c0392b;color-scheme:light dark}}
@media(prefers-color-scheme:dark){{:root{{--bg:#14181f;--fg:#e8ecf2;--mut:#98a2b3;--line:#2c3441;--goal:#4cc38a;--pass:#e0a93b;--below:#f0786b}}}}
body{{margin:0;padding:24px;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin-inline:auto}}
h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 20px}}
.hero{{display:flex;flex-wrap:wrap;gap:24px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:16px 20px;margin-bottom:20px}}
.big{{font-size:40px;font-weight:700;line-height:1}} .big small{{font-size:16px;color:var(--mut);font-weight:400}}
.hero .bar{{flex:1;min-width:240px;height:18px}}
.stats{{display:flex;flex-wrap:wrap;gap:8px 24px;color:var(--mut);margin-bottom:20px}} .stats b{{color:var(--fg)}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
thead th{{color:var(--mut);font-weight:500;font-size:12px}} th[scope=row],thead th:first-child{{text-align:left}}
th[scope=row] span{{color:var(--mut);font-weight:400}} .barcell{{width:22%;min-width:140px}}
.bar{{position:relative;height:12px;background:var(--line);border-radius:6px;overflow:visible}}
.fill{{height:100%;border-radius:6px}} .fill.goal{{background:var(--goal)}} .fill.pass{{background:var(--pass)}} .fill.below{{background:var(--below)}}
.mark{{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--fg);opacity:.55}} .goal-mark{{opacity:.9}}
.tag{{font-size:12px;font-weight:600}} .tag.goal{{color:var(--goal)}} .tag.pass{{color:var(--pass)}} .tag.below{{color:var(--below)}}
.panel{{border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin-bottom:12px}} .legend{{color:var(--mut);font-size:13px;margin-top:14px}} .scroll{{overflow-x:auto}}
</style></head><body>
<h1>Amateur Extra: progress against targets</h1>
<p class="sub">Estimated points on a {total_q}-question exam. Taller bar markers show the pass line ({round(PASS_RATE * 100)}%) and your study goal ({round(goal * 100)}%).</p>
<div class="hero">
  <div><div class="big">{est:.1f}<small> / {total_q} &middot; {est / total_q * 100:.0f}%</small></div><b class="tag {cls}">{text}</b></div>
  {bar(est, total_q, "Overall", goal)}
  <div class="sub" style="margin:0">Pass: <b>{rep["pass_score"]}</b> &middot; <b>{rep["pass_score"] / total_q * 100:.0f}%</b><br>Goal: <b>{round(goal * total_q)}</b> &middot; <b>{goal * 100:.0f}%</b></div>
</div>
<div class="stats"><span>Seen <b>{rep["seen"]}/{rep["total_questions"]}</b></span><span>Mastered <b>{rep["mastered"]}</b></span>
<span>Today <b>{rep["today"]["answered"]}/{rep["today"]["goal"]}</b></span>{new_today}<span>Due now <b>{rep["due_now"]}</b></span><span>Study days <b>{rep["study_days"]}</b></span>
<span>Last 7 days <b>{w["attempts"]}</b> answers, <b>{wk}</b> correct</span><span>Missed recently: <b>{html.escape(missed)}</b></span></div>
{pace}{exams}
{pace_charts}
<div class="scroll"><table><thead><tr><th>Subelement</th><th>Exam Qs</th><th>Pass target</th><th>Goal target</th><th>Estimated</th><th>Progress</th><th>Status</th><th>Seen</th><th>Mastered</th><th>Accuracy</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="legend">Estimate: each question's latest result counts as its chance of being right; unseen questions count as a 25% guess.
It is rough and runs optimistic until most of the pool has been seen. Targets scale with each section's number of exam questions.</p>
</body></html>"""
