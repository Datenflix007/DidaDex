<p align="center">
  <img src="assets/didadex.png" alt="DidaDex-Logo: aufgeschlagenes Buch mit Lupe" width="160">
</p>

# DidaDex

Didaktisch-methodische Suchmaschine für Unterrichtsmaterialien. Das Repo besteht aus zwei getrennten Teilen:

| Ordner | Aufgabe | Start (im Repo-Hauptordner) |
|---|---|---|
| [`crawler/`](crawler/README.md) | Material sammeln: Crawler, Desktop-Oberfläche, Materialviewer | `python crawler/engine_desktop.py` |
| [`searchEngine/`](searchEngine/README.md) | Material durchsuchen: die Suchmaschine `didadex` (PyTerrier) | `cd searchEngine`, dann `pip install -e .` und `didadex` |

Verbunden sind beide über eine Datei: Der Crawler schreibt `crawler/outputs/runs/<RUN_NAME>/documents.jsonl`,
`didadex` indexiert sie (siehe [searchEngine/README.md](searchEngine/README.md)).

Beispiel für die Bedienung: [CLI-Durchlauf mit verschiedenen Suchbegriffen](searchEngine/docs/cli_durchlauf.md)

Projektidee: [docs/projectPitch.md](docs/projectPitch.md)
