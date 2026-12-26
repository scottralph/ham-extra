---
name: study-session
description: Run a daily Extra class study session of about 10 to 30 minutes, quizzing one question at a time and recording right and wrong answers. Use when the user wants to study, practice, drill, be quizzed, or take a mock exam for the amateur radio Extra exam.
---

# Study session

Quiz the user from the Extra pool, grade each answer, and record it. All state lives in
`data/progress.jsonl` (git-ignored, personal) and is managed by `scripts/study.py`.
Questions are chosen by spaced repetition (missed and due questions first) and by the
exam blueprint (more new questions from subelements that have more exam questions).

## Before the first question

1. Check for a pool update (quiet, at most weekly, never blocks studying):

   ```bash
   python3 scripts/fetch_pool.py --check
   ```

   If `status` is `update_available`, tell the user in one line and offer the `refresh-question-pool`
   skill after the session. Do not change the pool mid-session. If `skipped`, `up_to_date` or
   `unavailable`, say nothing.
2. Run `python3 scripts/study.py stats` and read `pacing`. Open with one short line: days to the exam,
   and whether the first pass is on plan (`first_pass_behind_by`). If they are behind, suggest the longer
   session length. Don't lecture.

## Setup

Ask how long they have if they didn't say (default 10 minutes). Roughly 1.5 questions per minute:
10 min is about 15 questions, 30 min is about 45.

```bash
python3 scripts/study.py next --minutes 10
```

Options: `-n COUNT` instead of minutes, `--subelement E5` to drill one area. For a full
50-question practice exam (one question per group, pass is 37) use `python3 scripts/study.py exam`;
it returns an `exam_id`. Record each answer with `--mode exam --exam-id <exam_id>` so the score is
kept in the exam history.

Reviews include questions the user keeps missing ("trouble" questions), but the selector caps them at
about a quarter of a session so it never hammers. When one of those comes up and they miss it again,
offer a quick memory hook or mnemonic along with the explanation.

The output has no answers; never look the answer up with `show` before the user has answered.

## Loop, one question at a time

1. Show the question id, its status (new or review), the question text and choices A-D. If `figure_file`
   is set, send that PNG to the user with the SendUserFile tool (display "render") before asking, and
   say which figure it is. If the file is missing, name the figure and point to `data/raw/extra_figures.pdf`.
2. Wait for a letter. Accept "skip" (don't record it) or "stop" / "done" (end the session).
3. Record it: `python3 scripts/study.py answer E1A01 B` (in exam mode add `--mode exam --exam-id <exam_id>`).
4. Reply in one or two lines: correct or incorrect, and the correct answer with its text. For a
   correct answer, just move on. Add at most a short memory hook if one is obviously useful.
5. If incorrect, offer: "Want the explanation and derivation? (e) or next (enter)". Only explain when
   asked, following the `explain-question` skill. In exam mode, hold all explanations until the end.

## Formula mode (calculation questions)

For math questions the goal can be knowing the right relationship, not grinding the arithmetic. When
the user asks for formula practice (or a "formula session"), pull likely calculation questions:

```bash
python3 scripts/study.py next --calc --minutes 10
```

The filter is a heuristic. If a question turns out to be plain recall (a band edge, a rule, a number
to memorize), skip it silently and use the next one. For each real calculation question:

1. Show the question and the choices, but ask: "What relationship would you use? Write it as an equation."
   Do not ask for the number.
2. Judge their equation yourself. Accept any algebraically equivalent form (`R = V/I`, `V = I*R`,
   `I = V/R`), any reasonable notation (`pi`, `π`, `sqrt`, `^`, `log10`), and any symbol names that
   are clearly defined. Mark it incorrect for a wrong relationship, a missing term, a wrong factor
   (for example `10 log` where `20 log` applies), or a wrong exponent. Units and setup count (for
   example "convert kHz to Hz first") only if the user raised them.
3. Say correct or incorrect in one line. If incorrect, give the right equation, define the symbols, and
   note how it differs from theirs. Optionally offer to run the numbers (the `explain-question` skill).
4. Record it: `python3 scripts/study.py formula E5B04 correct` (or `incorrect`).

Formula results are logged separately from exam answers: they don't move a question through spaced
repetition and don't change the exam-score estimate, since picking the right formula isn't the same as
getting the exam question right. They show up under `formula_recall` in `stats`. If the user wants the
number checked too, ask for it, then record the real answer with `answer` as usual.

## Wrap-up

When the set is finished or the user stops, run `python3 scripts/study.py stats` and give a short
summary: questions answered, number correct, which subelements were weakest this session, the missed
question ids (offer to explain any they skipped), and how many reviews are due. In exam mode, give the
score out of 50 and whether it clears 37, then compare with earlier mock exams (`exam_history` in `stats`).
