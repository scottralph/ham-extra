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
2. Run `python3 scripts/study.py stats` and read `today` and `pacing`. If they already answered today's target, say so and ask whether they want more. Otherwise open with one short line: days to the exam,
   and whether the first pass is on plan (`first_pass_behind_by`). If they are behind, suggest the longer
   session length. Don't lecture.

## Setup

The daily target is `daily_questions` in `data/config.json` (10). With no length given, run `next` with no
options to get that many. If they name a length instead, use `--minutes` (about 1.5 questions a minute: 10 min is
about 15 questions, 30 min is about 45). They can always keep going past the target; offer another batch at the end.

```bash
python3 scripts/study.py next            # the daily set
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

Choices are shuffled when shown (`shuffle_choices` in `data/config.json`), because real exams may scramble them. Always use the letters in `next` output and the `answer` result; `show` and the explanations use the pool's own order, so refer to answers by their text, not their letter, when explaining.

## Loop, one question at a time

1. Show the question id, its status (new or review), the question text and choices A-D. If `figure_file`
   is set, send that PNG to the user with the SendUserFile tool (display "render") before asking, and
   say which figure it is. If the file is missing, name the figure and point to `data/raw/extra_figures.pdf`.
2. Wait for a letter. Accept "skip" (don't record it) or "stop" / "done" (end the session).
3. Record it: `python3 scripts/study.py answer E1A01 B`, adding `--unsure` when the user says they guessed, are unsure, or want it back soon (it returns in a day and earns half credit in the score estimate). To flag a question after the fact, `python3 scripts/study.py flag E1A01`. Also (in exam mode add `--mode exam --exam-id <exam_id>`).
4. Reply in one or two lines: correct or incorrect, and the correct answer with its text. For a
   correct answer, just move on. Add at most a short memory hook if one is obviously useful.
5. If incorrect, offer: "Want the explanation and derivation? (e) or next (enter)". Only explain when
   asked, following the `explain-question` skill. In exam mode, hold all explanations until the end.

## Calculation questions: prove it once, then formula only

Doing the arithmetic over and over on things already mastered is wasted time. So for calculation questions:

- **First time** (`ask_for: "answer"`): the user answers normally, with the number. A correct answer
  "proves" the calculation.
- **Later reviews** (`ask_for: "formula"`): ask only "What relationship would you use? Write it as an
  equation." Do not ask for a number.

Each question in `next` output has `ask_for`. The calculation filter is a heuristic, so if a question marked
`formula` turns out to be plain recall (a band edge, a rule, a number to memorize), ask for the answer normally
and record it with `answer`.

For a `formula` question:

1. Show the question and choices, and ask for the equation.
2. Judge it yourself. Accept any algebraically equivalent form (`R = V/I`, `V = I*R`, `I = V/R`), any
   reasonable notation (`pi`, `sqrt`, `^`, `log10`), and any clearly defined symbols. Mark it incorrect for
   a wrong relationship, a missing term, a wrong factor (for example `10 log` where `20 log` applies), or
   a wrong exponent. Unit conversions count only if the user raised them.
3. Say correct or incorrect in one line. If incorrect, give the right equation, define the symbols, and
   note how it differs from theirs.
4. Record it: `python3 scripts/study.py formula E5B04 correct` (or `incorrect`).

A correct formula counts as a normal review (the question moves up a spaced-repetition box). An
incorrect formula counts as a miss and un-proves the question, so the full calculation is asked once
more next time. Formula answers on a question that was never answered correctly in full are only logged as
practice (`formula_recall` in `stats`) and do not change its review schedule.

To drill just the math questions, use `python3 scripts/study.py next --calc --minutes 10`. In that mode,
ask for the full answer on unproven questions and the formula on proven ones.

## Wrap-up

When the set is finished or the user stops, run `python3 scripts/study.py stats` and give a short
summary: questions answered, number correct, which subelements were weakest this session, the missed
question ids (offer to explain any they skipped), and how many reviews are due. In exam mode, give the
score out of 50 and whether it clears 37, then compare with earlier mock exams (`exam_history` in `stats`).
