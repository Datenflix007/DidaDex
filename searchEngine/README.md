# didadex

Eine kleine Suchmaschine für deutschsprachige Dokumente auf Basis von **PyTerrier**, bedienbar über
Menü oder Kommandozeile. Sie indexiert eine JSONL-Sammlung, liefert gerankte Treffer und wertet
Varianten (Stemmer, Gewichtungsmodell) gegen Relevanzurteile aus.
Entstanden im Kurs Information Retrieval (FSU Jena). Stand: Entwurf.
Die Dokumente liefert der [Crawler](../crawler/README.md).

## Abhängigkeiten

| Was | Version | Wofür |
|---|---|---|
| Python | ≥ 3.11 | `tomllib` für die Konfiguration; getestet mit 3.13 |
| Java (JDK) | ≥ 11 | Terrier läuft in der JVM; getestet mit JDK 24 |
| `python-terrier` | ≥ 1.0 | Indexieren, Retrieval, Experimente |
| `pandas` | | Ergebnis- und Qrels-Tabellen |
| `ir_measures` | | Metriken (nDCG, AP, RR, P) |
| `tkinter` | bei Python dabei | Dateiauswahl im Menü (optional) |

Beim ersten Start lädt PyTerrier Terrier (rund 100 MB) nach `~/.pyterrier`; dafür braucht es Internet.

## Installation

Alle Befehle im Ordner `searchEngine/` (dort, wo diese README liegt), in PowerShell:

