"""Evaluation mit pt.Experiment (Metriken über ir-measures, z. B. P@5, nDCG@5, MAP)."""
from __future__ import annotations

import copy
import json
import warnings

import pyterrier as pt
from ir_measures import AP, RR, nDCG, parse_measure

from .index import STEMMER_VARIANTS, variant_config
from .loaders import load_qrels, load_topics, resolve
from .pipeline import build_pipeline


def check_qrels(cfg: dict, qrels) -> None:
    """Warnt, wenn die qrels docnos nennen, die es in der Sammlung nicht gibt."""
    # aus tutorial-stemming.ipynb, Zelle 20: qrels nennen die relevanten docnos.
    # Korrigiert: Dort steht "d3", obwohl kein solches Dokument existiert. Das
    # drückt die Kennzahlen unbemerkt, deshalb wird hier gewarnt.
    with open(resolve(cfg, "collection"), encoding="utf-8") as f:
        docnos = {str(json.loads(line)["docno"]) for line in f if line.strip()}
    missing = sorted(set(qrels["docno"]) - docnos)
    if missing:
        warnings.warn(f"qrels nennen {len(missing)} docno(s), die nicht in der Sammlung "
                      f"stehen, z. B. {', '.join(missing[:5])}")


def apply_overrides(cfg: dict, sets: list[str]) -> dict:
    """'sektion.feld=wert' bzw. 'retrieval.controls.c=0.5' anwenden."""
    for item in sets or []:
        item = item.strip()
        if not item:
            continue
        key, _, raw = item.partition("=")
        parts = key.split(".")
        if len(parts) < 2:
            raise SystemExit(f"--set erwartet sektion.feld=wert, nicht '{item}'")
        target = cfg
        for p in parts[:-1]:
            target = target.setdefault(p, {})
        target[parts[-1]] = _parse_value(raw)
    return cfg


def _parse_value(raw: str):
    for cast in (int, float):
        try:
            return cast(raw)
        except ValueError:
            pass
    if raw.lower() in ("true", "false"):
        return raw.lower() == "true"
    if "," in raw:
        return [s.strip() for s in raw.split(",")]
    return raw


def experiment(cfg: dict, variants: list[str] | None = None):
    """Baseline (aktuelle Konfig) + Varianten ('a=b;c=d') gegeneinander auswerten."""
    topics = load_topics(resolve(cfg, "topics"))
    qrels = load_qrels(resolve(cfg, "qrels"))
    check_qrels(cfg, qrels)
    names, systems = ["baseline"], [build_pipeline(cfg)]
    for v in variants or []:
        vcfg = apply_overrides(copy.deepcopy(cfg), v.split(";"))
        names.append(v)
        systems.append(build_pipeline(vcfg))
    return pt.Experiment(
        systems, topics, qrels,
        # pt.Experiment versteht "P@5" nicht als Text, daher ir_measures-Objekte
        eval_metrics=[parse_measure(m) for m in cfg["eval"]["metrics"]],
        names=names,
        baseline=0 if len(systems) > 1 else None,
        round=3,
    )


STEMMER_NAMES = {"none": "kein Stemming", "porter": "Porter", "german": "Snowball-DE"}


def stemming_experiment(cfg: dict):
    """Vergleich kein Stemming / Porter / Snowball-DE mit BM25 & Co."""
    topics = load_topics(resolve(cfg, "topics"))
    # aus tutorial-stemming.ipynb, Zelle 20: qrels mit qid, docno und Bewertung.
    # Korrigiert: Die Spalte muss "label" heißen (im Notebook "relevance");
    # unbekannte docnos (dort "d3") meldet check_qrels.
    qrels = load_qrels(resolve(cfg, "qrels"))
    check_qrels(cfg, qrels)

    # aus tutorial-stemming.ipynb, Zelle 19: eine Pipeline je Index.
    # Korrigiert: Das Notebook benutzt index_german, ohne es je zu erzeugen.
    # Hier entstehen alle Indizes, auch der deutsche, über build_pipeline.
    # aus tutorial-stemming.ipynb, Zelle 23/25/27: Retriever mit BM25 je Variante.
    # Korrigiert: pt.terrier.Retriever statt des veralteten pt.BatchRetrieve.
    systems = [build_pipeline(variant_config(cfg, s)) for s in STEMMER_VARIANTS]

    # aus tutorial-stemming.ipynb, Zelle 12: Metriken aus ir_measures
    # (nDCG@10, AP@10, RR@10) in pt.Experiment.
    # aus tutorial-stemming.ipynb, Zelle 19/29: names=[...] benennt die Zeilen.
    # Hinweis: Das Notebook testet auf Cranfield (englisch). Für unsere deutschen
    # Dokumente ist der deutsche Stemmer die relevante Variante; Porter ist für
    # Englisch gedacht und dient nur als Vergleich.
    return pt.Experiment(
        systems, topics, qrels,
        eval_metrics=[nDCG @ 10, AP @ 10, RR @ 10],
        names=[STEMMER_NAMES[s] for s in STEMMER_VARIANTS],
        round=3,
    )

