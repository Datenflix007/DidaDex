"""Interaktives Textmenü mit Dateiauswahl für die Dokumentsammlung."""
from __future__ import annotations

import textwrap

from .evaluate import apply_overrides, experiment, stemming_experiment
from .index import get_index, index_dir, index_exists, index_stats
from .loaders import check_collection, remember_collection, resolve
from .pipeline import WMODELS, build_pipeline, search
from .textproc import STEMMERS, STOPWORD_OPTIONS, split_words, stemmer_table


# ---------------------------------------------------------------- Ausgabe

def print_results(df) -> None:
    if df.empty:
        print("  Keine Treffer.\n")
        return
    for _, r in df.iterrows():
        title = r.get("title") or r["docno"]
        print(f"  {int(r['rank']) + 1:>2}. {title}   (Score {r['score']:.3f})")
        if r.get("url"):
            print(f"      {r['url']}")
        # Textanfang aus der Spalte, die pt.text.get_text ergänzt (siehe pipeline.py)
        text = " ".join(str(r.get("text", "")).split())
        if text:
            if len(text) > 250:
                text = text[:250] + " …"
            for line in textwrap.wrap(text, width=90):
                print(f"      {line}")
        print()


# ---------------------------------------------------------------- Dateiauswahl

def choose_file() -> str | None:
    """Öffnet einen Dateidialog (tkinter); fällt auf Texteingabe zurück."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(
            title="Dokumentsammlung wählen (JSONL)",
            filetypes=[("JSON Lines", "*.jsonl"), ("Alle Dateien", "*.*")],
        )
        root.destroy()
        return path or None
    except Exception as exc:  # kein Display / kein tkinter
        print(f"  Dateidialog nicht verfügbar ({exc}).")
        path = input("  Pfad zur JSONL-Datei: ").strip().strip('"')
        return path or None


# ---------------------------------------------------------------- Menüpunkte

def m_choose_collection(cfg):
    path = choose_file()
    if not path:
        print("  Abgebrochen.\n")
        return
    from pathlib import Path
    err = check_collection(Path(path))
    if err:
        print(f"  Nicht übernommen: {err}\n")
        return
    remember_collection(cfg, path)
    print(f"  Sammlung gesetzt: {path}")
    state = "vorhanden" if index_exists(cfg) else "noch nicht gebaut"
    print(f"  Index dafür: {state}\n")


def m_build_index(cfg):
    idx = get_index(cfg, rebuild=True)
    print(f"  Fertig: {index_stats(idx)}\n")


def m_search(cfg):
    pipe = build_pipeline(cfg)
    print("  Suchmodus – leere Eingabe kehrt zum Menü zurück.\n")
    while True:
        q = input("  Suche> ").strip()
        if not q:
            print()
            return
        print()
        print_results(search(pipe, q))


def m_settings(cfg):
    t, r = cfg["text"], cfg["retrieval"]
    print(f"""
  Sammlung      {resolve(cfg, 'collection')}
  Index         {index_dir(cfg)}
  Stemmer       {t['stemmer']}   ({', '.join(STEMMERS)})
  Stoppwörter   {t['stopwords']}   ({', '.join(STOPWORD_OPTIONS)})
  Modell        {r['wmodel']}   ({', '.join(WMODELS)})
  Treffer       {r['num_results']}
  Controls      {r.get('controls', {})}
  Metriken      {cfg['eval']['metrics']}

  Ändern mit sektion.feld=wert, z. B.
    retrieval.wmodel=TF_IDF   text.stemmer=none   retrieval.controls.c=0.5
  (gilt für diese Sitzung; dauerhaft in didadex.toml eintragen)""")
    line = input("\n  Änderung (leer = zurück)> ").strip()
    if line:
        apply_overrides(cfg, [line])
        print("  Übernommen.\n")
    else:
        print()


def m_evaluate(cfg):
    print(f"  Topics: {resolve(cfg, 'topics')}\n  Qrels:  {resolve(cfg, 'qrels')}")
    raw = input("  Varianten gegen Baseline (z. B. text.stemmer=none | leer = nur Baseline)> ")
    variants = [v.strip() for v in raw.split("|") if v.strip()]
    print()
    print(experiment(cfg, variants).to_string(index=False))
    print()


def m_compare_stemmers(cfg):
    print("  Wörter eingeben (Leerzeichen oder Komma) – leere Eingabe kehrt zurück.\n")
    while True:
        words = split_words(input("  Wörter> "))
        if not words:
            print()
            return
        print()
        print(stemmer_table(words))
        print()


def m_stemming_experiment(cfg):
    print(f"  Sammlung: {resolve(cfg, 'collection')}\n  Qrels:    {resolve(cfg, 'qrels')}\n")
    print(stemming_experiment(cfg).to_string(index=False))
    print()


MENU = [
    ("Dokumentsammlung wählen (Dateiauswahl)", m_choose_collection),
    ("Index bauen / neu bauen", m_build_index),
    ("Suchen", m_search),
    ("Einstellungen anzeigen / ändern", m_settings),
    ("Evaluieren (Topics + Qrels)", m_evaluate),
    ("Stemmer vergleichen (Wörter)", m_compare_stemmers),
    ("Stemming-Experiment (kein / Porter / Snowball-DE)", m_stemming_experiment),
]


def run_menu(cfg):
    while True:
        print("=" * 60)
        print(f" didadex   Sammlung: {resolve(cfg, 'collection').name}"
              f"   Modell: {cfg['retrieval']['wmodel']}   Stemmer: {cfg['text']['stemmer']}")
        print("=" * 60)
        for i, (label, _) in enumerate(MENU, 1):
            print(f"  {i}  {label}")
        print("  0  Beenden")
        choice = input("\n  Auswahl> ").strip()
        print()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(MENU):
            try:
                MENU[int(choice) - 1][1](cfg)
            except (SystemExit, Exception) as exc:   # Menü soll bei Fehlern weiterlaufen
                print(f"  Fehler: {exc}\n")
        else:
            print("  Ungültige Auswahl.\n")
