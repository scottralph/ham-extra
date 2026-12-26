---
name: refresh-question-pool
description: Download and re-parse the complete FCC amateur radio Extra class (Element 4) question pool into data/extra_pool.json. Use when the pool may have been updated (new errata, a new 2028-2032 pool), when data/extra_pool.json is missing or stale, or when asked to pull or refresh the question pool.
---

# Refresh the Extra question pool

The FCC does not publish the question pools. They are written by the NCVEC Question
Pool Committee and released into the public domain at ncvec.org. This skill pulls
the current Extra class (Element 4) pool from there.

## Steps

1. Run the fetcher from the repo root (standard library only, no install needed):

   ```bash
   python3 scripts/fetch_pool.py
   ```

   It reads the release page (`PAGE_URL` in the script), takes the first
   `Public Release ... .docx` link (the page lists the newest errata first),
   downloads it and the figures PDF to `data/raw/`, parses it, validates it,
   and writes `data/extra_pool.json`.

2. Check the result. A clean run exits 0 with no `WARNING:` lines. The validator checks
   four answer choices per question, a valid answer key, no duplicate IDs, group counts
   per subelement, withdrawn questions absent, and group sizes matching the errata's
   "leaving N questions" statements.

3. Compare with the previous version (`git diff --stat data/extra_pool.json`). Report to the
   user: the pool document title and errata date (`document_title`), question count, which IDs
   were added, removed, or changed (answer or text), and the `withdrawn` list.

4. If the parse fails or the validator warns, do not hand-edit the JSON. Look at the source
   `.docx` structure and fix the parser in `scripts/fetch_pool.py`.

## When the pool rolls over

The Extra pool is 2024-2028 (valid through June 30, 2028). For the next pool, find the new release
page from https://www.ncvec.org/index.php/amateur-question-pools, update `PAGE_URL`, and
adjust the title/pool-year wording. Do not assume the layout is unchanged; verify counts.

## Notes

- Questions with a figure have `figure` set (e.g. `E5-1`); the diagrams are in
  `data/raw/extra_figures.pdf`.
- Downloaded files are untrusted input: the script only unzips the docx and reads text from
  its XML; it never executes anything from it.