```powershell
cd searchEngine
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

Unter Linux/macOS: `source .venv/bin/activate`.

**Java finden:** Entweder die Umgebungsvariable `JAVA_HOME` setzen oder in `didadex.toml` unter
`[java] home` den JDK-Ordner eintragen. Der dort eingetragene Pfad gilt nur für einen Rechner und muss
angepasst werden. Eine gesetzte Umgebungsvariable hat Vorrang.

## Ausführen

Immer aus dem Projektordner starten, weil `didadex.toml` dort gesucht wird
(anderer Ort: `didadex -c pfad\zur\didadex.toml …`).

```powershell
didadex                      # interaktives Menü (auch: python -m didadex)
```

Menü:

1. **Dokumentsammlung wählen** – Dateidialog (JSONL); die Wahl wird in `didadex_state.json` gemerkt
2. **Index bauen** – für die aktuelle Sammlung, Stemmer und Stoppwörter
3. **Suchen** – mehrere Anfragen nacheinander, Trefferliste mit Titel, URL und Textanfang
4. **Einstellungen** – anzeigen und für die Sitzung ändern
5. **Evaluieren** – Baseline und Varianten
6. **Stemmer vergleichen** – Wörter eingeben, Tabelle Wort / Porter / Snowball-DE
7. **Stemming-Experiment** – kein Stemming, Porter und Snowball-DE auswerten

Ohne Menü:

```powershell
didadex index                                   # Index bauen
didadex search "Algorithmen im Unterricht"      # suchen
didadex eval --variant "text.stemmer=none"      # gegen Baseline auswerten
didadex stemming                                # Stemming-Experiment
didadex stem Häuser studieren                   # Wörter stemmen
didadex config                                  # Einstellungen anzeigen
```

**Crawler-Ergebnisse durchsuchen:** Der Crawler schreibt pro Lauf eine `documents.jsonl` im passenden Format:

```powershell
didadex --set paths.collection=../crawler/outputs/runs/<RUN_NAME>/documents.jsonl index
didadex --set paths.collection=../crawler/outputs/runs/<RUN_NAME>/documents.jsonl search "Stationenlernen"
```

Der Indexname richtet sich nur nach dem Dateinamen, deshalb nach einem Wechsel des Laufs neu bauen.

**Eigene Sammlung:** im Menü auswählen (Punkt 1), mit `--set` angeben oder in `didadex.toml` eintragen.
`--set` steht vor dem Befehl:

```powershell
didadex --set paths.collection=../documents.jsonl index
didadex --set paths.collection=../documents.jsonl search "digitale Werkzeuge"
```

Eine im Menü gewählte Sammlung hat Vorrang vor `didadex.toml` (`--set` überschreibt sie),
bis `didadex_state.json` gelöscht wird.

Ein vorhandener Index wird wiederverwendet. **Nach Änderungen an der Sammlung neu bauen** (`didadex index`).

Ein kompletter Beispieldurchlauf mit echten Ausgaben und verschiedenen Suchbegriffen: [CLI-Durchlauf](docs/cli_durchlauf.md).

## Ausführliche Beschreibung

### Ablauf

```
Indexieren:  JSONL ─> pt.IterDictIndexer(stemmer, stopwords, tokeniser="utf") ─> indices/…
Suchen:      Anfrage ─> pt.rewrite.tokenise >> pt.terrier.Retriever >> pt.text.get_text ─> Trefferliste
Auswerten:   pt.Experiment(Varianten, topics, qrels, Metriken)
```

- **Indexieren:** Indexiert werden Titel und Volltext. Der Tokeniser `utf` erhält Umlaute und ß.
  Zusätzlich speichert der Index docno, Titel, URL und bis zu 20.000 Zeichen Text für die Anzeige.
  Längere Texte werden vollständig indexiert, nur die gespeicherte Fassung wird gekürzt
  (PyTerrier warnt dann). Titel und URL werden ebenfalls begrenzt.
- **Ein Index je Variante:** `indices/<sammlung>__<stemmer>__<stoppwörter>`.
- **Suchen:** Die Anfrage wird bereinigt (Satzzeichen stören den Terrier-Parser nicht) und wie die
  Dokumente gestemmt. Gewichtungsmodelle: `BM25` (Standard), `TF_IDF`, `DPH`, `PL2`, `DirichletLM`, `Tf`.
- **Auswerten:** `eval` nutzt die Metriken aus `[eval] metrics` und vergleicht Varianten samt
  Signifikanztest mit der Baseline; `stemming` nutzt nDCG@10, AP@10 und RR@10. Nennen die Qrels
  unbekannte docnos, erscheint eine Warnung.

### Einstellungen (`didadex.toml`)

| Sektion | Inhalt |
|---|---|
| `[paths]` | Sammlung, Indexordner, Topics, Qrels (relativ zum Ordner der toml) |
| `[text]` | `stemmer`, `stopwords` (`german`, `terrier`, `none`) |
| `[retrieval]` | `wmodel`, `num_results`, `[retrieval.controls]` für Terrier-Parameter |
| `[eval]` | `metrics` |
| `[java]` | `home` |

### Datenformate

- Sammlung (`.jsonl`, ein Dokument pro Zeile): `{"docno": "...", "title": "...", "url": "...", "text": "..."}`;
  `title` und `url` sind optional, `docno` muss eindeutig sein
- `topics.tsv`: `qid<TAB>query`
- `qrels.tsv`: `qid<TAB>docno<TAB>label` (0 = irrelevant, 1 = relevant, 2 = sehr relevant)

`data/docs.jsonl`, `topics.tsv` und `qrels.tsv` sind ein kleines Beispiel (8 Dokumente, 4 Anfragen),
das nur zusammenpasst. Für eine andere Sammlung braucht es eigene Topics und Qrels.

### Ordnerstruktur

```
searchEngine/
├── src/didadex/       Python-Paket
│   ├── __main__.py    Einstieg für python -m didadex
│   ├── cli.py         Befehle
│   ├── menu.py        Menü und Dateiauswahl
│   ├── loaders.py     Konfiguration, Java-Pfad, Sammlung, Topics, Qrels
│   ├── textproc.py    Stemmer, Stoppwortliste, Tokeniser
│   ├── index.py       Index bauen und laden
│   ├── pipeline.py    Retrieval-Pipeline
│   └── evaluate.py    Experimente
├── docs/              CLI-Durchlauf mit Beispielausgaben
├── data/              Beispielsammlung, Topics, Qrels
│   └── legacy/        index.json einer früheren Version ohne PyTerrier (ungenutzt)
├── indices/           wird beim Indexieren erzeugt
├── didadex.toml       Einstellungen
├── pyproject.toml     Paketbeschreibung für pip install
├── requirements.txt   nur die Abhängigkeiten
└── README.md
```

## Stemming

Ein Stemmer kürzt Wortformen auf einen gemeinsamen Stamm, damit die Anfrage auch andere Formen findet.
Verglichen werden drei Varianten, jede mit eigenem Index:

| Variante | Einstellung | Bedeutung |
|---|---|---|
| kein Stemming | `text.stemmer=none` | Wörter bleiben unverändert |
| Porter | `text.stemmer=porter` | für Englisch, nur als Vergleich |
| Snowball-DE | `text.stemmer=german` | deutscher Stemmer, die relevante Variante für unsere Dokumente |

```powershell
didadex stem Häuser studieren Studierende
didadex index --all
didadex stemming
```

Ergebnis auf der Beispielsammlung (zu klein für belastbare Aussagen):

| | nDCG@10 | AP@10 | RR@10 |
|---|---|---|---|
| kein Stemming | 0.820 | 0.625 | 1.0 |
| Porter | 0.820 | 0.625 | 1.0 |
| Snowball-DE | 0.868 | 0.708 | 1.0 |

Die Snippets stammen aus `tutorial-stemming.ipynb` (Repo `Datenflix007/fsu_26ws_IR`, Branch `main`,
Commit `5a97398`) und sind im Code kommentiert. Die Zellnummern zählen **ab 0**. Korrigierte Fehler des Notebooks:

- Zelle 19 benutzt `index_german`, das nie definiert wird.
- Zelle 20: docno `d2` doppelt, qrels-Spalte `relevance` statt `label`, `d3` existiert nicht.
- `pt.BatchRetrieve` ist veraltet, jetzt `pt.terrier.Retriever`.
- Zelle 5 codiert `JAVA_HOME` fest, jetzt aus der Umgebung bzw. `[java] home` in `didadex.toml`.
- Cranfield ist englisch; die Ergebnisse dort sagen nichts über deutsche Dokumente.

## Offene Punkte auf dem Weg zur richtigen Suchmaschine

**Daten und Index**
- [ ] Crawler enger anbinden: neue Läufe automatisch übernehmen (bisher `documents.jsonl` von Hand angeben)
- [ ] Inkrementell indexieren; bisher wird immer alles neu gebaut
- [ ] Veraltete Indizes erkennen (geänderte Sammlung; gleicher Dateiname in anderem Ordner)
- [ ] Dubletten und Boilerplate (Navigation, Fußzeilen) entfernen

**Suchqualität**
- [ ] Deutsche Komposita zerlegen ("Informatikunterricht" → "Informatik", "Unterricht")
- [ ] Vollständigere Stoppwortliste
- [ ] Titel stärker gewichten (Felder, z. B. BM25F)
- [ ] Query Expansion (`pt.rewrite.RM3`), Synonyme
- [ ] Rechtschreibkorrektur und Vorschläge
- [ ] Re-Ranking mit einem deutschen oder mehrsprachigen Cross-Encoder, später Dense Retrieval
- [ ] Phrasensuche und Filter (bisher werden Operatoren aus der Anfrage entfernt)

**Evaluation**
- [ ] Topics und Qrels für die große Sammlung erstellen (Pooling); ohne sie ist keine Aussage möglich
- [ ] Mehr Anfragen, damit Signifikanztests etwas aussagen

**Bedienung und Betrieb**
- [ ] Web-Oberfläche oder API; dabei läuft die JVM dauerhaft, statt bei jedem Aufruf neu zu starten
- [ ] Snippets passend zur Anfrage mit hervorgehobenen Treffern (bisher nur der Textanfang)
- [ ] Blättern durch mehr als `num_results` Treffer
- [ ] Automatisierte Tests und CI
