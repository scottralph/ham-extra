"""Progress statistics by exam subelement."""
import datetime as dt

from .pool import Pool
from .progress import MASTERED_BOX, now

PASS_SCORE = 37  # of 50 (74%)
UNSEEN_P = 0.25  # chance of guessing an unseen question


def build(pool: Pool, attempts: list, st: dict, at=None):
    at = at or now()
    week_ago = at - dt.timedelta(days=7)
    rows, expected = [], 0.0
    for code, s in pool.subelements.items():
        qs = pool.by_subelement(code)
        seen = [q for q in qs if q["id"] in st]
        mastered = sum(1 for q in qs if st.get(q["id"], {}).get("box", 0) >= MASTERED_BOX)
        att = [a for a in attempts if a["id"][:2] == code and a.get("mode") != "formula"]
        p = sum((float(st[q["id"]]["last_correct"]) if q["id"] in st else UNSEEN_P) for q in qs) / len(qs)
        expected += s["exam_questions"] * p
        rows.append({"subelement": code, "title": s["title"], "exam_questions": s["exam_questions"],
                     "pool": len(qs), "seen": len(seen), "mastered": mastered,
                     "accuracy": round(sum(a["correct"] for a in att) / len(att), 2) if att else None,
                     "est_exam_points": round(s["exam_questions"] * p, 1)})
    formula = [a for a in attempts if a.get("mode") == "formula"]
    attempts = [a for a in attempts if a.get("mode") != "formula"]
    recent = [a for a in attempts if dt.datetime.fromisoformat(a["ts"]) >= week_ago]
    days = sorted({a["ts"][:10] for a in attempts})
    return {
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
