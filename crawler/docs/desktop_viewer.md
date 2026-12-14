# 11.11.2026 – Native Materialanzeige und Seed-Round-Robin-DFS

## Motivation

Die ersten kurzen Testläufe lieferten wenige, aber inhaltlich brauchbare Dokumente. Nach einem zweiminütigen Crawl ist eine geringe Zahl indexierter Dokumente **noch kein Nachweis** für eine unzureichende Navigationstiefe. Im Zuge der neuen Scheduler-Änderung wurde zusätzlich eine Seed-weise, schrittweise vertiefte Round-Robin-DFS eingebaut; die Klassifikationslogik bleibt erhalten. Details: [`crawling_strategy.md`](crawling_strategy.md).

## Geänderte oder ergänzte Dateien

| Pfad | Änderung |
|---|---|
| `crawler/crawler.py` | Kanonische Laufzeit: parallele `robots.txt`-Abfrage (je Host geschützt), Round-Robin-DFS mit progressiver Tiefengrenze und persistenter Seed-Zuordnung. |
| `crawler/config/*.json` | Ausgelagerte Quell-/Seed-Kataloge, Seed-Ergänzungen und Fach-Aliase. |
| `crawler/crawledDataViewer/viewer_tk.py` | Neuer Tkinter-Viewer, der ohne Webserver oder Streamlit im Python-Fenster läuft. |
| `crawler/engine.py` | Vereint Launcher, native Viewer-Registerkarte, Live-Dashboard und zwei DFS-Eingabefelder. `engine_desktop.py` ist ein kompatibler Starter. |
| `crawler/README.md` | Start- und Funktionsbeschreibung aktualisiert. |
| `crawler/docs/desktop_viewer.md` | Diese technische Dokumentation. |

**Bewusst nicht ersetzt:** `crawler/crawledDataViewer/viewer.py` und die Requirements-Dateien. Der bestehende Crawler-Funktionsumfang und die Inhaltsklassifikation bleiben erhalten, sein Scheduling ist jedoch bewusst geändert. `python crawler/engine.py` startet die vereinheitlichte Oberfläche und führt den kanonischen Python-Crawler mit Round-Robin-DFS aus. Das Notebook ist nur noch Referenzmaterial.

## Start

1. Im Repo-Hauptordner `python crawler/engine.py` ausführen (Windows mit Tkinter, Python 3.10+); `python crawler/engine_desktop.py` bleibt kompatibel.
2. Im Tab **Crawled Data Viewer** Lauf auswählen oder auf **JSONL öffnen** klicken. Unabhängig davon: `python crawler/crawledDataViewer/viewer_tk.py`.

## Warum der Crawl mit wenigen Treffern enden kann

Die Laufzeit enthält DNS-/TLS-Verbindungen, initiale `robots.txt`-Abrufe, Download von HTML, HTML-Analyse und gegebenenfalls Materialdateien. Jede von der Klassifizierung abgelehnte Seite erzeugt **keinen** Korpuseintrag, kann aber weiterführende Links erschließen. Daher ist *„vier Dokumente nach zwei Minuten“* nicht mit *„vier Seiten besucht“* gleichzusetzen. Stattdessen `progress.log`, `crawler_state.sqlite` und `depth_heatmap.html` eines längeren Laufs prüfen.

## Nächste sinnvolle Evaluation

- Für eine kurze Vorprüfung 5 oder 10 Minuten wählen; für längere Durchläufe stehen ganze Stunden bis 60 h zur Verfügung. Möglichst einen neuen Laufnamen verwenden.
- Anzahl erledigter URLs, Fehler, Warteschlangenwachstum, Tiefe > 0 und Zahl der wirklich indexierten Dokumente in `progress.log` / Heatmap kontrollieren.
- Qualitätsstichprobe von 20–50 Treffern anhand *konkreter Unterrichtsaufträge*, fachlicher Eignung, Materialverweise und Nutzbarkeit bilden.
- Erst dann entscheiden, ob Navigation, Materialerkennung oder Klassifikationsschwellen angepasst werden müssen.

## Hinweis zu robots.txt und Lizenz

Die Änderung betrifft **nur** die Parallelität verschiedener Hosts. Pro Host bleibt der bestehende Lock erhalten und `DOWNLOAD_DELAY_SECONDS` sowie `robots.txt`-Crawl-Delays werden berücksichtigt. Auch die erlaubte Hostliste und die Materiallizenzprüfung wurden nicht gelockert. Ein Lizenzhinweis im Viewer ist lediglich aus den Metadaten übernommen.
