"""Command-line interface used by the study skills. All commands print JSON.

    python3 scripts/study.py next -n 15            questions to study (answers withheld)
    python3 scripts/study.py answer E1A01 B        grade and record an answer
    python3 scripts/study.py next --calc           only calculation questions (formula practice)
    python3 scripts/study.py formula E5B04 correct record formula-recall practice (not an exam answer)
    python3 scripts/study.py explain E5B04         saved explanation, if any, plus rule links
    python3 scripts/study.py explain-save E5B04    save explanation from stdin (--add appends detail)
    python3 scripts/study.py show E1A01            full question with answer and rule refs
    python3 scripts/study.py exam                  50-question mock exam (answers withheld)
    python3 scripts/study.py stats                 progress report
    python3 scripts/study.py dashboard             write data/dashboard.html (targets vs progress)
"""
import argparse
import datetime as dt
import json
import random
import sys

from . import config, dashboard, explanations, progress, report, selector, shuffle
from .pool import ROOT, Pool, ecfr_links, is_calculation

MINUTES_TO_QUESTIONS = 1.5  # ~40 s per question including feedback


def figure_file(q):
    if not q["figure"]:
        return None
    f = ROOT / "data" / "figures" / f"{q['figure']}.png"
    return str(f) if f.exists() else None


def shown_order(q, attempts, cfg=None):
    cfg = cfg or config.load()
    return shuffle.order(q, shuffle.attempts_so_far(attempts, q["id"]), cfg["shuffle_choices"])


