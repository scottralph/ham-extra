"""Shuffle the A-D order of answer choices when a question is shown.

Real exam sessions may scramble the choices, so memorizing "the answer is C" is a trap. The order is
deterministic for a given question and attempt number: `next` and `answer` agree on it without storing
anything, and asking for the same unanswered question twice shows the same order.
"""
import random
import re

LETTERS = "ABCD"
# Choices that point at other choices ("All of the above", "Both A and B") break if shuffled.
_REFERS = re.compile(r"\b(all|none|both|neither) of the (above|these|choices)\b|\b[A-D]\b( and | or |, )\b[A-D]\b", re.I)


def attempts_so_far(attempts, qid):
    """Answers already recorded for this question (flags and formula practice don't count)."""
    return sum(1 for a in attempts if a["id"] == qid and a["choice"] != "-")


def order(q, n_prev, enabled=True):
    """Pool letters in display order: result[0] is the pool letter shown as A, and so on."""
    letters = list(LETTERS)
    if enabled and not any(_REFERS.search(t) for t in q["choices"].values()):
        random.Random(f"{q['id']}:{n_prev}").shuffle(letters)
    return letters


def display(q, shown):
    """The question's choices re-lettered A-D in display order."""
    return {LETTERS[i]: q["choices"][pool_letter] for i, pool_letter in enumerate(shown)}


def to_pool(shown, displayed_letter):
    return shown[LETTERS.index(displayed_letter)]


def to_display(shown, pool_letter):
    return LETTERS[shown.index(pool_letter)]
