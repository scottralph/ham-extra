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

## Status

Early setup. The study app format (Python package vs. Jupyter notebook) is still to be decided.

## License

[MIT](LICENSE) for the code. The question pool is public domain.
