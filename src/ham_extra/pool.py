"""Load the parsed Extra question pool (data/extra_pool.json)."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POOL_PATH = Path(os.environ.get("HAM_EXTRA_POOL", ROOT / "data" / "extra_pool.json"))


def is_calculation(q) -> bool:
    """Likely needs a calculation: numeric answer choices and a number in the question (or 'calculate')."""
    numeric = sum(bool(re.search(r"\d", c)) for c in q["choices"].values()) >= 3
    return numeric and (bool(re.search(r"\d", q["question"])) or "calculate" in q["question"].lower())


def ecfr_links(refs: str):
    """Links to 47 CFR Part 97 sections cited in a question's refs, e.g. '97.305, 97.307(b)'."""
    out = []
    for r in re.findall(r"97\.\d+", refs or ""):
        url = f"https://www.ecfr.gov/current/title-47/part-97/section-{r}"
        if url not in out:
            out.append(url)
    return out


class Pool:
    def __init__(self, path: Path = POOL_PATH):
        data = json.loads(Path(path).read_text())
        self.meta = data
        self.questions = {q["id"]: q for q in data["questions"]}
        self.subelements = data["subelements"]  # code -> {title, exam_questions, groups, ...}
        self.groups = data["groups"]

    def __len__(self):
        return len(self.questions)

    def by_subelement(self, code):
        return [q for q in self.questions.values() if q["subelement"] == code]

    def by_group(self, code):
        return [q for q in self.questions.values() if q["group"] == code]

    @property
    def exam_size(self):
        return sum(s["exam_questions"] for s in self.subelements.values())
