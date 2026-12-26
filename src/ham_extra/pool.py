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
