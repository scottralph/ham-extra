"""Progress statistics by exam subelement."""
import datetime as dt
import math

from . import config

from .pool import Pool
from .progress import MASTERED_BOX, now

PASS_SCORE = 37  # of 50 (74%)
UNSEEN_P = 0.25  # chance of guessing an unseen question


def credit(s):
    """Expected chance of getting a question right: unseen = a guess, unsure = half credit."""
    if s is None:
        return UNSEEN_P
    return 0.5 * s["last_correct"] if s.get("unsure") else float(s["last_correct"])


def pacing(cfg: dict, total: int, seen: int, attempts: list, at):
    """Plan to see every question once by `first_pass_days_before_ready`, then spend the rest reviewing."""
    if not cfg.get("ready_by"):
        return None
    ready = dt.date.fromisoformat(cfg["ready_by"])
    today = at.astimezone().date()
    exam = dt.date.fromisoformat(cfg["exam_date"]) if cfg.get("exam_date") else ready
    first_pass_end = ready - dt.timedelta(days=cfg["first_pass_days_before_ready"])
    days_to_first_pass = max((first_pass_end - today).days, 0)
    study_share = cfg["study_days_per_week"] / 7
    study_days_left = max(1, round(days_to_first_pass * study_share))
    unseen = total - seen
    start = min((dt.date.fromisoformat(a["ts"][:10]) for a in attempts), default=today)
    span = max((first_pass_end - start).days, 1)
    planned_seen = min(total, round(total * ((today - start).days / span))) if attempts else 0
    return {"exam_date": exam.isoformat(), "ready_by": ready.isoformat(),
            "days_to_exam": (exam - today).days, "days_to_ready": (ready - today).days,
            "first_pass_deadline": first_pass_end.isoformat(), "unseen": unseen,
            "new_per_study_day_needed": 0 if not unseen else (unseen + study_days_left - 1) // study_days_left if days_to_first_pass else unseen,
            "first_pass_behind_by": max(0, planned_seen - seen)}


def daily_series(attempts, pool, pc, today):
    """Per local day: answers that day and the cumulative number of distinct questions seen."""
    if not attempts:
        return [], None, None
    per_day, first_day = {}, {}
    for a in attempts:
        d = dt.datetime.fromisoformat(a["ts"]).astimezone().date()
        per_day[d] = per_day.get(d, 0) + 1
        first_day.setdefault(a["id"], d)
    start = min(per_day)
    rows, d = [], start
    while d <= today:
        rows.append({"date": d.isoformat(), "answered": per_day.get(d, 0),
                     "seen": sum(1 for f in first_day.values() if f <= d)})
        d += dt.timedelta(days=1)
    plan = {"start": start.isoformat(), "end": pc["first_pass_deadline"], "total": len(pool)} if pc else None
    return rows, plan, None


def exam_history(attempts: list, pass_score: int):
    exams = {}
    for a in attempts:
        if a.get("mode") == "exam" and a.get("exam_id"):
            e = exams.setdefault(a["exam_id"], {"date": a["ts"][:10], "answered": 0, "correct": 0})
            e["answered"] += 1
            e["correct"] += a["correct"]
    return [{"exam_id": k, **v, "passed": v["correct"] >= pass_score and v["answered"] >= 50}
            for k, v in sorted(exams.items())]


def build(pool: Pool, attempts: list, st: dict, at=None, cfg: dict = None):
    at = at or now()
    cfg = cfg if cfg is not None else config.load()
    week_ago = at - dt.timedelta(days=7)
    rows, expected = [], 0.0
    for code, s in pool.subelements.items():
        qs = pool.by_subelement(code)
        seen = [q for q in qs if q["id"] in st]
        mastered = sum(1 for q in qs if st.get(q["id"], {}).get("box", 0) >= MASTERED_BOX)
        att = [a for a in attempts if a["id"][:2] == code and a.get("mode") not in ("formula", "flag")]
        p = sum(credit(st.get(q["id"])) for q in qs) / len(qs)
        expected += s["exam_questions"] * p
        rows.append({"subelement": code, "title": s["title"], "exam_questions": s["exam_questions"],
                     "pool": len(qs), "seen": len(seen), "mastered": mastered,
                     "accuracy": round(sum(a["correct"] for a in att) / len(att), 2) if att else None,
                     "est_exam_points": round(s["exam_questions"] * p, 1)})
    formula = [a for a in attempts if a.get("mode") == "formula"]
    attempts = [a for a in attempts if a.get("mode") not in ("formula", "flag")]
    recent = [a for a in attempts if dt.datetime.fromisoformat(a["ts"]) >= week_ago]
    days = sorted({a["ts"][:10] for a in attempts})
    today = at.astimezone().date()
    answered_today = sum(1 for a in attempts if dt.datetime.fromisoformat(a["ts"]).astimezone().date() == today)
    first_seen = {}
    for a in attempts:
        first_seen.setdefault(a["id"], dt.datetime.fromisoformat(a["ts"]))
    new_today = sum(1 for t in first_seen.values() if t.astimezone().date() == today)
    pc = pacing(cfg, len(pool), len(st), attempts, at)
    if pc:
        pc["new_per_day_last_7"] = round(sum(1 for t in first_seen.values() if t >= week_ago) / 7, 1)
    daily, plan, projection = daily_series(attempts, pool, pc, today)
    if pc and daily:
        rate = pc["new_per_day_last_7"]
        projection = {"rate": rate, "finish": None}
        if rate > 0 and pc["unseen"] > 0:
            projection["finish"] = f"{today + dt.timedelta(days=math.ceil(pc['unseen'] / rate)):%b %d}".replace(" 0", " ")
        elif pc["unseen"] == 0:
            projection["finish"] = "now"
        goal = cfg.get("new_per_day_goal")
        if goal and pc["unseen"] > 0:
            projection["goal_finish"] = f"{today + dt.timedelta(days=math.ceil(pc['unseen'] / goal)):%b %d}".replace(" 0", " ")
    return {
        "daily": daily, "plan": plan, "projection": projection,
        "today": {"answered": answered_today, "goal": cfg["daily_questions"], "new": new_today,
                  "new_goal": cfg.get("new_per_day_goal")},
        "pacing": pc,
        "goal_rate": cfg["goal_rate"],
        "exam_history": exam_history(formula + attempts, PASS_SCORE),
        "trouble": sorted(i for i, s in st.items() if s["trouble"]),
        "formula_recall": {"attempts": len(formula), "questions": len({a["id"] for a in formula}),
                           "accuracy": round(sum(a["correct"] for a in formula) / len(formula), 2) if formula else None},
        "total_questions": len(pool), "seen": len(st),
        "mastered": sum(1 for s in st.values() if s["box"] >= MASTERED_BOX),
        "due_now": sum(1 for s in st.values() if s["due"] <= at),
        "attempts": len(attempts),
        "last_7_days": {"attempts": len(recent),
                        "accuracy": round(sum(a["correct"] for a in recent) / len(recent), 2) if recent else None},
        "study_days": len(days),
        "estimated_exam_score": round(expected, 1), "pass_score": PASS_SCORE, "exam_size": pool.exam_size,
        "by_subelement": rows,
        "missed_recently": sorted({a["id"] for a in recent if not a["correct"]}),
    }
