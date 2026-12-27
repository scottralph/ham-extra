import datetime as dt
import random

from ham_extra import progress, report, selector
from ham_extra.pool import Pool

pool = Pool()
T0 = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)


def log(tmp_path, entries):
    path = tmp_path / "p.jsonl"
    for qid, ok, day in entries:
        progress.record(qid, "A", ok, path=path, ts=T0 + dt.timedelta(days=day))
    return progress.state(progress.load(path))


def test_pool_matches_blueprint():
    assert pool.exam_size == 50
    for code, s in pool.subelements.items():
        assert len({q["group"] for q in pool.by_subelement(code)}) == s["groups"]


def test_mock_exam_one_per_group():
    ids = selector.mock_exam(pool, random.Random(0))
    assert len(ids) == 50 and len({pool.questions[i]["group"] for i in ids}) == 50


def test_leitner_boxes(tmp_path):
    st = log(tmp_path, [("E1A01", True, 0), ("E1A01", True, 1), ("E1A01", False, 3), ("E1A02", True, 0)])
    assert st["E1A01"]["box"] == 1 and st["E1A02"]["box"] == 2
    assert st["E1A01"]["due"] == T0 + dt.timedelta(days=4)


def test_pick_reviews_due_first_and_skips_not_due(tmp_path):
    st = log(tmp_path, [("E1A01", False, 0), ("E1A02", True, 0), ("E1A02", True, 0), ("E1A02", True, 0)])
    at = T0 + dt.timedelta(days=2)  # A01 due (day 1), A02 in box 4 not due
    ids = selector.pick(pool, st, 10, random.Random(0), at=at)
    assert "E1A01" in ids and "E1A02" not in ids and len(set(ids)) == 10


def test_new_questions_follow_blueprint():
    counts = {}
    for seed in range(40):
        for i in selector.pick(pool, {}, 20, random.Random(seed)):
            counts[i[:2]] = counts.get(i[:2], 0) + 1
    assert counts["E7"] > counts["E3"] > counts["E0"]


def test_report(tmp_path):
    path = tmp_path / "p.jsonl"
    progress.record("E1A01", "A", False, path=path)
    att = progress.load(path)
    r = report.build(pool, att, progress.state(att))
    assert r["seen"] == 1 and r["missed_recently"] == ["E1A01"]


def test_dashboard_renders(tmp_path):
    from ham_extra import dashboard
    path = tmp_path / "p.jsonl"
    progress.record("E1A01", "A", True, path=path)
    att = progress.load(path)
    page = dashboard.render(report.build(pool, att, progress.state(att)))
    assert "Pass line" in page and page.count("<tr>") >= 11 and "Questions seen vs plan" in page


def test_unproven_formula_is_only_practice(tmp_path):
    path = tmp_path / "p.jsonl"
    progress.record("E5B04", "-", True, mode="formula", path=path)
    att = progress.load(path)
    assert progress.state(att) == {}
    r = report.build(pool, att, progress.state(att))
    assert r["formula_recall"]["attempts"] == 1 and r["attempts"] == 0


def test_proven_formula_counts_as_review(tmp_path):
    path = tmp_path / "p.jsonl"
    for mode, ok, day in [("study", True, 0), ("formula", True, 2)]:
        progress.record("E5B04", "-", ok, mode=mode, path=path, ts=T0 + dt.timedelta(days=day))
    st = progress.state(progress.load(path))
    assert st["E5B04"]["box"] == 3 and st["E5B04"]["proven"]
    progress.record("E5B04", "-", False, mode="formula", path=path, ts=T0 + dt.timedelta(days=9))
    st = progress.state(progress.load(path))
    assert st["E5B04"]["box"] == 1 and not st["E5B04"]["proven"]  # must redo the calculation


def test_calc_filter():
    ids = selector.pick(pool, {}, 30, random.Random(0), calc=True)
    assert ids and all(__import__("ham_extra.pool", fromlist=["x"]).is_calculation(pool.questions[i]) for i in ids)


def test_trouble_is_capped_per_session(tmp_path):
    entries = []
    for n, qid in enumerate(f"E1A{k:02d}" for k in range(1, 9)):
        entries += [(qid, False, 0), (qid, True, 0), (qid, False, 0), (qid, False, 0)]  # 3 lapses -> trouble
    st = log(tmp_path, entries)
    assert all(st[i]["trouble"] for i in st)
    ids = selector.pick(pool, st, 12, random.Random(0), at=T0 + dt.timedelta(days=30))
    assert sum(1 for i in ids if i in st) <= 3  # ceil(12 * 0.25)


