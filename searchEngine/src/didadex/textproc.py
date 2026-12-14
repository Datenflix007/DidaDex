"""Textverarbeitungs-Einstellungen für Terrier (Stemmer, Stoppwörter, Tokeniser).

Die eigentliche Verarbeitung macht Terrier beim Indexieren und bei der
Anfrage. Hier wird nur aus der Konfiguration übersetzt.
"""
from __future__ import annotations

import pyterrier as pt

# Tokeniser "utf" statt "english", sonst gehen Umlaute und ß verloren
TOKENISER = "utf"

# kleine deutsche Stoppwortliste (Terriers Standardliste ist englisch)
GERMAN_STOPWORDS = [
    "der", "die", "das", "und", "oder", "in", "im", "ist", "sind", "ein", "eine",
    "einen", "einem", "einer", "eines", "zu", "zum", "zur", "mit", "von", "vom",
    "für", "auf", "an", "am", "als", "auch", "es", "sich", "den", "dem", "des",
    "nicht", "wie", "bei", "aus", "werden", "wird", "wurde", "dass", "so", "man",
    "nach", "über", "durch", "was", "welche", "welcher", "sie", "er", "wir",
    "ich", "du", "ihr", "sein", "hat", "haben", "kann", "können", "noch", "nur",
    "aber", "wenn", "um", "bis", "mehr", "sehr", "dieser", "diese", "dieses",
]

STEMMERS = [m.value for m in pt.TerrierStemmer]   # none, porter, german, ...
STOPWORD_OPTIONS = ["none", "terrier", "german"]


def stemmer_from(cfg: dict):
    name = cfg["text"]["stemmer"]
    if name not in STEMMERS:
        raise SystemExit(f"Unbekannter Stemmer '{name}'. Erlaubt: {', '.join(STEMMERS)}")
    return pt.TerrierStemmer(name)


def stopwords_from(cfg: dict):
    name = cfg["text"]["stopwords"]
    if name == "german":
        return GERMAN_STOPWORDS          # PyTerrier: Liste = eigene Stoppwörter
    if name in ("none", "terrier"):
        return pt.TerrierStopwords(name)
    raise SystemExit(f"Unbekannte Stoppwörter '{name}'. Erlaubt: {', '.join(STOPWORD_OPTIONS)}")


# ---------------------------------------------------------------- Stemmer direkt testen

# Terrier-Klassen hinter den Stemmer-Namen und ihre Konstruktor-Argumente
_JAVA_STEMMERS = {
    "porter": ("org.terrier.terms.PorterStemmer", ()),
    "german": ("org.terrier.terms.GermanSnowballStemmer", (None,)),
}
_instances: dict = {}


def _java_stemmer(name: str):
    if name not in _instances:
        # Java muss laufen, bevor jnius importiert wird, sonst fehlt Terrier im Classpath
        if not pt.java.started():
            pt.java.init()
        # aus tutorial-stemming.ipynb, Zelle 14: Porter-Stemmer über jnius erzeugen:
        # autoclass("org.terrier.terms.PorterStemmer")()
        # aus tutorial-stemming.ipynb, Zelle 16: Snowball-DE genauso, mit (None)
        # als "kein nachfolgender Verarbeitungsschritt". Hier einmal erzeugt und
        # gemerkt statt bei jedem Wort neu.
        from jnius import autoclass

        cls, args = _JAVA_STEMMERS[name]
        _instances[name] = autoclass(cls)(*args)
    return _instances[name]


def stem_word(word: str, stemmer: str = "german") -> str:
    """Stemmt ein einzelnes Wort mit 'porter', 'german' oder 'none'."""
    word = word.lower()   # wie beim Indexieren; die Java-Stemmer erwarten Kleinschreibung
    if stemmer == "none":
        return word
    if stemmer not in _JAVA_STEMMERS:
        raise ValueError(f"stem_word kennt nur none, porter, german, nicht '{stemmer}'")
    # aus tutorial-stemming.ipynb, Zelle 14/16: stemmer.stem(wort) liefert den Stamm;
    # hier, um die Wirkung der Stemmer ohne Index vergleichen zu können.
    return _java_stemmer(stemmer).stem(word)


def stemmer_table(words: list[str]) -> str:
    """Tabelle Wort | Porter | Snowball-DE."""
    rows = [("Wort", "Porter", "Snowball-DE")]
    rows += [(w, stem_word(w, "porter"), stem_word(w, "german")) for w in words]
    widths = [max(len(r[i]) for r in rows) for i in range(3)]
    lines = ["  " + " | ".join(c.ljust(n) for c, n in zip(r, widths)) for r in rows]
    lines.insert(1, "  " + "-+-".join("-" * n for n in widths))
    return "\n".join(lines)


def split_words(line: str) -> list[str]:
    return [w for w in line.replace(",", " ").replace(";", " ").split() if w]
