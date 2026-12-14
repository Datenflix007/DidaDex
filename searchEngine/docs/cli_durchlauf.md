# CLI-Durchlauf mit verschiedenen Suchbegriffen

Ein beispielhafter Durchlauf von `didadex` auf der Kommandozeile. Die Ausgaben stammen aus einem echten Lauf am 14.12.2026 (Windows, JDK 24, Terrier 5.11). Java- und Warnmeldungen sind entfernt, Indexpfade gekürzt. Installation: siehe [README](../README.md#installation).

Alle Befehle laufen im Ordner `searchEngine/`. Ohne Befehl (`didadex`) startet stattdessen das Menü.

## Teil 1: Beispielsammlung (8 Dokumente)

Liegt im Repo, der Durchlauf ist damit nachvollziehbar.

### Index bauen

```text
> didadex index
[didadex] baue Index -> indices\docs__german__german
8 Dokumente, 92 Terme, 111 Tokens, Ø Länge 13.9
```

### Suchen

```text
> didadex search "Algorithmen im Unterricht"
   1. Storyline Units im naturwissenschaftlichen Unterricht   (Score 3.121)
      Storylines strukturieren den Unterricht entlang einer Leitfrage. Schülerinnen und Schüler
      entwickeln Modelle schrittweise und begründen Erklärungen.

   2. Algorithmen im Anfangsunterricht   (Score 2.162)
      Algorithmen werden im Anfangsunterricht oft über Alltagsbeispiele eingeführt, etwa
      Kochrezepte. Unplugged-Aktivitäten unterstützen das algorithmische Denken.

   3. Computational Thinking   (Score 1.415)
      Computational Thinking umfasst Zerlegung, Mustererkennung, Abstraktion und Algorithmen.
      Der Begriff wird in der Didaktik kontrovers diskutiert.
```

Auf Platz 1 steht ein Dokument, in dem Algorithmen gar nicht vorkommen. „Unterricht“ steht in dieser kleinen Sammlung nur in diesem einen Dokument als eigenes Wort (zweimal) und wiegt deshalb schwerer als „Algorithmen“. Komposita wie „Anfangsunterricht“ werden nicht zerlegt.

```text
> didadex search "fundamentale Ideen Informatik"
   1. Fundamentale Ideen der Informatik   (Score 5.041)
      Schwill beschreibt fundamentale Ideen als Kriterien für die Auswahl von
      Unterrichtsinhalten. Algorithmisierung, Modularisierung und Sprache gelten als
      Masterideen.

   2. Unterrichtsplanung im Fach Informatik   (Score 4.120)
      Bei der Unterrichtsplanung werden Lernziele, Kompetenzen und Methoden aufeinander
      abgestimmt. Fundamentale Ideen helfen bei der didaktischen Reduktion.
```

```text
> didadex search "Modelle entwickeln"
   1. Storyline Units im naturwissenschaftlichen Unterricht   (Score 4.495)
      Storylines strukturieren den Unterricht entlang einer Leitfrage. Schülerinnen und Schüler
      entwickeln Modelle schrittweise und begründen Erklärungen.
```

```text
> didadex search Stemming
   1. Stemming im Deutschen   (Score 3.121)
      Der German Snowball Stemmer kürzt Wörter auf ihren Wortstamm. Stemming kann den Recall
      erhöhen, verbessert die Ergebnisse aber nicht immer.
```

Ein Begriff, der in keinem Dokument steht, liefert nichts:

```text
> didadex search Photosynthese
  Keine Treffer.
```

### Stemmer ansehen

```text
> didadex stem Häuser studieren Studierende Algorithmen
  Wort        | Porter      | Snowball-DE
  ------------+-------------+------------
  Häuser      | häuser      | haus
  studieren   | studieren   | studi
  Studierende | studierend  | studier
  Algorithmen | algorithmen | algorithm
```

### Auswerten

```text
> didadex eval --variant "text.stemmer=none"
[didadex] baue Index -> indices\docs__none__german
             name    AP  P@5  nDCG@5  AP +  AP -  AP p-value  P@5 +  P@5 -  P@5 p-value  nDCG@5 +  nDCG@5 -  nDCG@5 p-value
         baseline 0.708 0.30   0.868   NaN   NaN         NaN    NaN    NaN          NaN       NaN       NaN             NaN
text.stemmer=none 0.625 0.25   0.820   0.0   1.0    0.391002    0.0    1.0     0.391002       0.0       1.0        0.391002
```

```text
> didadex stemming
[didadex] baue Index -> indices\docs__porter__german
         name  nDCG@10  AP@10  RR@10
kein Stemming    0.820  0.625    1.0
       Porter    0.820  0.625    1.0
  Snowball-DE    0.868  0.708    1.0
```

Vier Anfragen sind zu wenig für belastbare Aussagen (p ≈ 0,39).

## Teil 2: Crawl-Ergebnis (9307 Dokumente)

Grundlage ist der Crawler-Lauf `2026-11-13_16-45-27`. Laufdaten sind nicht im Repo; mit einem anderen Lauf weichen die Treffer ab. Für diesen Teil: 5 Treffer je Anfrage (`--set retrieval.num_results=5`, in den Befehlen unten weggelassen).

```powershell
$lauf = "../crawler/outputs/runs/2026-11-13_16-45-27/documents.jsonl"
```

### Index bauen

```text
> didadex --set paths.collection=$lauf index
[didadex] baue Index -> indices\documents__german__german
9307 Dokumente, 281464 Terme, 11380011 Tokens, Ø Länge 1222.7
```

### Suchen

Beim ersten Beispiel die vollständige Ausgabe mit Textanfang:

```text
> didadex --set paths.collection=$lauf search Stationenlernen
   1. Lernen an Stationen: Vorsicht vor der Zecke! | Unterrichtsmaterial Grundschule - Lehrer-Online   (Score 14.712)
      https://www.lehrer-online.de/unterricht/grundschule/sachunterricht/natur-und-umwelt/unterrichtseinheit/ue/lernen-an-stationen-vorsicht-vor-der-zecke
      In dieser Unterrichtseinheit lernen die Schülerinnen und Schüler die Lebensweise und den
      Lebensraum von Zecken kennen. Aufgrund dieser Kenntnisse erwerben die Lernenden sachlich
      fundierte Handlungskompetenz in Bezug auf Prophylaxe, Schutz und Erste H …

   2. Stationenlernen – ZUM Deutsch Lernen   (Score 14.677)
      https://deutsch-lernen.zum.de/wiki/Stationenlernen
      Lernstationen im DaF-Unterricht - von johaka mit fächerunabhängigen Informationen
      Stationenlernen ist eine Form des offenen Unterrichts , in der Schüler individuell oder in
      Kleingruppen aktiv und selbständig tätig werden. Der Lehrer stellt "Lerninsel …

   3. Stationenlernen – Wikipedia   (Score 14.212)
      https://de.wikipedia.org/wiki/Stationenlernen
      Das Stationenlernen , auch als Lernen an Stationen , Stationenbetrieb , Stationenarbeit
      rsp. Lernzirkel bzw. Lerntheke (oder Lehrtheke ) bezeichnet, ist eine Lehrtechnik , bei
      der die Schüler in der Regel selbstgesteuert und eigentätig anhand vorbere …

   4. Stationenlernen und Lerntheke: Möglichkeiten und Voraussetzungen für offene Lernformen im Unterricht - Lehrer-Online   (Score 13.563)
      https://www.lehrer-online.de/unterricht/sekundarstufen/faecheruebergreifend/artikel/fa/stationenlernen-und-lerntheke-moeglichkeiten-und-voraussetzungen-fuer-offene-lernformen-im-unterricht
      Dieser Fachartikel zum "Stationenlernen und Lerntheke" diskutiert Möglichkeiten und
      Voraussetzungen dieser beiden offenen Lernformen, erläutert Unterschiede und zeigt ihren
      Einsatz sowie ihre Durchführung im Unterricht auf. Die Vorbereitung des Unter …

   5. Ideen für die ersten Musikstunden in Klasse 5 - Lehrer-Online   (Score 13.460)
      https://www.lehrer-online.de/unterricht/sekundarstufen/geisteswissenschaften/musik/unterrichtseinheit/ue/ideen-fuer-die-ersten-musikstunden-in-klasse-5
      In dieser Unterrichtseinheit lernen sich die Schülerinnen und Schüler, die neu an einer
      weiterführenden Schule sind, auf eine neue, musikalische Weise kennen. Besonders das
      kreative, spielerische und eher praktisch veranlagte Fach Musik kann für Schü …
```

Ab hier nur Titel und URL:

```text
> didadex --set paths.collection=$lauf search "Bruchrechnung Arbeitsblatt"
   1. Bruchrechnen - Schule.at |   (Score 17.887)
      https://www.schule.at/tools-apps/tools-zum-erstellen-klassischer-arbeitsblaetter/bruchrechnen
   2. Matthias Römer: Bruchrechnung-September_2011 | Bildungsserver Berlin-Brandenburg   (Score 16.260)
      https://bildungsserver.berlin-brandenburg.de/sinus-be-roemer-brueche
   3. Sinus Unterrichtsmaterial   (Score 15.907)
      https://bildungsserver.hamburg.de/schulfaecher/mint/mathematik/sinus-hamburg/sinus-materialien/sinus-unterrichtsmaterial/word-vorlagen-706598
   4. Prozentrechnung - IQSH Fachportal   (Score 15.696)
      https://fachportal.lernnetz.de/sh/themen/handreichung-mathematik/handreichung-7-8-9/potenzrechnung.html
   5. Bruchrechnung - IQSH Fachportal   (Score 15.044)
      https://fachportal.lernnetz.de/sh/themen/handreichung-mathematik/handreichung-5-6/bruchrechnung.html
```

```text
> didadex --set paths.collection=$lauf search "Fake News erkennen"
   1. Fake oder nicht fake – Handysektor   (Score 20.912)
      https://www.handysektor.de/artikel/fake-oder-nicht-fake
   2. Politische_Bildung_Sek_Fake_News_Angerer___Maetschke.pdf   (Score 20.605)
      https://bildungsserver.berlin-brandenburg.de/fileadmin/bbb/rlp-online/Teil_B/Medienbildung/Materialien/Medienbildung/Bausteine/Politische_Bildung_Sek_Fake_News_Angerer___Maetschke.pdf
   3. Umgang mit Fake News – digitale Desinformation - ZSL   (Score 20.456)
      https://zsl-bw.de/,Lde/9945997
   4. eLecture: Fakt oder Fake? – Fake News erkennen | Virtuelle PH   (Score 20.436)
      https://www.virtuelle-ph.at/veranstaltung/electure-fakt-oder-fake-fake-news-erkennen-2
   5. Englisch_Sek_Fake_News_Grimm___Gregory.pdf   (Score 20.164)
      https://bildungsserver.berlin-brandenburg.de/fileadmin/bbb/rlp-online/Teil_B/Medienbildung/Materialien/Medienbildung/Bausteine/Englisch_Sek_Fake_News_Grimm___Gregory.pdf
```

```text
> didadex --set paths.collection=$lauf search "Weimarer Republik"
   1. Weimarer Republik – ZUM-Unterrichten   (Score 22.953)
      https://unterrichten.zum.de/wiki/Weimarer_Republik
   2. Berlin im Weimarer Kino - Impulse | Kinofenster   (Score 21.991)
      https://www.kinofenster.de/filme/filme-des-monats/babylon-berlin/45617/berlin-im-weimarer-kino-impulse
   3. Weimarer Verfassung – ZUM-Unterrichten   (Score 21.803)
      https://unterrichten.zum.de/wiki/Weimarer_Verfassung
   4. segu_WeimarerRepublik.pdf   (Score 21.504)
      https://segu-geschichte.de/wp-content/uploads/2020/03/segu_WeimarerRepublik.pdf
   5. Mission 1929 – Freiheit unter Druck | Games zur politischen Bildung | bpb.de   (Score 21.493)
      https://www.bpb.de/lernen/games/gzpb/546657/mission-1929-freiheit-unter-druck/
```

```text
> didadex --set paths.collection=$lauf search "Gruppenpuzzle Methode"
   1. Gruppenpuzzle – Wikipedia   (Score 13.071)
      https://de.wikipedia.org/wiki/Gruppenpuzzle
   2. Methode Gruppenpuzzle   (Score 12.645)
      https://lehrerfortbildung-bw.de/st_kompetenzen/weiteres/medien/gender/bausteine/puzzle.htm
   3. Gruppenpuzzle – ZUM-Unterrichten   (Score 12.432)
      https://unterrichten.zum.de/wiki/Gruppenpuzzle
   4. Gruppenpuzzle – ZUM Deutsch Lernen   (Score 12.208)
      https://deutsch-lernen.zum.de/wiki/Gruppenpuzzle
   5. Methodenvermittlung planen   (Score 12.074)
      https://lehrerfortbildung-bw.de/st_kompetenzen/weiteres/projekt/projektkompetenz/methoden/vermittlung.htm
```

```text
> didadex --set paths.collection=$lauf search "Klimawandel im Geographieunterricht"
   1. Talking about statistics and climate change - Lehrer-Online   (Score 14.997)
      https://www.lehrer-online.de/unterricht/sekundarstufen/fremdsprachen/englisch/unterrichtseinheit/ue/talking-about-statistics-and-climate-change
   2. Fridays for Future: Schule schwänzen und demonstrieren für das Klima - Lehrer-Online   (Score 14.799)
      https://www.lehrer-online.de/unterricht/sekundarstufen/geisteswissenschaften/religion-ethik/unterrichtseinheit/ue/fridays-for-future-schule-schwaenzen-und-demonstrieren-fuer-das-klima
   3. Umweltschutz und Klimawandel im Unterricht (Teil 2)   (Score 14.259)
      https://appcamps.de/2021/06/24/umweltschutz-und-klimawandel-im-unterricht
   4. Hochwasser – ZUM-Unterrichten   (Score 14.253)
      https://unterrichten.zum.de/wiki/Hochwasser
   5. Geographiedidaktik – Wikipedia   (Score 13.856)
      https://de.wikipedia.org/wiki/Geographiedidaktik
```

```text
> didadex --set paths.collection=$lauf search "Photosynthese Unterrichtsentwurf"
   1. Kostenloses Biologie Unterrichtsmaterial für die Grundschule und Sekundarstufe   (Score 16.897)
      https://medienportal.siemens-stiftung.org/de/unterrichtsmaterial-biologie
   2. Fotosynthese Unterrichtsmaterial mit Erklär-Video für Sekundarstufen - Lehrer-Online   (Score 15.237)
      https://www.lehrer-online.de/unterricht/sekundarstufen/naturwissenschaften/biologie/unterrichtseinheit/ue/fotosynthese
   3. gmk60_shamat2.pdf   (Score 13.011)
      https://www.gmk-net.de/wp-content/uploads/2024/11/gmk60_shamat2.pdf
   4. Der Prager Frühling - Deutscher Bildungsserver   (Score 12.550)
      https://www.bildungsserver.de/schule/prager-fruehling-6376-de.html
   5. Theologischer Kommentar und Bausteine   (Score 12.533)
      https://lehrerfortbildung-bw.de/u_gewi/religion-rk/gym/bp2016/fb11/4_heilig/3_kommentar/
```

## Beobachtungen

Eindrücke aus der Trefferliste, keine Evaluation (dafür fehlen Topics und Qrels für die große Sammlung):

- Feste Begriffe wie „Gruppenpuzzle“, „Weimarer Republik“ oder „Fake News“ treffen gut.
- **Schreibvarianten** werden nicht zusammengeführt: Die Einheit zur „Fotosynthese“ schreibt das Wort 46-mal mit F und nur 5-mal mit Ph; zur Anfrage „Photosynthese Unterrichtsentwurf“ zählen nur die Ph-Stellen. Sie steht auf Platz 2, die Plätze 3–5 sind dem Titel nach am Thema vorbei.
- Bei „Klimawandel im Geographieunterricht“ führt eine Englisch-Einheit die Liste an. Eine Komposita-Zerlegung („Geographie“, „Unterricht“) könnte helfen, getestet ist das nicht.
- Auch Nicht-Unterrichtsmaterial wie Wikipedia-Artikel und Übersichtsseiten erscheint in den Treffern.