def test_slip_on_known_question_costs_two_boxes(tmp_path):
    st = log(tmp_path, [("E1A01", True, 0)] * 4 + [("E1A01", False, 1)])
    assert st["E1A01"]["box"] == 3  # was box 5


def test_exam_history_and_ecfr():
    from ham_extra.pool import ecfr_links
    att = [{"ts": "2026-02-01T00:00:00+00:00", "id": f"E1A{i:02d}", "choice": "A", "correct": i % 2 == 0,
            "mode": "exam", "exam_id": "x"} for i in range(1, 11)]
    h = report.exam_history(att, 37)
    assert h == [{"exam_id": "x", "date": "2026-02-01", "answered": 10, "correct": 5, "passed": False}]
    assert ecfr_links("97.305, 97.307(b)")[1].endswith("section-97.307")


def test_explanations_roundtrip(tmp_path):
    from ham_extra import explanations
    p = tmp_path / "e.json"
    explanations.save("E1A01", "base", ["https://a"], path=p)
    e = explanations.save("E1A01", "more", ["https://b"], add=True, path=p)
    assert e["text"] == "base" and e["addenda"][0]["text"] == "more" and len(e["sources"]) == 2


def test_new_quota_when_behind_pace():
    # lots of due reviews, but the pace requires 6 new questions in a session of 10
    st = {}
    for k in range(1, 40):
        st[f"E1A{k:02d}"] = {"box": 1, "due": T0, "trouble": False, "last_correct": True}
    ids = selector.pick(pool, st, 10, random.Random(0), at=T0 + dt.timedelta(days=5), min_new=6)
    assert sum(1 for i in ids if i not in st) == 6
    ids = selector.pick(pool, st, 10, random.Random(0), at=T0 + dt.timedelta(days=5))
    assert sum(1 for i in ids if i not in st) == 3  # default: at most 70% reviews


def test_today_progress(tmp_path):
    path = tmp_path / "p.jsonl"
    progress.record("E1A01", "A", True, path=path)
    att = progress.load(path)
    r = report.build(pool, att, progress.state(att), cfg={"daily_questions": 10, "goal_rate": 0.9, "ready_by": None})
    assert r["today"] == {"answered": 1, "goal": 10, "new": 1, "new_goal": None} and r["pacing"] is None


def test_unsure_flag(tmp_path):
    path = tmp_path / "p.jsonl"
    for ts_day, qid, ok in [(0, "E1A01", True), (0, "E1A01", True)]:
        progress.record(qid, "A", ok, path=path, ts=T0 + dt.timedelta(days=ts_day))
    progress.record("E1A01", "-", True, mode="flag", path=path, ts=T0 + dt.timedelta(days=1))
    att = progress.load(path)
    st = progress.state(att)
    assert st["E1A01"]["box"] == 1 and st["E1A01"]["unsure"] and st["E1A01"]["attempts"] == 2
    assert st["E1A01"]["due"] == T0 + dt.timedelta(days=2)
    r = report.build(pool, att, st, cfg={"daily_questions": 10, "goal_rate": 0.9, "ready_by": None})
    assert r["attempts"] == 2 and report.credit(st["E1A01"]) == 0.5
    progress.record("E1A01", "A", True, path=path, ts=T0 + dt.timedelta(days=2))
    assert not progress.state(progress.load(path))["E1A01"]["unsure"]  # a fresh answer clears it


def test_single_questions_mix_new_and_review():
    st = {f"E1A{k:02d}": {"box": 1, "due": T0, "trouble": False, "last_correct": True} for k in range(1, 40)}
    at = T0 + dt.timedelta(days=5)
    new = sum(1 for seed in range(400)
              if selector.pick(pool, st, 1, random.Random(seed), at=at, min_new=0.5)[0] not in st)
    assert 140 < new < 260  # about half


def test_shuffle_round_trip_and_stability():
    from ham_extra import shuffle
    q = next(iter(pool.questions.values()))
    shown = shuffle.order(q, 0)
    assert sorted(shown) == list("ABCD") and shown == shuffle.order(q, 0)
    assert shuffle.order(q, 0, enabled=False) == list("ABCD")
    shown_choices = shuffle.display(q, shown)
    # the text shown under the displayed answer letter is the pool's correct text
    d = shuffle.to_display(shown, q["answer"])
    assert shown_choices[d] == q["choices"][q["answer"]]
    assert shuffle.to_pool(shown, d) == q["answer"]
