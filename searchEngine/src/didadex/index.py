"""Index bauen und laden (pt.IterDictIndexer).

Für jede Kombination aus Sammlung + Stemmer + Stoppwörtern gibt es einen
eigenen Index-Ordner, z. B. indices/documents__german__german.
So lassen sich Varianten vergleichen, ohne immer neu zu indexieren.
"""
from __future__ import annotations

import copy
from pathlib import Path

import pyterrier as pt

from .loaders import MAX_TEXT_CHARS, META_CHARS, iter_documents, max_lengths, resolve
from .textproc import TOKENISER, stemmer_from, stopwords_from


# aus tutorial-stemming.ipynb, Zelle 23/25/27: je Stemmer ein eigener Index, damit
# man sie gegeneinander auswerten kann. Statt Krovetz (englisch) steht hier der
# deutsche Snowball-Stemmer, weil unsere Dokumente deutsch sind.
STEMMER_VARIANTS = ["none", "porter", "german"]


def variant_config(cfg: dict, stemmer: str) -> dict:
    """Kopie der Konfiguration mit anderem Stemmer."""
    vcfg = copy.deepcopy(cfg)
    vcfg["text"]["stemmer"] = stemmer
    return vcfg


def index_dir(cfg: dict) -> Path:
    coll = resolve(cfg, "collection")
    t = cfg["text"]
    return resolve(cfg, "indices") / f"{coll.stem}__{t['stemmer']}__{t['stopwords']}"


def index_exists(cfg: dict) -> bool:
    return (index_dir(cfg) / "data.properties").exists()


# in diesem Prozess geöffnete Indizes; Windows sperrt deren Dateien
_opened: dict = {}


def open_index(path: Path):
    index = pt.IndexFactory.of(str(path.resolve()))
    _opened.setdefault(path.resolve(), []).append(index)
    return index


def remove_index(path: Path) -> None:
    """Schließt den Index und löscht seine Dateien. Ohne das bleibt beim Neubauen
    der alte Stand aktiv ("Could not rename index"), der neue liegt als data_1.* daneben."""
    for index in _opened.pop(path.resolve(), []):
        index.close()
    for f in path.glob("data*"):   # nur Terriers eigene Dateien data.* / data_1.*
        f.unlink()


def build_index(cfg: dict, overwrite: bool = True):
    coll = resolve(cfg, "collection")
    out = index_dir(cfg)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Terrier braucht feste Maximallängen; 4 Byte pro Zeichen als Puffer für UTF-8
    docno_len, text_len = max_lengths(coll)   # prüft die Sammlung, bevor gelöscht wird
    if overwrite:
        remove_index(out)
    meta = {"docno": max(20, docno_len),
            **{k: 4 * n for k, n in META_CHARS.items()},
            # Volltext mitspeichern, damit pt.text.get_text ihn später laden kann
            "text": 4 * max(1, min(text_len, MAX_TEXT_CHARS))}

    # aus tutorial-stemming.ipynb, Zelle 23/25/27: pt.IterDictIndexer(ordner,
    # overwrite=True, stemmer=...) baut den Index der jeweiligen Variante.
    # Korrigiert: Statt "/tmp/..." (Linux) ein Ordner unter indices/, und
    # pt.TerrierStemmer.* statt Java-Klassennamen als Text.
    indexer = pt.IterDictIndexer(
        str(out.resolve()),
        meta=meta,
        text_attrs=["title", "text"],
        stemmer=stemmer_from(cfg),
        stopwords=stopwords_from(cfg),
        tokeniser=TOKENISER,
        overwrite=overwrite,
        verbose=True,
    )
    indexer.index(iter_documents(coll))
    return open_index(out)


def get_index(cfg: dict, rebuild: bool = False):
    if not rebuild and index_exists(cfg):
        index = open_index(index_dir(cfg))
        # ältere Indizes ohne gespeicherten Volltext werden neu gebaut
        if "text" in list(index.getMetaIndex().getKeys()):
            return index
    print(f"[didadex] baue Index -> {index_dir(cfg)}")
    return build_index(cfg)


def build_variants(cfg: dict) -> dict:
    """Baut die Indizes none / porter / german neu: {stemmer: index}."""
    return {s: get_index(variant_config(cfg, s), rebuild=True) for s in STEMMER_VARIANTS}


def index_stats(index) -> str:
    s = index.getCollectionStatistics()
    return (f"{s.getNumberOfDocuments()} Dokumente, {s.getNumberOfUniqueTerms()} Terme, "
            f"{s.getNumberOfTokens()} Tokens, Ø Länge {s.getAverageDocumentLength():.1f}")
