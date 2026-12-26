"""Command-line interface used by the study skills. All commands print JSON.

    python3 scripts/study.py next -n 15            questions to study (answers withheld)
    python3 scripts/study.py answer E1A01 B        grade and record an answer
    python3 scripts/study.py next --calc           only calculation questions (formula practice)
    python3 scripts/study.py formula E5B04 correct record formula-recall practice (not an exam answer)
    python3 scripts/study.py show E1A01            full question with answer and rule refs
    python3 scripts/study.py exam                  50-question mock exam (answers withheld)
    python3 scripts/study.py stats                 progress report
    python3 scripts/study.py dashboard             write data/dashboard.html (targets vs progress)
"""
import argparse
import json
import random
import sys

from . import dashboard, progress, report, selector
from .pool import Pool

MINUTES_TO_QUESTIONS = 1.5  # ~40 s per question including feedback


def public(q):
    """A question without its answer key."""
    return {k: q[k] for k in ("id", "question", "choices", "figure", "subelement", "group")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("next")
    p.add_argument("-n", type=int)
    p.add_argument("--minutes", type=int, help="session length; sets -n at ~1.5 questions/minute")
    p.add_argument("--subelement", help="limit to one subelement, e.g. E5")
    p.add_argument("--calc", action="store_true", help="only questions that likely need a calculation")
    p.add_argument("--seed", type=int)
    p = sub.add_parser("answer")
    p.add_argument("id")
    p.add_argument("choice")
    p.add_argument("--mode", default="study")
    p = sub.add_parser("formula")
    p.add_argument("id")
    p.add_argument("result", choices=["correct", "incorrect"])
    p = sub.add_parser("show")
    p.add_argument("id")
    p = sub.add_parser("exam")
    p.add_argument("--seed", type=int)
    sub.add_parser("stats")
    sub.add_parser("dashboard")
    args = ap.parse_args(argv)

    pool = Pool()
    if args.cmd == "next":
        n = args.n or round((args.minutes or 10) * MINUTES_TO_QUESTIONS)
        st = progress.state(progress.load())
        ids = selector.pick(pool, st, n, random.Random(args.seed), subelement=args.subelement, calc=args.calc)
        out = []
        for i in ids:
            d = public(pool.questions[i])
            d["status"] = "review" if i in st else "new"
            out.append(d)
        print(json.dumps({"count": len(out), "questions": out}, indent=1))
    elif args.cmd == "answer":
        q = pool.questions.get(args.id.upper())
        choice = args.choice.upper()
        if not q or choice not in "ABCD" or len(choice) != 1:
            sys.exit(f"unknown question or choice: {args.id} {args.choice}")
        ok = choice == q["answer"]
        progress.record(q["id"], choice, ok, mode=args.mode)
        print(json.dumps({"id": q["id"], "correct": ok, "your_answer": choice, "correct_answer": q["answer"],
                          "correct_text": q["choices"][q["answer"]], "refs": q["refs"]}))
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
        print(json.dumps({**q, "group_title": pool.groups[q["group"]],
                          "subelement_title": pool.subelements[q["subelement"]]["title"]}, indent=1))
    elif args.cmd == "exam":
        ids = selector.mock_exam(pool, random.Random(args.seed))
        print(json.dumps({"count": len(ids), "pass_score": report.PASS_SCORE,
                          "questions": [public(pool.questions[i]) for i in ids]}, indent=1))
    elif args.cmd == "stats":
        attempts = progress.load()
        print(json.dumps(report.build(pool, attempts, progress.state(attempts)), indent=1))
    elif args.cmd == "dashboard":
        attempts = progress.load()
        out = progress.PROGRESS_PATH.with_name("dashboard.html")
        out.write_text(dashboard.render(report.build(pool, attempts, progress.state(attempts))))
        print(json.dumps({"written": str(out)}))