def public(q, shown=None):
    """A question without its answer key, choices lettered in display order."""
    d = {k: q[k] for k in ("id", "question", "choices", "figure", "subelement", "group")}
    if shown:
        d["choices"] = shuffle.display(q, shown)
    d["figure_file"] = figure_file(q)
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("next")
    p.add_argument("-n", type=int, help="number of questions (default: daily_questions in data/config.json)")
    p.add_argument("--minutes", type=int, help="session length; sets -n at ~1.5 questions/minute")
    p.add_argument("--subelement", help="limit to one subelement, e.g. E5")
    p.add_argument("--calc", action="store_true", help="only questions that likely need a calculation")
    p.add_argument("--seed", type=int)
    p = sub.add_parser("answer")
    p.add_argument("id")
    p.add_argument("choice")
    p.add_argument("--mode", default="study")
    p.add_argument("--exam-id")
    p.add_argument("--unsure", action="store_true", help="a guess, or review it again soon")
    p = sub.add_parser("flag", help="mark a question unsure so it returns in a day")
    p.add_argument("id")
    p = sub.add_parser("formula")
    p.add_argument("id")
    p.add_argument("result", choices=["correct", "incorrect"])
    p = sub.add_parser("show")
    p.add_argument("id")
    p = sub.add_parser("exam")
    p.add_argument("--seed", type=int)
    sub.add_parser("stats")
    p = sub.add_parser("explain")
    p.add_argument("id")
    p = sub.add_parser("explain-save", help="save an explanation read from stdin")
    p.add_argument("id")
    p.add_argument("--add", action="store_true", help="append more detail to the saved explanation")
    p.add_argument("--source", action="append", default=[])
    sub.add_parser("dashboard")
    args = ap.parse_args(argv)

    pool = Pool()
    if args.cmd == "next":
        cfg = config.load()
        n = args.n or (round(args.minutes * MINUTES_TO_QUESTIONS) if args.minutes else cfg["daily_questions"])
        attempts = progress.load()
        st = progress.state(attempts)
        pace = report.pacing(cfg, len(pool), len(st), attempts, progress.now())
        ids = selector.pick(pool, st, n, random.Random(args.seed), subelement=args.subelement, calc=args.calc,
                            min_new=max(pace["new_per_study_day_needed"], cfg.get("new_per_day_goal") or 0) * n / cfg["daily_questions"]
                            if pace and not args.subelement else 0)
        out = []
        for i in ids:
            d = public(pool.questions[i], shown_order(pool.questions[i], attempts, cfg))
            d["status"] = "review" if i in st else "new"
            # Proven calculations are reviewed by formula only; everything else by full answer.
            d["ask_for"] = "formula" if is_calculation(pool.questions[i]) and st.get(i, {}).get("proven") else "answer"
            out.append(d)
        print(json.dumps({"count": len(out), "questions": out}, indent=1))
    elif args.cmd == "answer":
        q = pool.questions.get(args.id.upper())
        choice = args.choice.upper()
        if not q or choice not in "ABCD" or len(choice) != 1:
            sys.exit(f"unknown question or choice: {args.id} {args.choice}")
        shown = shown_order(q, progress.load())
        pool_choice = shuffle.to_pool(shown, choice)  # progress stores the pool's letter
        ok = pool_choice == q["answer"]
        progress.record(q["id"], pool_choice, ok, mode=args.mode, exam_id=args.exam_id)
        if args.unsure:
            progress.record(q["id"], "-", ok, mode="flag")
        print(json.dumps({"id": q["id"], "correct": ok, "your_answer": choice,
                          "correct_answer": shuffle.to_display(shown, q["answer"]),
                          "correct_text": q["choices"][q["answer"]], "refs": q["refs"]}))
    elif args.cmd == "flag":
        q = pool.questions.get(args.id.upper())
        if not q:
            sys.exit(f"unknown question: {args.id}")
        progress.record(q["id"], "-", True, mode="flag")
        print(json.dumps({"id": q["id"], "flagged": "unsure; back for review in a day"}))
    elif args.cmd == "formula":
        q = pool.questions.get(args.id.upper())
        if not q:
            sys.exit(f"unknown question: {args.id}")
        progress.record(q["id"], "-", args.result == "correct", mode="formula")
        print(json.dumps({"id": q["id"], "recorded": f"formula {args.result}"}))
    elif args.cmd == "show":
        q = pool.questions.get(args.id.upper())
        if not q:
            sys.exit(f"unknown question: {args.id}")
        print(json.dumps({**q, "figure_file": figure_file(q), "ecfr_links": ecfr_links(q["refs"]), "group_title": pool.groups[q["group"]],
                          "subelement_title": pool.subelements[q["subelement"]]["title"]}, indent=1))
    elif args.cmd == "exam":
        ids = selector.mock_exam(pool, random.Random(args.seed))
        attempts = progress.load()
        print(json.dumps({"exam_id": dt.datetime.now().strftime("%Y%m%d-%H%M%S"), "count": len(ids), "pass_score": report.PASS_SCORE,
                          "questions": [public(pool.questions[i], shown_order(pool.questions[i], attempts)) for i in ids]}, indent=1))
    elif args.cmd == "explain":
        q = pool.questions.get(args.id.upper())
        if not q:
            sys.exit(f"unknown question: {args.id}")
        e = explanations.load().get(q["id"])
        print(json.dumps({"id": q["id"], "saved": e, "ecfr_links": ecfr_links(q["refs"])}, indent=1))
    elif args.cmd == "explain-save":
        qid = args.id.upper()
        if qid not in pool.questions:
            sys.exit(f"unknown question: {args.id}")
        text = sys.stdin.read().strip()
        if not text:
            sys.exit("no explanation text on stdin")
        entry = explanations.save(qid, text, args.source, add=args.add)
        print(json.dumps({"id": qid, "saved": True, "addenda": len(entry["addenda"])}))
    elif args.cmd == "stats":
        attempts = progress.load()
        print(json.dumps(report.build(pool, attempts, progress.state(attempts)), indent=1))
    elif args.cmd == "dashboard":
        attempts = progress.load()
        out = progress.PROGRESS_PATH.with_name("dashboard.html")
        out.write_text(dashboard.render(report.build(pool, attempts, progress.state(attempts))))
        print(json.dumps({"written": str(out)}))
