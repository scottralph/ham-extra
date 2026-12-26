# ham-extra

Study tools for the FCC amateur radio **Extra class** (Element 4) examination.

## Question pool

The complete 2024-2028 Extra pool (598 active questions) is in [data/extra_pool.json](data/extra_pool.json).
The FCC does not publish the pool itself: it is written by the NCVEC Question Pool Committee and released
into the public domain at <https://www.ncvec.org/index.php/2024-2028-extra-class-question-pool-release>.

To refresh it (for example after new errata):

```bash
python3 scripts/fetch_pool.py
```

In Claude Code, the project skill `refresh-question-pool` does this and reports what changed.
Source files are kept in `data/raw/`.

## Daily study

Study happens through Claude Code skills, backed by a small Python engine in `src/ham_extra/`:

| Skill | What it does |
| --- | --- |
| `study-session` | 10 to 30 minute quiz (or 50-question mock exam), one question at a time, records every answer. Calculation questions: answer in full once, then later reviews only ask for the formula (e.g. `R = V/I`) |
| `explain-question` | On request, explains a missed question and derives the math |
| `progress-report` | Estimated exam score, weak subelements, what to study next, plus an HTML dashboard of targets (`python3 scripts/study.py dashboard`) |
| `refresh-question-pool` | Re-downloads and re-parses the pool |

Questions are chosen by spaced repetition (missed ones return sooner) and weighted by the real exam
blueprint (50 questions, one per group; 37 to pass). Your history is stored in `data/progress.jsonl`,
which is git-ignored so it stays private. The CLI behind the skills is `python3 scripts/study.py --help`.

## Plan

Daily set: 10 questions (`daily_questions` in the config).
Target: be ready for the exam at Dayton Hamvention, May 21-23, 2027 (aim for May 14), studying 7 days a week.
Dates and the study goal live in [data/config.json](data/config.json). Figure questions show their images from
`data/figures/`. Explanations are saved in `data/explanations.json` and reused, with room for added detail.
The pool is pinned: `python3 scripts/fetch_pool.py` shows what a new release changes and nothing is
adopted until `--accept`.

## Status

The core engine, skills, figures and dashboard are working. All study is through Claude Code.

## License

[MIT](LICENSE) for the code. The question pool is public domain.
