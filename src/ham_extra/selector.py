"""Choose what to study: due reviews first, new questions weighted by the exam blueprint."""
import math
import random

from .pool import Pool, is_calculation
from .progress import MASTERED_BOX, now

DUE_SHARE = 0.7      # at most this share of a session is reviews, so new material keeps flowing
MAX_NEW_QUOTA = 0.6   # a pace-driven new-question quota never takes more than this share of a session
TROUBLE_SHARE = 0.25  # at most this share of a session is repeat-trouble questions: focus without hammering


def pick(pool: Pool, st: dict, n: int, rng: random.Random = None, at=None, subelement=None, calc=False, min_new=0):
    rng = rng or random.Random()
    at = at or now()
    ids = [i for i, q in pool.questions.items() if subelement in (None, q["subelement"]) and (not calc or is_calculation(q))]
    due = sorted((i for i in ids if i in st and st[i]["due"] <= at), key=lambda i: st[i]["due"])
    new = [i for i in ids if i not in st]

    # The pace quota may be fractional (a single question is "half a new question"), so round it
    # randomly: over many single questions the mix of new and review matches the quota.
    quota = min(min_new, n * MAX_NEW_QUOTA)
    quota = math.floor(quota) + (rng.random() < quota - math.floor(quota))
    max_due = n if not new else min(math.ceil(n * DUE_SHARE), n - min(quota, len(new)))
    max_trouble = max(1, math.ceil(n * TROUBLE_SHARE))
    chosen, trouble = [], 0
    for i in due:
        if len(chosen) >= max_due:
            break
        if st[i]["trouble"]:
            if trouble >= max_trouble:
                continue
            trouble += 1
        chosen.append(i)

    # New questions: choose the subelement in proportion to its exam weight, discounted by how
    # much of it is already mastered, so effort follows both the blueprint and your gaps.
    pools = {}
    for i in new:
        pools.setdefault(pool.questions[i]["subelement"], []).append(i)
    for v in pools.values():
        rng.shuffle(v)
    while len(chosen) < n and pools:
        codes = list(pools)
        weights = []
        for c in codes:
            total = len(pool.by_subelement(c))
            mastered = sum(1 for q in pool.by_subelement(c) if st.get(q["id"], {}).get("box", 0) >= MASTERED_BOX)
            weights.append(pool.subelements[c]["exam_questions"] * (1 - mastered / total + 0.05))
        c = rng.choices(codes, weights)[0]
        chosen.append(pools[c].pop())
        if not pools[c]:
            del pools[c]

    # Still short (small pool or little new material): top up with not-yet-due, lowest box first.
    if len(chosen) < n:
        rest = sorted((i for i in ids if i in st and i not in chosen), key=lambda i: (st[i]["box"], st[i]["due"]))
        chosen += rest[: n - len(chosen)]
    rng.shuffle(chosen)
    return chosen


def mock_exam(pool: Pool, rng: random.Random = None):
    """One question from each group, as on the real exam (50 questions)."""
    rng = rng or random.Random()
    ids = []
    for code, s in pool.subelements.items():
        groups = sorted({q["group"] for q in pool.by_subelement(code)})
        for g in groups:
            ids.append(rng.choice(pool.by_group(g))["id"])
    return ids
