"""Konfiguration, Dokumentsammlung (JSONL), Topics und Qrels laden.

Pfade in der Konfiguration sind relativ zum Projektordner (dort, wo
didadex.toml liegt). Die per Dateiauswahl gewählte Sammlung wird in
didadex_state.json gemerkt und überschreibt paths.collection.
"""
from __future__ import annotations

import json
import os
import tomllib
from pathlib import Path

import pandas as pd

DEFAULT_CONFIG = {
    "paths": {
        "collection": "data/docs.jsonl",
        "indices": "indices",
        "topics": "data/topics.tsv",
        "qrels": "data/qrels.tsv",
    },
    "text": {"stemmer": "german", "stopwords": "german"},
    "retrieval": {"wmodel": "BM25", "num_results": 10, "controls": {}},
    "eval": {"metrics": ["P@5", "nDCG@5", "MAP"]},
    "java": {"home": ""},
}

STATE_FILE = "didadex_state.json"

# Länge der Metadaten (Zeichen), die im Index mitgespeichert werden
META_CHARS = {"title": 120, "url": 250}
# Obergrenze für den gespeicherten Volltext (indexiert wird immer alles)
MAX_TEXT_CHARS = 20_000


# ---------------------------------------------------------------- Konfig

def _merge(base: dict, override: dict) -> dict:
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in override.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(path: str) -> dict:
    cfg_path = Path(path).resolve()
    root = cfg_path.parent if cfg_path.exists() else Path.cwd()
    cfg = _merge(DEFAULT_CONFIG, {})
    if cfg_path.exists():
        with open(cfg_path, "rb") as f:
            cfg = _merge(cfg, tomllib.load(f))
    state = root / STATE_FILE
    if state.exists():
        chosen = json.loads(state.read_text(encoding="utf-8")).get("collection")
        if chosen:
            cfg["paths"]["collection"] = chosen
    cfg["_root"] = str(root)
    return cfg


def resolve(cfg: dict, key: str) -> Path:
    p = Path(cfg["paths"][key])
    return (p if p.is_absolute() else Path(cfg["_root"]) / p).resolve()


def remember_collection(cfg: dict, path: str) -> None:
    state = Path(cfg["_root"]) / STATE_FILE
    state.write_text(json.dumps({"collection": path}, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    cfg["paths"]["collection"] = path


# ---------------------------------------------------------------- Java

def setup_java(cfg: dict) -> None:
    """Setzt JAVA_HOME aus didadex.toml, falls die Umgebung keines vorgibt."""
    # aus tutorial-stemming.ipynb, Zelle 5: JAVA_HOME setzen, bevor Java startet.
    # Korrigiert: Das Notebook codiert "C:\\Program Files\\Java\\jdk-19" fest ein.
    # Hier gilt die Umgebungsvariable, sonst [java] home aus der didadex.toml.
    home = cfg.get("java", {}).get("home")
    if home and not os.environ.get("JAVA_HOME"):
        os.environ["JAVA_HOME"] = str(home)


# ---------------------------------------------------------------- Sammlung

def check_collection(path: Path) -> str | None:
    """Gibt eine Fehlermeldung zurück oder None, wenn das Format passt."""
    if not path.exists():
        return f"Datei nicht gefunden: {path}"
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    try:
        d = json.loads(first)
    except json.JSONDecodeError:
        return "Erste Zeile ist kein gültiges JSON (erwartet: JSONL, ein Dokument pro Zeile)."
    missing = {"docno", "text"} - d.keys()
    return f"Felder fehlen: {', '.join(sorted(missing))}" if missing else None


def max_lengths(path: Path) -> tuple[int, int]:
    """Längste docno und längster Text (für die Metadaten-Felder von Terrier).
    Bricht bei doppelter docno ab."""
    docnos, longest_text = set(), 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            d = json.loads(line)
            docno = str(d["docno"])
            # aus tutorial-stemming.ipynb, Zelle 20: Testsammlung als Liste von
            # {"docno", "text"}. Korrigiert: Dort kommt "d2" doppelt vor. Doppelte
            # docnos machen die Auswertung falsch, deshalb wird hier geprüft.
            if docno in docnos:
                raise SystemExit(f"Doppelte docno '{docno}' in {path}")
            docnos.add(docno)
            longest_text = max(longest_text, len(str(d.get("text", ""))))
    return max(map(len, docnos), default=0), longest_text


def iter_documents(path: Path):
    """Liefert Dicts für pt.IterDictIndexer. Titel und URL werden gekürzt,
    weil Terrier Metadaten mit fester Maximallänge speichert."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            d = json.loads(line)
            yield {
                "docno": str(d["docno"]),
                "title": str(d.get("title", ""))[: META_CHARS["title"]],
                "url": str(d.get("url", ""))[: META_CHARS["url"]],
                "text": str(d.get("text", "")),
            }


# ---------------------------------------------------------------- Topics / Qrels

def load_topics(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep="\t", names=["qid", "query"], dtype=str, comment="#")


def load_qrels(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t", names=["qid", "docno", "label"], dtype=str, comment="#")
    df["label"] = df["label"].astype(int)
    return df
