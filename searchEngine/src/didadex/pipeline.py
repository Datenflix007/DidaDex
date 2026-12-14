"""Retrieval-Pipelines in PyTerrier.

    pt.rewrite.tokenise("utf") >> pt.terrier.Retriever(index, wmodel=...)

`tokenise` bereinigt die Anfrage vorher, damit Satzzeichen wie ? : - den
Terrier-Query-Parser nicht stören. Weitere Stufen (Re-Ranking, Query
Expansion wie pt.rewrite.RM3) lassen sich hier einfach mit >> anhängen.
"""
from __future__ import annotations

import pyterrier as pt

from .index import get_index
from .textproc import TOKENISER

WMODELS = ["BM25", "TF_IDF", "DPH", "PL2", "DirichletLM", "Tf"]
METADATA = ["docno", "title", "url"]


def build_pipeline(cfg: dict, index=None, rebuild: bool = False):
    r = cfg["retrieval"]
    if r["wmodel"] not in WMODELS:
        raise SystemExit(f"Unbekanntes Gewichtungsmodell '{r['wmodel']}'. "
                         f"Erlaubt: {', '.join(WMODELS)}")
    index = index or get_index(cfg, rebuild=rebuild)
    retriever = pt.terrier.Retriever(
        index,
        wmodel=r["wmodel"],
        controls={k: str(v) for k, v in r.get("controls", {}).items()},
        num_results=int(r["num_results"]),
        metadata=METADATA,
        tokeniser=TOKENISER,
    )
    # aus tutorial-stemming.ipynb, Zelle 10: pt.text.get_text(...) lädt zu jedem
    # Treffer den Text, damit die Trefferliste ihn anzeigen kann.
    # Angepasst: Das Notebook liest aus dem ir_datasets-Datensatz (Cranfield);
    # unsere JSONL-Texte liegen in den Metadaten des Index.
    text_getter = pt.text.get_text(index, ["text"])
    # aus tutorial-stemming.ipynb, Zelle 10: "retriever >> text_getter" hängt das
    # Laden der Texte als weitere Stufe an die Pipeline.
    return pt.rewrite.tokenise(TOKENISER) >> retriever >> text_getter


def search(pipe, query: str):
    """Eine Anfrage -> DataFrame (rank, score, title, url, snippet, ...)."""
    return pipe.search(query)
