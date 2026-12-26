#!/usr/bin/env python3
"""Fetch and parse the NCVEC Amateur Extra (Element 4) question pool.

The FCC does not publish the question pools; they are written by the NCVEC
Question Pool Committee and released into the public domain at ncvec.org.

Usage:
    python scripts/fetch_pool.py                 # discover latest release, download, parse
    python scripts/fetch_pool.py --docx FILE     # parse a local .docx instead
    python scripts/fetch_pool.py --no-figures    # skip downloading the figures PDF

Standard library only. Writes:
    data/raw/extra.docx, data/raw/extra_figures.pdf   (source files)
    data/extra_pool.json                              (parsed pool + metadata)
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

PAGE_URL = "https://www.ncvec.org/index.php/2024-2028-extra-class-question-pool-release"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "extra_pool.json"

HEADER_RE = re.compile(r"^(E\d[A-Z]\d\d)\s*\(([A-D])\)\s*(\[[^\]]*\])?\s*(.*)$")
OPTION_RE = re.compile(r"^([A-D])\.\s*(.*)$")
SUBELEMENT_RE = re.compile(
    r"^SUBELEMENT (E\d) - (.+?)\s*(?:-\s*)?\[(\d+) Exam Questions? - (\d+) Groups?\](?:\s+(\d+) Questions)?", re.I)
GROUP_RE = re.compile(r"^(E\d[A-Z])\s+(\S.*)$")


def get(url: str) -> bytes:
    url = urllib.parse.quote(url, safe=":/?&=%")
    req = urllib.request.Request(url, headers={"User-Agent": "ham-extra-pool-fetcher"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def discover(page_html: str):
    """Return (docx_url, figures_pdf_url) from the release page.

    The page lists the newest errata first, so the first matching link wins.
    """
    links = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', page_html)]
    docx = [l for l in links if l.lower().endswith(".docx") and "Public Release" in urllib.parse.unquote(l)]
    figs = [l for l in links if "Figures" in l and l.lower().endswith(".pdf")]
    if not docx:
        sys.exit("No pool .docx link found on the release page; the site layout may have changed.")
    base = "https://www.ncvec.org/"
    return urllib.parse.urljoin(base, docx[0]), (urllib.parse.urljoin(base, figs[0]) if figs else None)


def docx_lines(path: Path):
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        p = re.sub(r"<w:(tab|br)\s*/>", " ", p)
        yield html.unescape("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, re.S))).strip()


def parse(path: Path):
    lines = list(docx_lines(path))
    subelements, groups, questions = {}, {}, []
    cur = None
    pool_start = next(i for i, l in enumerate(lines) if SUBELEMENT_RE.match(l))
    for line in lines[pool_start:]:
        if not line:
            continue
        if m := SUBELEMENT_RE.match(line):
            sub = subelements.setdefault(m[1], {"title": m[2], "exam_questions": int(m[3]), "groups": int(m[4])})
            if m[5]:  # the syllabus listing states how many questions are in the pool
                sub["pool_questions"] = int(m[5])
            continue
        if m := HEADER_RE.match(line):
            cur = {"id": m[1], "answer": m[2], "refs": (m[3] or "").strip("[]"), "question": m[4],
                   "choices": {}, "_last": None}
            questions.append(cur)
            continue
        if line == "~~":
            cur = None
            continue
        if cur is None:
            if (m := GROUP_RE.match(line)):
                groups[m[1]] = m[2]
            continue
        if m := OPTION_RE.match(line):
            cur["choices"][m[1]] = m[2]
            cur["_last"] = m[1]
        elif cur["_last"]:
            cur["choices"][cur["_last"]] += " " + line
        else:
            cur["question"] = (cur["question"] + " " + line).strip()
    for q in questions:
        q.pop("_last")
        q["subelement"], q["group"] = q["id"][:2], q["id"][:3]
        m = re.search(r"Figure (E\d-\d)", q["question"])
        q["figure"] = m[1] if m else None
    return subelements, groups, questions


WITHDRAWN_RE = re.compile(r"^(E\d[A-Z]\d\d)\s*[\u2013-]\s*removed from use", re.I)


def withdrawn_ids(path: Path):
    """Question IDs the errata say were withdrawn (they are absent from the pool body)."""
    return sorted({m[1] for l in docx_lines(path) if (m := WITHDRAWN_RE.match(l))})


LEAVING_RE = re.compile(r"questions in (E\d[A-Z]) were not renumbered, leaving (\d+) questions", re.I)


def leaving_counts(path: Path):
    """Group sizes stated by the errata, e.g. {'E6D': 11}. Later errata overwrite earlier ones."""
    return {m[1]: int(m[2]) for l in docx_lines(path) if (m := LEAVING_RE.search(l))}


def validate(subelements, groups, questions, withdrawn, leaving):
    problems = [f"{i}: listed as withdrawn but still in pool" for i in withdrawn if any(q["id"] == i for q in questions)]
    ids = [q["id"] for q in questions]
    problems += [f"duplicate id {i}" for i, n in Counter(ids).items() if n > 1]
    for q in questions:
        if sorted(q["choices"]) != list("ABCD"):
            problems.append(f"{q['id']}: choices {sorted(q['choices'])}")
        if q["answer"] not in q["choices"]:
            problems.append(f"{q['id']}: answer {q['answer']} has no choice")
        if not q["question"]:
            problems.append(f"{q['id']}: empty question text")
    sizes = Counter(q["group"] for q in questions)
    problems += [f"{g}: {sizes[g]} questions parsed, errata say {n}" for g, n in leaving.items() if sizes[g] != n]
    for code, s in subelements.items():
        n = len({q["group"] for q in questions if q["subelement"] == code})
        if n != s["groups"]:
            problems.append(f"{code}: {n} groups parsed, header says {s['groups']}")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docx", type=Path, help="parse this local .docx instead of downloading")
    ap.add_argument("--no-figures", action="store_true")
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    source = {"page": PAGE_URL}
    if args.docx:
        docx_path = args.docx
    else:
        docx_url, figs_url = discover(get(PAGE_URL).decode("utf-8", "replace"))
        print("Pool document:", docx_url)
        docx_path = RAW / "extra.docx"
        docx_path.write_bytes(get(docx_url))
        source["docx"] = docx_url
        if figs_url and not args.no_figures:
            print("Figures PDF:  ", figs_url)
            (RAW / "extra_figures.pdf").write_bytes(get(figs_url))
            source["figures_pdf"] = figs_url

    subelements, groups, questions = parse(docx_path)
    withdrawn = withdrawn_ids(docx_path)
    problems = validate(subelements, groups, questions, withdrawn, leaving_counts(docx_path))
    for p in problems:
        print("WARNING:", p, file=sys.stderr)

    first = next(docx_lines(docx_path), "")
    OUT.write_text(json.dumps({
        "pool": "Amateur Extra (Element 4)",
        "license": "Public domain (released by the NCVEC Question Pool Committee)",
        "source": source,
        "document_title": first,
        "retrieved": dt.date.today().isoformat(),
        "counts": {"questions": len(questions), "groups": len(groups), "subelements": len(subelements)},
        "withdrawn": withdrawn,
        "subelements": subelements,
        "groups": groups,
        "questions": questions,
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"Parsed {len(questions)} questions, {len(groups)} groups, {len(subelements)} subelements -> {OUT.relative_to(ROOT)}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
