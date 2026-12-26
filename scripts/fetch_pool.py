#!/usr/bin/env python3
"""Fetch and parse the NCVEC Amateur Extra (Element 4) question pool.

The FCC does not publish the question pools; they are written by the NCVEC
Question Pool Committee and released into the public domain at ncvec.org.

Usage:
    python scripts/fetch_pool.py                 # download the latest release as a CANDIDATE and diff it
    python scripts/fetch_pool.py --accept        # promote the candidate to the pinned pool
    python scripts/fetch_pool.py --check         # is a newer release out? (network, at most weekly)
    python scripts/fetch_pool.py --docx FILE     # parse a local .docx as the candidate

The pinned pool (data/extra_pool.json) never changes unless you pass --accept, so a
surprise republication by NCVEC cannot silently alter your study material.

Standard library only. Writes:
    data/raw/candidate/   downloaded source files (docx, figures PDF, diagram page JPGs)
    data/extra_pool.candidate.json   parsed candidate
  and on --accept:
    data/raw/*, data/extra_pool.json, data/figures/*.png
"""
import argparse
import datetime as dt
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

PAGE_URL = "https://www.ncvec.org/index.php/2024-2028-extra-class-question-pool-release"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CAND = RAW / "candidate"
OUT = ROOT / "data" / "extra_pool.json"
CAND_OUT = ROOT / "data" / "extra_pool.candidate.json"
LAST_CHECK = RAW / ".last_check"
CHECK_DAYS = 7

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
    """Return (docx_url, figures_pdf_url, [diagram page jpg urls]) from the release page.

    The page lists the newest errata first, so the first matching link wins.
    """
    links = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', page_html)]
    docx = [l for l in links if l.lower().endswith(".docx") and "Public Release" in urllib.parse.unquote(l)]
    figs = [l for l in links if "Figures" in l and l.lower().endswith(".pdf")]
    pages = [l for l in links if "Diagrams_Page" in l and l.lower().endswith(".jpg")]
    if not docx:
        sys.exit("No pool .docx link found on the release page; the site layout may have changed.")
    base = "https://www.ncvec.org/"
    return (urllib.parse.urljoin(base, docx[0]), (urllib.parse.urljoin(base, figs[0]) if figs else None),
            [urllib.parse.urljoin(base, p) for p in pages])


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


def diff_pools(old: dict, new: dict):
    o = {q["id"]: q for q in old["questions"]}
    n = {q["id"]: q for q in new["questions"]}
    changed = {i: [k for k in ("question", "choices", "answer") if o[i][k] != n[i][k]]
               for i in o.keys() & n.keys() if any(o[i][k] != n[i][k] for k in ("question", "choices", "answer"))}
    return {"added": sorted(n.keys() - o.keys()), "removed": sorted(o.keys() - n.keys()), "changed": dict(sorted(changed.items())),
            "answer_key_changed": sorted(i for i, f in changed.items() if "answer" in f)}


def write_pool(path: Path, docx_path: Path, source: dict, subelements, groups, questions, withdrawn):
    path.write_text(json.dumps({
        "pool": "Amateur Extra (Element 4)",
        "license": "Public domain (released by the NCVEC Question Pool Committee)",
        "source": source,
        "document_title": next(docx_lines(docx_path), ""),
        "retrieved": dt.date.today().isoformat(),
        "counts": {"questions": len(questions), "groups": len(groups), "subelements": len(subelements)},
        "withdrawn": withdrawn,
        "subelements": subelements,
        "groups": groups,
        "questions": questions,
    }, indent=2, ensure_ascii=False) + "\n")


def check(force: bool):
    """Compare the newest release link with the pinned pool. Prints JSON; never changes any data."""
    if not OUT.exists():
        print(json.dumps({"status": "no_pinned_pool"}))
        return
    if not force and LAST_CHECK.exists():
        age = dt.date.today() - dt.date.fromisoformat(LAST_CHECK.read_text().strip())
        if age.days < CHECK_DAYS:
            print(json.dumps({"status": "skipped", "reason": f"checked {age.days} day(s) ago"}))
            return
    try:
        docx_url, _, _ = discover(get(PAGE_URL).decode("utf-8", "replace"))
    except Exception as e:  # offline or site change: never block studying
        print(json.dumps({"status": "unavailable", "reason": str(e)[:120]}))
        return
    LAST_CHECK.parent.mkdir(parents=True, exist_ok=True)
    LAST_CHECK.write_text(dt.date.today().isoformat())
    pinned = json.loads(OUT.read_text())["source"].get("docx")
    if docx_url == pinned:
        print(json.dumps({"status": "up_to_date"}))
    else:
        print(json.dumps({"status": "update_available", "pinned": pinned, "latest": docx_url,
                          "next": "python3 scripts/fetch_pool.py  (downloads as a candidate; nothing is changed until --accept)"}))


def accept():
    if not CAND_OUT.exists():
        sys.exit("No candidate to accept; run scripts/fetch_pool.py first.")
    for f in CAND.iterdir():
        if f.is_dir():
            shutil.copytree(f, RAW / f.name, dirs_exist_ok=True)
        else:
            shutil.copy2(f, RAW / f.name)
    CAND_OUT.replace(OUT)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "extract_figures.py")], check=False)
    print(f"Accepted: {OUT.relative_to(ROOT)} is now the pinned pool.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docx", type=Path, help="parse this local .docx instead of downloading")
    ap.add_argument("--accept", action="store_true", help="promote the downloaded candidate to the pinned pool")
    ap.add_argument("--check", action="store_true", help="report whether a newer release exists")
    ap.add_argument("--force", action="store_true", help="with --check, ignore the weekly rate limit")
    args = ap.parse_args()

    if args.check:
        return check(args.force)
    if args.accept:
        return accept()

    CAND.mkdir(parents=True, exist_ok=True)
    source = {"page": PAGE_URL}
    if args.docx:
        docx_path = args.docx
    else:
        docx_url, figs_url, page_urls = discover(get(PAGE_URL).decode("utf-8", "replace"))
        print("Pool document:", docx_url)
        docx_path = CAND / "extra.docx"
        docx_path.write_bytes(get(docx_url))
        source["docx"] = docx_url
        if figs_url:
            (CAND / "extra_figures.pdf").write_bytes(get(figs_url))
            source["figures_pdf"] = figs_url
        if page_urls:
            (CAND / "figure_pages").mkdir(exist_ok=True)
            for n, u in enumerate(page_urls, 1):
                (CAND / "figure_pages" / f"page{n}.jpg").write_bytes(get(u))
            source["figure_pages"] = page_urls

    subelements, groups, questions = parse(docx_path)
    withdrawn = withdrawn_ids(docx_path)
    problems = validate(subelements, groups, questions, withdrawn, leaving_counts(docx_path))
    for p in problems:
        print("WARNING:", p, file=sys.stderr)
    write_pool(CAND_OUT, docx_path, source, subelements, groups, questions, withdrawn)
    print(f"Candidate: {len(questions)} questions, {len(groups)} groups, {len(subelements)} subelements")

    if not OUT.exists():
        print("No pinned pool yet; run with --accept to adopt this one.")
    else:
        d = diff_pools(json.loads(OUT.read_text()), json.loads(CAND_OUT.read_text()))
        print(json.dumps(d, indent=1) if any(d.values()) else "Identical to the pinned pool (no question changes).")
        if d["answer_key_changed"]:
            print("NOTE: answer keys changed; your history for those questions was graded against the old key.")
        print("Pinned pool is unchanged. Review the diff, then run with --accept to adopt the candidate.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
