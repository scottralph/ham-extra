---
name: study-session
description: Run a daily Extra class study session of about 10 to 30 minutes, quizzing one question at a time and recording right and wrong answers. Use when the user wants to study, practice, drill, be quizzed, or take a mock exam for the amateur radio Extra exam.
---

# Study session

Quiz the user from the Extra pool, grade each answer, and record it. All state lives in
`data/progress.jsonl` (git-ignored, personal) and is managed by `scripts/study.py`.
Questions are chosen by spaced repetition (missed and due questions first) and by the
exam blueprint (more new questions from subelements that have more exam questions).

## Setup

Ask how long they have if they didn't say (default 10 minutes). Roughly 1.5 questions per minute:
10 min is about 15 questions, 30 min is about 45.

```bash
python3 scripts/study.py next --minutes 10
```

Options: `-n COUNT` instead of minutes, `--subelement E5` to drill one area. For a full
50-question practice exam (one question per group, pass is 37) use `python3 scripts/study.py exam`
and record answers with `--mode exam`.

The output has no answers; never look the answer up with `show` before the user has answered.

## Loop, one question at a time

1. Show the question id, its status (new or review), the question text and choices A-D. If `figure` is set,
   say which figure it needs (diagrams are in `data/raw/extra_figures.pdf`, figure E5-1 etc.) and ask them
   to open it.
2. Wait for a letter. Accept "skip" (don't record it) or "stop" / "done" (end the session).
3. Record it: `python3 scripts/study.py answer E1A01 B` (add `--mode exam` in exam mode).
4. Reply in one or two lines: correct or incorrect, and the correct answer with its text. For a
   correct answer, just move on. Add at most a short memory hook if one is obviously useful.
5. If incorrect, offer: "Want the explanation and derivation? (e) or next (enter)". Only explain when
   asked, following the `explain-question` skill. In exam mode, hold all explanations until the end.

## Wrap-up

When the set is finished or the user stops, run `python3 scripts/study.py stats` and give a short
summary: questions answered, number correct, which subelements were weakest this session, the missed
question ids (offer to explain any they skipped), and how many reviews are due. In exam mode, give the
score out of 50 and whether it clears 37.
