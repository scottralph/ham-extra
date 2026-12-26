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
    assert "Pass line" in page and page.count("<tr>") == 11


def test_formula_mode_is_separate(tmp_path):
    path = tmp_path / "p.jsonl"
    progress.record("E5B04", "-", True, mode="formula", path=path)
    att = progress.load(path)
    assert progress.state(att) == {}
    r = report.build(pool, att, progress.state(att))
    assert r["formula_recall"]["attempts"] == 1 and r["attempts"] == 0


def test_calc_filter():
    ids = selector.pick(pool, {}, 30, random.Random(0), calc=True)
    assert ids and all(__import__("ham_extra.pool", fromlist=["x"]).is_calculation(pool.questions[i]) for i in ids)
