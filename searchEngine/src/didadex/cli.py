"""didadex – CLI auf Basis von PyTerrier.

Ohne Befehl startet das interaktive Menü:
    python -m didadex

Befehle:
  menu      interaktives Menü (Dateiauswahl, Index, Suche, Einstellungen, Evaluation)
  index     Index für die aktuelle Sammlung bauen (--all: none, porter, german)
  search    eine Anfrage stellen
  eval      Baseline (+ Varianten) gegen Qrels auswerten
  stemming  Experiment: kein Stemming / Porter / Snowball-DE
  stem      Wörter mit Porter und Snowball-DE stemmen
  config    aktuelle Einstellungen anzeigen

Einstellungen überschreiben:  --set text.stemmer=none --set retrieval.wmodel=TF_IDF
"""
from __future__ import annotations

import argparse
import json

from .evaluate import apply_overrides, experiment, stemming_experiment
from .index import build_variants, get_index, index_stats
from .loaders import load_config, setup_java
from .menu import print_results, run_menu
from .pipeline import build_pipeline, search
from .textproc import stemmer_table


def main(argv=None):
    p = argparse.ArgumentParser(prog="didadex", description="didadex – IR mit PyTerrier")
    p.add_argument("-c", "--config", default="didadex.toml")
    p.add_argument("--set", action="append", default=[], metavar="SEKTION.FELD=WERT")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("menu")
    i = sub.add_parser("index")
    i.add_argument("--all", action="store_true", help="alle Stemmer-Varianten bauen")
    sub.add_parser("stemming")
    w = sub.add_parser("stem")
    w.add_argument("words", nargs="+")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--rebuild", action="store_true")
    e = sub.add_parser("eval")
    e.add_argument("--variant", action="append", default=[],
                   help='z. B. "text.stemmer=none" oder "retrieval.wmodel=TF_IDF;text.stopwords=none"')
    sub.add_parser("config")

    args = p.parse_args(argv)
    cfg = apply_overrides(load_config(args.config), args.set)

    setup_java(cfg)

    if args.cmd in (None, "menu"):
        run_menu(cfg)
    elif args.cmd == "index":
        if args.all:
            for name, idx in build_variants(cfg).items():
                print(f"{name:8s} {index_stats(idx)}")
        else:
            print(index_stats(get_index(cfg, rebuild=True)))
    elif args.cmd == "stemming":
        print(stemming_experiment(cfg).to_string(index=False))
    elif args.cmd == "stem":
        print(stemmer_table(args.words))
    elif args.cmd == "search":
        print_results(search(build_pipeline(cfg, rebuild=args.rebuild), args.query))
    elif args.cmd == "eval":
        print(experiment(cfg, args.variant).to_string(index=False))
    elif args.cmd == "config":
        print(json.dumps(cfg, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
