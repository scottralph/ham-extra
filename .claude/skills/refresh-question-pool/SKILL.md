---
name: refresh-question-pool
description: Download and re-parse the complete FCC amateur radio Extra class (Element 4) question pool into data/extra_pool.json. Use when the pool may have been updated (new errata, a new 2028-2032 pool), when data/extra_pool.json is missing or stale, or when asked to pull or refresh the question pool.
---

# Refresh the Extra question pool

The FCC does not publish the question pools. They are written by the NCVEC Question
Pool Committee and released into the public domain at ncvec.org. This skill pulls
the current Extra class (Element 4) pool from there.

## The pool is pinned

`data/extra_pool.json` is the pinned pool the study tools use. A refresh never changes it by itself:
it downloads a candidate, shows the difference, and waits for the user to accept. This isolates their
study history from surprise republications.

## Steps

1. Download the candidate and diff it against the pinned pool (standard library only):

   ```bash
   python3 scripts/fetch_pool.py
   ```

   It reads the release page (`PAGE_URL`), takes the first `Public Release ... .docx` link (the page
   lists newest errata first), downloads the pool, figures PDF and diagram page images into
   `data/raw/candidate/`, parses and validates, and prints added, removed and changed questions.

2. Check the result. A clean run has no `WARNING:` lines. The validator checks four choices per question,
   a valid answer key, no duplicate IDs, group counts, withdrawn questions absent, and group sizes that
   match the errata's "leaving N questions" statements.

3. Tell the user what changed: the new document title and errata date (`document_title` in
   `data/extra_pool.candidate.json`), question counts, the ids added, removed or changed, and especially any
   `answer_key_changed` ids (their history was graded against the old key).

4. Only after the user agrees, promote it:

   ```bash
   python3 scripts/fetch_pool.py --accept
   ```

   This replaces the pinned pool, updates `data/raw/` and re-extracts the figure PNGs. Commit the result.

5. If the parse fails or the validator warns, do not hand-edit the JSON. Look at the source `.docx`
   structure and fix the parser in `scripts/fetch_pool.py`. If the figure count check fails after
   `--accept`, the diagram page layout changed: re-measure the crop boxes in `scripts/extract_figures.py`.

`python3 scripts/fetch_pool.py --check` only asks whether a newer release exists (at most once a week,
`--force` to override). The study-session skill runs it quietly at the start of a session.

## When the pool rolls over

The Extra pool is 2024-2028 (valid through June 30, 2028). For the next pool, find the new release
page from https://www.ncvec.org/index.php/amateur-question-pools, update `PAGE_URL`, and
adjust the title/pool-year wording. Do not assume the layout is unchanged; verify counts.

## Notes

- Questions with a figure have `figure` set (e.g. `E5-1`); the cropped images are in
  `data/figures/` and the original PDF is `data/raw/extra_figures.pdf`.
- Downloaded files are untrusted input: the script only unzips the docx and reads text from
  its XML; it never executes anything from it.
