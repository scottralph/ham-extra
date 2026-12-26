---
name: explain-question
description: Explain why the correct answer to an Extra class question is right and why the others are wrong, with a worked derivation for math or circuit questions. Use after a missed question when the user wants an explanation or derivation, or when asked to explain or work through a specific question id like E5B04.
---

# Explain a question

Get the full record, including the answer key and rule citation:

```bash
python3 scripts/study.py show E5B04
```

If the user gives no id, use the most recently missed one (`python3 scripts/study.py stats`, `missed_recently`).

## What to write

Keep it short enough for a daily session, and scale depth to the question type.

- **Concept or rules question:** one or two sentences on why the correct choice is right, then the
  reason the user's wrong choice is tempting and wrong. Name the rule from `refs` (for example
  47 CFR 97.305) and what it says in plain words.
- **Calculation question:** a derivation. State the formula, define each symbol, substitute the
  numbers with units, and compute step by step. Show how the arithmetic lands on the answer key.
  Then give the shortcut for exam time (a rule of thumb, mental math, or an elimination trick).
  Do the arithmetic carefully, ideally checking it with Python. If your result doesn't match the
  answer key, say so plainly instead of bending the math. Recheck the question text before claiming
  the pool is wrong.
- **Figure question:** name the figure (`figure`) and walk through what to read from it. The images are
  in `data/raw/extra_figures.pdf`; you cannot see them from the JSON, so look at the PDF page if you need
  specifics, or say that you are working from the question text.

Use plain text math (`Z = R + jX`, `dB = 10 log10(P2/P1)`), not LaTeX, since this renders in a terminal.

End by saying whether it's worth a flashcard-style takeaway; one sentence the user can remember.
Missed questions already come back sooner through spaced repetition, so don't record anything here.
