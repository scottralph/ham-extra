---
name: explain-question
description: Explain why the correct answer to an Extra class question is right and why the others are wrong, with a worked derivation for math or circuit questions. Use after a missed question when the user wants an explanation or derivation, or when asked to explain or work through a specific question id like E5B04.
---

# Explain a question

Check for a saved explanation first, then fall back to the full record:

```bash
python3 scripts/study.py explain E5B04   # saved text, sources, addenda, and eCFR links
python3 scripts/study.py show E5B04      # question, answer key, refs, figure_file, ecfr_links
```

If a saved explanation exists, show it (and any addenda) instead of rewriting it, then ask whether they want
more detail. If they do, write the extra detail and append it; never overwrite the base text unless
the user says it is wrong:

```bash
python3 scripts/study.py explain-save E5B04 --add --source <url> <<'EOF'
extra detail here
EOF
```

If nothing is saved, write the explanation as below and save it the same way without `--add`
(text on stdin, repeat `--source` per link). Save only explanations whose math you have checked.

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

**Sources:** `ecfr_links` gives the exact 47 CFR Part 97 sections for rules questions; include them. For
concepts, add a link to a relevant reference only when it genuinely helps (ARRL, a manufacturer
application note, a university course page, Wikipedia for a definition) and only after confirming it exists.
Do not invent URLs.

**Figure questions:** if `figure_file` is set, send the PNG with SendUserFile (display "render") when you walk
through it.

Use plain text math (`Z = R + jX`, `dB = 10 log10(P2/P1)`), not LaTeX, since this renders in a terminal.

End by saying whether it's worth a flashcard-style takeaway; one sentence the user can remember.
Missed questions already come back sooner through spaced repetition, so don't record any quiz result here.
