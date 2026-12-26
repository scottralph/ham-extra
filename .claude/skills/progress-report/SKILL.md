---
name: progress-report
description: Report Extra class study progress and exam readiness, showing which questions and subelements are strong or weak. Use when the user asks how they are doing, what to focus on, their weak areas, their readiness, or their study history.
---

# Progress report

```bash
python3 scripts/study.py stats
```

Present, briefly and in this order:

0. **Countdown:** from `pacing`, days to the exam (Hamvention, May 21-23, 2027) and to the ready-by date, questions
   still unseen, how many new questions a study day it takes to finish the first pass, and whether they are behind.
1. **Readiness:** `estimated_exam_score` out of `exam_size`, against the pass score (`pass_score`, 37 of 50).
   The estimate treats each question's most recent result as the chance of getting it right and unseen
   questions as 25%, weighted by how many exam questions each subelement has. It is rough and
   optimistic early on; say so, and don't promise a result.
2. **Coverage:** questions seen, mastered (answered correctly several times over increasing intervals) and due for review now,
   study days, and last-7-day accuracy.
3. **By subelement:** a compact table of title, exam questions, seen / pool, mastered, accuracy.
   Rank them by `exam_questions` times the share not mastered to name the 2 or 3 areas where time
   pays off most.
4. **Formula practice:** if `formula_recall.attempts` is above zero, give its accuracy and question count.
5. **Mock exams:** `exam_history` scores over time, if any.
6. **Trouble questions:** the ids in `trouble` (missed repeatedly). Offer explanations or mnemonics for them.
7. **Recently missed:** list `missed_recently` ids and offer to run `explain-question` or a focused session
   (`study-session` with `--subelement`).

If there is no history yet, say so and suggest a first 10-minute session. Never edit `data/progress.jsonl` by hand.

## Dashboard

For a visual view of progress against targets (pass line 37/50, study goal 45/50, and the same
74% / 90% targets scaled to each subelement), generate the page and tell the user where it is:

```bash
python3 scripts/study.py dashboard
```

It writes `data/dashboard.html` (git-ignored, self-contained, works offline). Offer to open it with
the Browser pane or `open data/dashboard.html`.
