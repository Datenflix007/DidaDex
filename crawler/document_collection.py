"""Build the course document collection (``documents.jsonl``) from ``crawl.jsonl``.

Follows Steps 8-10 of ``tutorial-web-crawling.ipynb``:

* Step 8  - clean up: minimum text length, duplicate texts, duplicate docnos;
            every filter is recorded in ``filtering_steps``.
* Step 9  - save ``documents.jsonl`` with exactly ``docno``, ``url``, ``title``, ``text``.
* Step 10 - write the fields of the submission form (title, description,
            seed URLs, filtering/post-processing) to ``submission.json`` and
            ``submission.md`` next to the collection.

Usage::

    python crawler/document_collection.py crawler/outputs/runs/<RUN_NAME>
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

DOCUMENTS_FILE = "documents.jsonl"
SUBMISSION_JSON = "submission.json"
SUBMISSION_MD = "submission.md"
MIN_TEXT_LENGTH = 200
DOCUMENT_FIELDS = ("docno", "url", "title", "text")

COLLECTION_NAME = "Deutschsprachige Unterrichtsmaterialien und Didaktik"
COLLECTION_DESCRIPTION = (
    "Die Kollektion enthält didaktische Materialien von frei zugänglichen Bildungsservern "
    "und OER-Portalen aus Deutschland, Österreich und der Schweiz, darunter "
    "Landesbildungsserver (z. B. Berlin-Brandenburg, Baden-Württemberg, NRW, "
    "Sachsen-Anhalt), lehrer-online, kinofenster, ZUM-Unterrichten, bpb, planet-schule, "
    "klicksafe und schule.at. Enthalten sind "
    "Unterrichtsentwürfe und Stundenverläufe, Arbeitsblätter, Unterrichtsmethoden, "
    "didaktische Handreichungen und Aufgaben für viele Schulfächer. Neben HTML-Seiten "
    "wurde der Text aus verlinkten PDF- und Office-Dokumenten extrahiert. Die "
    "Dokumente sind überwiegend auf Deutsch, einzelne Quellen sind englischsprachig."
)

# Filters applied by crawler.py during the crawl, before crawl.jsonl is written.
CRAWLER_FILTERING_STEPS = (
    "During crawling, the crawler only followed links on the allow-listed education hosts. "
    "It respected robots.txt and crawl delays and skipped login, imprint, privacy, search "
    "and similar pages.",
    "Pages were classified heuristically with task, lesson, method and didactic signals. "
    "Only teaching material (lesson plans, worksheets, methods, didactic guides and "
    "activities) was kept. Overview, category and link-list pages were used for "
    "navigation only.",
    "Main content was extracted from HTML, PDF, DOCX, PPTX, ODT and ODP files. Exact "
    "content duplicates (SHA-256 of the text) and documents shorter than the crawler's "
    "minimum text length were dropped.",
    "Document IDs (docno) are the SHA-256 hash of the normalised URL, so they are unique "
    "and stable.",
)


def _seed_urls(run_dir: Path) -> list[str]:
    """Seed roots actually used by this run (incl. robots.txt sitemaps)."""
    db_path = run_dir / "crawler_state.sqlite"
    if db_path.is_file():
        try:
            db = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
            try:
                rows = db.execute("SELECT root_seed FROM seed_schedule ORDER BY ordinal").fetchall()
            finally:
                db.close()
            if rows:
                return [r[0] for r in rows]
        except sqlite3.Error:
            pass
    sources = Path(__file__).resolve().parent / "config" / "sources.json"
    if sources.is_file():
        data = json.loads(sources.read_text(encoding="utf-8"))
        items = data.values() if isinstance(data, dict) else data
        seeds = [u for cfg in items if isinstance(cfg, dict) for u in cfg.get("seeds", [])]
        return list(dict.fromkeys(seeds))
    return []


def build_document_collection(crawl_jsonl: Path, out_dir: Path | None = None,
                              min_text_length: int = MIN_TEXT_LENGTH) -> dict:
    """Filter crawl.jsonl into documents.jsonl and write the submission form fields."""
    crawl_jsonl = Path(crawl_jsonl)
    out_dir = Path(out_dir) if out_dir else crawl_jsonl.parent
    out_path = out_dir / DOCUMENTS_FILE
    temp_path = out_dir / (DOCUMENTS_FILE + ".tmp")

    removed = Counter()
    seen_texts: set[str] = set()
    seen_docnos: set[str] = set()
    crawled = kept = 0
    with crawl_jsonl.open(encoding="utf-8") as src, \
            temp_path.open("w", encoding="utf-8", newline="\n") as dst:
        for line in src:
            if not line.strip():
                continue
            crawled += 1
            try:
                rec = json.loads(line)
                doc = {"docno": str(rec.get("docno") or rec["id"]), "url": rec["url"],
                       "title": (rec.get("title") or "").strip(), "text": rec.get("text") or ""}
            except (json.JSONDecodeError, KeyError, TypeError):
                removed["invalid"] += 1
                continue
            if len(doc["text"]) < min_text_length:
                removed["short"] += 1
                continue
            if doc["text"] in seen_texts:
                removed["duplicate_text"] += 1
                continue
            if doc["docno"] in seen_docnos:
                removed["duplicate_docno"] += 1
                continue
            seen_texts.add(doc["text"])
            seen_docnos.add(doc["docno"])
            dst.write(json.dumps({k: doc[k] for k in DOCUMENT_FIELDS}, ensure_ascii=False) + "\n")
            kept += 1
    temp_path.replace(out_path)

    filtering_steps = list(CRAWLER_FILTERING_STEPS) + [
        f"Removed documents with less than {min_text_length} characters of main content text "
        f"({removed['short']} removed).",
        f"Removed documents with duplicate text ({removed['duplicate_text']} removed).",
        f"Removed duplicate document IDs ({removed['duplicate_docno']} removed).",
    ]
    if removed["invalid"]:
        filtering_steps.append(f"Removed {removed['invalid']} malformed records.")

    seeds = _seed_urls(crawl_jsonl.parent)
    submission = {
        "title": COLLECTION_NAME,
        "description": COLLECTION_DESCRIPTION,
        "seed_urls": seeds,
        "filtering_steps": filtering_steps,
        "statistics": {"crawled_documents": crawled, "kept_documents": kept,
                       "documents_jsonl_mib": round(out_path.stat().st_size / 1024**2, 3)},
    }
    (out_dir / SUBMISSION_JSON).write_text(
        json.dumps(submission, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / SUBMISSION_MD).write_text(_submission_markdown(submission), encoding="utf-8")
    return {"documents": kept, "crawled": crawled, "removed": dict(removed),
            "path": str(out_path), "mib": submission["statistics"]["documents_jsonl_mib"],
            "submission": str(out_dir / SUBMISSION_JSON)}


def _submission_markdown(sub: dict) -> str:
    stats = sub["statistics"]
    lines = [
        "# Document collection submission", "",
        "## Title", "", sub["title"], "",
        "## Description", "", sub["description"], "",
        f"## Seed URLs ({len(sub['seed_urls'])})", "", ", ".join(sub["seed_urls"]), "",
        "## Additional filtering/post-processing", "", " ".join(sub["filtering_steps"]), "",
        "## Statistics", "",
        f"Kept {stats['kept_documents']} of {stats['crawled_documents']} documents; "
        f"documents.jsonl = {stats['documents_jsonl_mib']} MiB.", "",
    ]
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="documents.jsonl (Tutorial-Format) aus crawl.jsonl erzeugen")
    parser.add_argument("input", type=Path, help="Laufordner oder crawl.jsonl")
    parser.add_argument("--min-text-length", type=int, default=MIN_TEXT_LENGTH)
    args = parser.parse_args(argv)
    crawl = args.input / "crawl.jsonl" if args.input.is_dir() else args.input
    s = build_document_collection(crawl, min_text_length=args.min_text_length)
    print(f"DOCUMENTS: {s['documents']} von {s['crawled']} Dokumenten behalten, "
          f"{s['mib']} MiB -> {s['path']}", flush=True)
    print(f"Entfernt: {s['removed']}", flush=True)
    print(f"Formularangaben: {s['submission']}", flush=True)


if __name__ == "__main__":
    main()
