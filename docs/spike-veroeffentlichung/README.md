# Spike: Veröffentlichung von Ergebnissen aus lizenzierten Daten

Spike zu Issue #92. Das Ergebnis steht in [ADR-0010](../adr/0010-oeffentliche-datenquellen.md).

## Frage

Welche aus den iShares-Exporten abgeleiteten Ergebnisse dürfen ins Repo und ins README, z. B. Überschreitungsquoten, Testergebnisse, Verlustfunktionen oder Plots? Wie zeigt v0.1 echte Ergebnisse, wenn das nicht erlaubt ist?

Anlass: [`docs/datenbeschaffung.md`](../datenbeschaffung.md) gibt die Nutzungsbedingungen nur sinngemäß wieder („Originaltext noch zu prüfen“, Stand 16.11.2026). #49 und #52 verlangen Tabellen und Plots mit Ergebnissen.

## Zeitbox

Maximal 4 Stunden. Verlängerung nur mit Begründung im Issue.

## Optionen

- **(a)** Aggregierte Ergebnisse aus GRON und Global Infrastructure veröffentlichen.
- **(b)** Zusätzliche, öffentliche Reihe nur aus EZB-Daten: eine Nullkuponanleihe mit konstanter Restlaufzeit von 5 Jahren aus der EZB-Zinsstrukturkurve (AAA). Ihre Ergebnisse gehen ins README.
- **(c)** Im Repo nur synthetische Beispiele, echte Ergebnisse bleiben lokal.
- **(d)** Zustimmung von BlackRock für die Veröffentlichung anfragen.

Die Optionen schließen sich nicht aus. Für GRON und Global Infrastructure gilt in jedem Fall: Die Auswertung läuft weiter, die Frage betrifft nur die Veröffentlichung.

## Entscheidungsregeln

1. Maßgeblich ist der Originaltext der Nutzungsbedingungen (iShares, ggf. Indexanbieter, EZB), mit Link, Abschnitt und Abrufdatum. Gibt es mehrere Fassungen (Privatanleger, professionelle Anleger), gilt die strengere.
2. Was nicht ausdrücklich erlaubt ist, gilt als nicht erlaubt.
3. Kategorien:
   - K1 Strukturangaben: Anzahl der Werte, Zeiträume, Lücken, Konventionen
   - K2 statistische Ergebnisse: Kennzahlen, Korrelationen, Testergebnisse, Verlustfunktionen
   - K3 Daten und Darstellungen: Reihen, Renditen, Plots von Reihen oder Prognosen

   K1 gilt als erlaubt, solange keine Kurs- oder Renditewerte enthalten sind. K2 und K3 aus iShares-Daten nur mit schriftlicher Zustimmung.
4. EZB-Statistiken dürfen mit Quellenangabe genutzt werden. Daraus berechnete Werte werden als eigene Berechnung gekennzeichnet; die Originalwerte bleiben unverändert. Führt das ECB Data Portal „ECB“ als Quelle einer Reihe, gilt sie als ESZB-Statistik.
5. Gewählt wird die Option, die echte Ergebnisse zeigt, ohne rechtliche Unsicherheit und mit dem geringsten Zusatzaufwand. Bei Gleichstand die mit weniger Änderungen am Umfang aus ADR-0005.
6. Rückfallregel: Ist am Ende der Zeitbox nichts geklärt, gilt für iShares-Ergebnisse Option (c).
7. Eine Zustimmung von BlackRock wird nicht eingeplant. Trifft sie ein, wird neu entschieden.

## Fundstellen (Schritt 2, abgerufen am 01.12.2026)

### iShares: „Impressum / Rechtliche Hinweise“

Zwei Fassungen, im entscheidenden Wortlaut gleich:

- Privatanleger: https://www.ishares.com/de/privatanleger/de/nutzungsbedingungen
- Professionelle Anleger: https://www.ishares.com/de/professionelle-anleger/de/nutzungsbedingungen

Die Exporte wurden über die Fassung für Privatanleger geladen.

| Abschnitt | Inhalt (sinngemäß) | Regel |
|---|---|---|
| Risikohinweise → Inhalt und Benutzung dieser Website | Die Website ist nur für den persönlichen und internen Gebrauch bestimmt. Kommerzielle Nutzung ist untersagt, mit oder ohne Gewinnerzielungsabsicht. Ausnahme: Finanzberater, die Fondsinformationen für Kunden suchen. | 1, 2 |
| Risikohinweise → Inhalt und Benutzung dieser Website | Aus den Informationen der Website dürfen keine Sekundärwerke verkauft, kopiert, publiziert, verbreitet, übertragen, modifiziert, veröffentlicht, reproduziert **oder erstellt** werden. Framing ist untersagt. | 2, 3 |
| Risikohinweise → Rechte an geistigem Eigentum | Inhalte sind urheberrechtlich geschützt. Jede Vervielfältigung von Informationen oder Daten braucht die vorherige Genehmigung von BlackRock (Netherlands) B.V. oder der Partei, der der Inhalt zugeschrieben wird. | 3, 7 |
| Datenschutz → Haftungsausschlüsse für Indizes | FTSE hält die Rechte an den Indexwerten (Privatanleger: Urheber- und Datenbankrechte; professionelle Anleger: Urheberrechte). MSCI fördert die Fonds nicht und haftet nicht. Bloomberg wird nicht erwähnt. | 1 |
| ganze Seite | Downloads, Excel-Exporte und historische Daten werden nicht eigens geregelt. | 2 |

### EZB

| Quelle | Inhalt (sinngemäß) | Regel |
|---|---|---|
| [Policy regarding the reuse of ESCB statistics](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html), gemeinsame Bedingungen | Öffentlich verfügbare ESZB-Statistiken dürfen kostenlos wiederverwendet werden, auch kommerziell. Bedingungen: Quelle nennen (Beispiel „Source: ECB statistics.“), Statistiken einschließlich Metadaten nicht verändern. | 4 |
| dieselbe Seite, Regeln 1 bis 4 | (1) gilt für Statistiken im Standardformat, Disclaimer von EZB und Zentralbanken beachten; (2) Daten Dritter nur mit Erlaubnis des Urhebers; (3) kein Anspruch auf Kontinuität, Revisionen möglich; (4) Zugang kann in Ausnahmefällen beschränkt werden. | 4 |
| [Disclaimer & copyright](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html) | Werden Informationen weitergegeben oder vervielfältigt, müssen sie korrekt wiedergegeben und die EZB als Quelle genannt werden. | 4 |
| [Technische Notiz zu den Zinsstrukturkurven](https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/euro_area_yield_curves/shared/pdf/technical_notes.pdf) | Die EZB schätzt die Kurven selbst (Svensson-Modell, stetige Verzinsung), täglich ab 06.09.2004. Eingangsdaten: Anleihekurse von EuroMTS, Ratings von Fitch. | 4 |
| [Data Portal, YC 5 Jahre AAA](https://data.ecb.europa.eu/data/datasets/YC/YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y) | Als Quelle der Reihe ist „ECB“ angegeben. | 4 |

### Abgleich mit den Regeln (vorläufig, Bewertung in Schritt 4)

- Option (a): K2- und K3-Ergebnisse aus iShares-Daten sind nicht ausdrücklich erlaubt, Vervielfältigung braucht eine Genehmigung (Regeln 2 und 3). Ohne (d) scheidet (a) aus.
- Option (b): Die Zinsreihe gilt nach Regel 4 als ESZB-Statistik. Eigene Berechnungen daraus sind zulässig, wenn die Quelle genannt und das Ergebnis als eigene Berechnung gekennzeichnet ist.
- Offen für Schritt 4: Die Verbotsliste nennt auch das **Erstellen** von Sekundärwerken. Erlaubt ist ausdrücklich nur der persönliche und interne Gebrauch. Ob die lokale Auswertung für ein Bewerbungsprojekt darunterfällt, betrifft Option (c).

## Zwischenergebnis (01.12.2026): keine iShares-Daten mehr

Die iShares-Bedingungen erlauben ausdrücklich nur den persönlichen und internen Gebrauch. Die Verbotsliste nennt auch das Erstellen von Sekundärwerken. Ob die Auswertung für ein Bewerbungsprojekt noch persönlicher Gebrauch ist, ist nicht ausdrücklich geregelt. Nach Regel 2 gilt sie damit als nicht erlaubt.

Folge: Das Projekt verwendet keine iShares-Daten mehr, auch nicht lokal. Option (c) entfällt für iShares, (a) und (d) entfallen damit ebenfalls. Stattdessen werden Ersatzreihen gesucht, deren Nutzung und Veröffentlichung erlaubt ist (Erweiterung von Option b).

Die Richtung stand fest, bevor die Regeln committet waren. Die Regeln wurden am 30.11.2026 entworfen, also vor dieser Entscheidung, und sind unverändert.

## Auswahlkriterien für Ersatzreihen

Festgelegt vor der Sichtung der Kandidaten (eigener Commit), danach nicht mehr angepasst.

**K.-o.-Kriterien**

1. Nutzung und Veröffentlichung abgeleiteter Ergebnisse sind ausdrücklich erlaubt (ESZB-Regelung oder gleichwertig); als Quelle der Reihe ist die Zentralbank selbst angegeben (Regel 4).
2. Abruf ohne Login über eine dokumentierte Schnittstelle oder einen festen Download, per Skript reproduzierbar.
3. Tägliche Frequenz (Handels- oder Geschäftstage).
4. Mindestens 1.000 Tagesrenditen bis November 2026 (250 Tage Schätzfenster, dazu genug Backtest-Tage; GARCH braucht mindestens 500 Beobachtungen).

**Bewertung (1 = schwach, 3 = stark)**

- Themenpassung: Bezug zu grünen Anleihen
- Bezug zur Fragestellung: Euro-Anleihen, Zins- und Marktrisiko
- Länge der Historie (Teststärke im Backtest)
- Aufwand der Anbindung (vorhandener EZB-Client oder neue Quelle)
- Aufwand der Konstruktion (Rendite direkt aus Kursen oder aus Zinsen berechnet)

**Zusammensetzung**

- Höchstens drei Tagesreihen.
- Wenn eine Reihe mit Bezug zu grünen Anleihen die K.-o.-Kriterien erfüllt, wird sie Zielreihe.
- Mindestens eine Reihe mit langer Historie (vor 2010) als Referenz für Backtest und GARCH.

**Rückfallregel**

Erfüllt keine grüne Reihe die K.-o.-Kriterien, ist die Zielreihe die EZB-Nullkuponreihe (AAA, 5 Jahre). Der Bezug zu grünen Anleihen bleibt dann über CSEC und SHSS (#51).

## Sichtung der Kandidaten (Schritt 4)

Recherche am 01.12.2026, Abrufe lokal am 01.12.2026 mit `pruefe_kandidaten.py` (Ausgabe unten).

### K.-o.-Kriterien

| Kandidat | K.o. 1 Lizenz | K.o. 2 Abruf | K.o. 3 täglich | K.o. 4 ≥ 1.000 Renditen |
|---|---|---|---|---|
| 1 EZB-Zinsstruktur AAA, 5 Jahre (`YC`, `G_N_A`) | erfüllt: Quelle „ECB“, ESZB-Regelung | erfüllt: EZB-SDMX, vorhandener Client | erfüllt: TARGET-Geschäftstage | erfüllt: 5.683 Renditen, 06.09.2004 bis 27.11.2026 |
| 2 EZB-Zinsstruktur alle Emittenten, 5 Jahre (`YC`, `G_N_C`) | erfüllt: Quelle „ECB“, Anbieter ECB [4F] (Data Portal, geprüft an der Schwesterreihe `G_N_C.SV_C_YM.SR_7Y` desselben Kurvensatzes) | erfüllt: EZB-SDMX, vorhandener Client | erfüllt | erfüllt: 5.683 Renditen, gleicher Zeitraum |
| 3 Grüne Bundeswertpapiere und konventionelle Zwillinge | erfüllt (Lesart): Bundesbank-Referenzpreise sind von der Bundesbank erstellte Informationen; Weitergabe und Vervielfältigung erlaubt mit „Quelle: Deutsche Bundesbank“, ohne gesonderte Genehmigung (Nutzungsbedingungen, Abschnitt 4.1) | **Auslegungsfrage**, siehe unten | erfüllt: börsentäglich | voraussichtlich erfüllt: Zwillingspaar ab 02.09.2020, rund 1.550 Handelstage; beim Einlesen zählen |
| 4 Bundesbank-Zinsstruktur für Bundeswertpapiere, 5 Jahre (`BBSIS`) | erfüllt: ESZB-Regelung der Bundesbank | erfüllt: Bundesbank SDMX Web Service; CSV mit Semikolon | erfüllt: Spot-Rate (`ZST`) und Kuponrendite (`ZAR`) als Tagesreihen | erfüllt: 7.441 Renditen, 07.08.1997 bis 30.11.2026 |

### Beobachtungen aus dem Abruf

- Beide EZB-Reihen: höchstens eine Lücke über fünf Kalendertage (vermutlich Feiertagsschließung von TARGET, nicht geprüft). Zinsen zwischen −1,00 % und 4,81 %, Tagesrenditen der Nullkuponreihe bis rund ±1,5 %; das passt zu Zinsbewegungen von rund 30 Basispunkten bei 5 Jahren Laufzeit.
- EZB AAA gegen EZB alle Emittenten: Korrelation der Tagesrenditen 0,79. Die zweite Reihe trägt eigenes Risiko (Spread schwächerer Staaten) und ist keine Kopie der ersten.
- EZB AAA gegen Bundesbank: Korrelation nur 0,60, obwohl beide fast nur Anleihen mit Bestnote abbilden. Vermutung: unterschiedlicher Messzeitpunkt am Tag. Die Bundesbank-Zinsstruktur beruht auf den Bundesbank-Referenzpreisen, die um die Mittagszeit ermittelt werden; die EZB-Kurve bezieht sich vermutlich auf Schlusskurse. Prüfung: Versatz- und Wochenvergleich im Skript (Ausgabe unten).
- Spot-Rate und Kuponrendite der Bundesbank sind fast gleich (Korrelation 0,993); für eine Nullkuponanleihe passt die Spot-Rate.

### Befunde zu Kandidat 3 (01.12.2026)

- **Daten:** Die Bundesbank veröffentlicht „Kurse und Renditen börsennotierter Bundeswertpapiere“ als Monatsdateien mit Tageswerten je ISIN (Kurs, Rendite, Kurs plus Stückzinsen), als PDF und als **XLSX**. Die Listenseite hat 394 Einträge auf 39 Seiten: https://www.bundesbank.de/dynamic/action/de/service/bundeswertpapiere/kurse-und-renditen/810554/kurse-und-renditen-boersennotierter-bundeswertpapiere. Ab welchem Monat es XLSX gibt, ist noch zu prüfen.
- **Zeitreihendatenbank:** keine Zeitreihe je ISIN gefunden.
- **Adressen:** Jede Monatsdatei hat eine dauerhafte Adresse der Form `…/resource/blob/{id}/{hash}/…/{JJJJ-MM}-excel-data.xlsx`. Kennung und Hash lassen sich nicht aus dem Monat ableiten.
- **Geeignetes Paar:** grüne Bundesanleihe 0 % 15.08.2030 (DE0001030708, emittiert 02.09.2020) und konventioneller Zwilling 0 % 15.08.2030 (DE0001102507). Beide ohne Kupon: Die Tagesrendite ergibt sich direkt aus dem Kurs, Kupontermine entfallen. Die Renditedifferenz der beiden ist die grüne Prämie.
- **Einschränkung:** Die Restlaufzeit sinkt von 10 auf unter 4 Jahre; das Zinsrisiko der Anleihe nimmt über die Zeit ab. Für Backtests mit rollierendem Fenster ist das vertretbar, muss aber in den Grenzen stehen.

**Auslegungsfrage zu K.o. 2:** Es gibt keine dokumentierte Schnittstelle. Werden die Adressen der benötigten Monatsdateien einmal erfasst und als Liste ins Repo gelegt, lädt ein Skript sie ohne Login reproduzierbar. Ob das als „fester Download“ gilt, entscheidet Max:

- **Lesart A (streng):** Nur eine dokumentierte Schnittstelle oder aus dem Datum ableitbare Adressen gelten. K.o. 2 ist nicht erfüllt, es greift die Rückfallregel.
- **Lesart B (Zweck):** Das Kriterium soll Reproduzierbarkeit ohne Login sichern. Eine committete Liste dauerhafter Adressen erfüllt das. K.o. 2 ist erfüllt, Kandidat 3 wird Zielreihe.

### Bewertung (Vorschlag, 1 = schwach, 3 = stark)

| Kandidat | Thema grün | Bezug Fragestellung | Länge | Anbindung | Konstruktion | Summe |
|---|---|---|---|---|---|---|
| 1 EZB AAA 5J | 1 | 3 | 3 | 3 | 2 | 12 |
| 2 EZB alle Emittenten 5J | 1 | 3 | 3 | 3 | 2 | 12 |
| 3 Grüne Bundeswertpapiere | 3 | 3 | 2 | 1 | 2 | 11 |
| 4 Bundesbank Bund 5J | 1 | 3 | 3 | 2 | 2 | 11 |

Begründung der Abweichungen:
- Kandidat 3: einzige Reihe mit grünem Bezug; die Renditedifferenz zum Zwilling misst die grüne Prämie direkt. Anbindung schwach: keine Schnittstelle, Monatsdateien über eine Adressliste. Konstruktion nach den Befunden 2 statt 1: Das Paar ohne Kupon braucht keine Kuponbehandlung; Abzug für die sinkende Restlaufzeit.
- Kandidat 4: neue Schnittstelle; inhaltlich nahe an Kandidat 1 (beide fast nur Anleihen mit Bestnote).
- Kandidat 2 ergänzt Kandidat 1 um das Spread-Risiko schwächerer Staaten, mit derselben Methode und demselben Client.

### Ergebnis der Sichtung (01.12.2026)

**K.o. 2 bei Kandidat 3: Lesart B.** Das Kriterium soll einen reproduzierbaren Abruf ohne Login sichern. Eine committete Liste dauerhafter Adressen der Monatsdateien leistet das. Kandidat 3 erfüllt damit alle K.-o.-Kriterien und wird nach der Zusammensetzungsregel Zielreihe.

**Zusammensetzung (drei Tagesreihen):**

| Rolle | Reihe | Quelle |
|---|---|---|
| Zielreihe | Grüne Bundesanleihe 0 % 15.08.2030 (DE0001030708) | Bundesbank, Kurse und Renditen börsennotierter Bundeswertpapiere |
| Vergleich | Konventioneller Zwilling 0 % 15.08.2030 (DE0001102507) | wie oben |
| Referenz mit langer Historie | Bundesbank-Zinsstruktur für Bundeswertpapiere, Spot-Rate 5 Jahre (`BBSIS`, `ZST`), Nullkuponanleihe mit konstanter Restlaufzeit | Bundesbank SDMX Web Service |

**Warum die Referenz mit 11 statt einer mit 12 Punkten:** Die Bewertung ordnet die Kandidaten; die Zusammensetzungsregel verlangt für den dritten Platz nur eine Reihe mit Historie vor 2010. Die Bundesbank-Reihe hat denselben Emittenten und denselben Messzeitpunkt (Bundesbank-Referenzpreise um die Mittagszeit) wie das Zwillingspaar. Die Versatzprüfung hat gezeigt, dass Tagesrenditen der EZB-Kurve dagegen später am Tag gemessen werden und mit Bundesbank-Daten nicht direkt vergleichbar sind. Außerdem hat sie die längste Historie (ab 07.08.1997).

**Nicht gewählt:** EZB AAA 5J und EZB alle Emittenten 5J (beide 12 Punkte). Sie erfüllen alle Kriterien, passen aber im Messzeitpunkt nicht zum Paar.

**Offen für ADR-0010 und Folge-Issues:**
- Ab welchem Monat die XLSX-Dateien vorliegen; sonst PDF-Auslese für die ersten Monate.
- Ob die Zinsregression (#50) bei der EZB-Kurve bleibt oder auf die Bundesbank-Kurve wechselt.
- Rolle von CSEC und SHSS (#51) neben der grünen Prämie.

### Lokal zu prüfen

1. Prüfskript erneut ausführen, Abschnitt „Versatzprüfung“ unten eintragen (erledigt).
2. Kandidat 2: Quelle der Reihe im ECB Data Portal (erledigt; bei `SR_5Y` mit einem Klick bestätigen).
3. Kandidat 3: Zeitreihendatenbank und Listenseite (erledigt, siehe Befunde). Offen: ab welchem Monat XLSX-Dateien vorliegen.

### Ausgabe des Prüfskripts (01.12.2026)

```text
EZB YC AAA 5J
  Werte:   5684   06.09.2004 bis 27.11.2026
  Renditen:   5683   K.-o. 4 (>= 1000): erfüllt
  Größte Lücke: 6 Kalendertage; Lücken > 5 Tage: 1
  Zins: min -1.00 %, max 4.73 %
  Tagesrendite: Volatilität p. a. 3.26%, min -1.29%, max 1.57%

EZB YC alle Emittenten 5J
  Werte:   5684   06.09.2004 bis 27.11.2026
  Renditen:   5683   K.-o. 4 (>= 1000): erfüllt
  Größte Lücke: 6 Kalendertage; Lücken > 5 Tage: 1
  Zins: min -0.56 %, max 4.81 %
  Tagesrendite: Volatilität p. a. 3.47%, min -1.47%, max 1.75%

Bundesbank Zinsstruktur Bund 5J (Spot, ZST)
  Werte:   7442   07.08.1997 bis 30.11.2026
  Renditen:   7441   K.-o. 4 (>= 1000): erfüllt
  Größte Lücke: 6 Kalendertage; Lücken > 5 Tage: 9
  Zins: min -0.98 %, max 5.42 %
  Tagesrendite: Volatilität p. a. 3.81%, min -1.79%, max 1.76%

Bundesbank Bund 5J (Kuponrendite, ZAR)
  Werte:   7442   07.08.1997 bis 30.11.2026
  Renditen:   7441   K.-o. 4 (>= 1000): erfüllt
  Größte Lücke: 6 Kalendertage; Lücken > 5 Tage: 9
  Zins: min -0.97 %, max 5.40 %
  Tagesrendite: Volatilität p. a. 3.77%, min -1.74%, max 1.71%

Korrelation der Tagesrenditen (gemeinsame Tage: 5648)
                                             EZB YC AAA 5J  EZB YC alle Emittenten 5J  Bundesbank Zinsstruktur Bund 5J (Spot, ZST)  Bundesbank Bund 5J (Kuponrendite, ZAR)
EZB YC AAA 5J                                        1.000                      0.792                                        0.600                                   0.599
EZB YC alle Emittenten 5J                            0.792                      1.000                                        0.457                                   0.455
Bundesbank Zinsstruktur Bund 5J (Spot, ZST)          0.600                      0.457                                        1.000                                   0.993
Bundesbank Bund 5J (Kuponrendite, ZAR)               0.599                      0.455                                        0.993                                   1.000
```

```text
Versatzprüfung EZB YC AAA 5J gegen Bundesbank Zinsstruktur Bund 5J (Spot, ZST)
  EZB-Rendite gegen Bundesbank-Rendite vom Vortag: -0.009
  EZB-Rendite gegen Bundesbank-Rendite vom selben Tag: 0.600
  EZB-Rendite gegen Bundesbank-Rendite vom Folgetag: 0.363
  Wochenrenditen (Freitag): 0.868
```

Lesart: Ein Teil der EZB-Tagesrendite taucht erst am Folgetag in der Bundesbank-Reihe auf, keiner am Vortag. Die EZB-Kurve misst also später am Tag als die Bundesbank-Kurve (Mittagspreise). Über eine Woche gleicht sich das weitgehend aus (0,87). Der verbleibende Unterschied passt zu den verschiedenen Anleihekörben (Euroraum AAA gegenüber nur Bundeswertpapieren). Folge: Tagesrenditen der beiden Quellen sind nicht direkt vergleichbar; für den Backtest einer einzelnen Reihe spielt das keine Rolle.

## Bestand im Repo (Schritt 5, Stand main `1746d31`)

Durchsucht wurden alle getrackten Dateien sowie alle Issue-, PR- und Kommentartexte (Stand 01.12.2026). Kategorien wie in Regel 3.

### Code, Skripte, Tests

| Teil | Abhängigkeit | Vorschlag |
|---|---|---|
| `ishares.py`, `tests/test_ishares.py` | liest nur iShares-Exporte | entfernen, sobald die neuen Einleser stehen |
| `currency.py`, `tests/test_currency.py`, `series.EUR_USD`, `load_eur_usd`, Integrationstest `test_load_real_eur_usd` | Umrechnung USD → EUR nur für Global Infrastructure | entfernen; keine Reihe in USD mehr |
| `dataset.py`, `scripts/build_dataset.py`, `tests/test_dataset.py` | GRON, Infra, EUR-Umrechnung, `--ishares-stand` | auf die neuen Reihen umstellen |
| `scripts/baseline_report.py` | liest iShares-Exporte, rechnet um | auf die neuen Reihen umstellen; Ergebnis darf jetzt veröffentlicht werden |
| `scripts/baseline_beispiel.py`, `docs/beispiel/` | synthetisches Beispiel als Ersatz für echte Ergebnisse | durch den echten Report ersetzen; Beispiel entfernen |
| `monthly.py`, `baseline.py`, `report.py`, `validation.py` | allgemein; Docstrings und Beispiele nennen GRON, Infra, USD; `validation` hat Schwellen nach den iShares-Exporten | Docstrings anpassen, Schwellen an den neuen Reihen prüfen |
| `metrics.py`, `ecb_client.py`, `snapshot.py`, `synthetic.py` | unabhängig | bleiben; `series.ALL_SERIES` ohne EXR |
| neu | Bundesbank-SDMX (CSV mit Semikolon), Monatsdateien „Kurse und Renditen“ (XLSX) über Adressliste, Renditen einer Nullkuponanleihe mit konstanter Restlaufzeit | neue Module und Tests |

### Datenhaltung

- `.gitignore`, Pre-commit-Hook und CI-Prüfung bleiben: Rohdaten werden weiter nicht committet, sondern reproduzierbar abgerufen. Der Kommentar zur iShares-Lizenz wird angepasst.
- Die Adressliste der Bundesbank-Monatsdateien darf keine `.csv` sein (vom Hook gesperrt). Vorschlag: `.toml`.
- Veröffentlichbare Ergebnisse brauchen einen Ort außerhalb von `ergebnis/` (vom Hook gesperrt), z. B. `docs/ergebnisse/`.
- `daten/README.md` und `docs/datenbeschaffung.md`: iShares-Teil und EXR durch die Bundesbank-Quellen ersetzen.

### Dokumentation

| Teil | Vorschlag |
|---|---|
| ADR-0003 (Auswahl der Zeitreihen) | Status „ersetzt durch ADR-0010“, Inhalt bleibt als Historie |
| ADR-0005 (Monatsfrequenz und Reihenauswahl) | Reihenauswahl ersetzt durch ADR-0010; Monatsfrequenz der Regression je nach Entscheidung zu #50 |
| ADR-0006 (Zeitstempel) | allgemeine Kalenderregeln bleiben; Abschnitt zum iShares-Wachstumsblatt als historisch markieren |
| ADR-0007 (Berechnungswährung) | Status „gegenstandslos durch ADR-0010“ (keine Reihe in USD) |
| ADR-0008 (Datenstände) | bleibt; Beispiele mit GRON anpassen; ob Bundesbank-Reihen Snapshots brauchen, offen |
| ADR-0009 (Backtesting) | Methodik bleibt; Stichprobengrößen und Teststärke für die neuen Reihen neu berechnen (Ergänzung) |
| ADR-0001, ADR-0002 | Bezug auf ETFs als Stellvertreter: Verweis auf ADR-0010 |
| README, `pyproject.toml` (Beschreibung „Green-Bond- und Infrastruktur-ETFs“) | neu formulieren (#52, #93) |

### Abgeleitete Werte aus iShares-Daten (K2) im Repo

| Fundstelle | Inhalt |
|---|---|
| `docs/spike-zeitreihenauswahl/QUELLEN.md`, Z. 42 | Korrelation Index–Fonds, Abstand Fonds zu Index (nutzt Indexwerte) |
| `QUELLEN.md`, Z. 48 | Korrelation der Monatsrenditen Infra–GRON |
| `QUELLEN.md`, Z. 77–87 | Korrelationen bei Datumsversatz |
| `QUELLEN.md`, Z. 123 | Effekt der Füllzeilen auf die Standardabweichung |
| ADR-0003, Z. 122 | Korrelation Index–Fonds |
| ADR-0006, Z. 124–131, 164, 193 | Korrelationen bei Datumsversatz, Effekt der Füllzeilen |
| Issue #11 und PR #76 | Unterschied einfache gegenüber Log-Renditen je Reihe |

Strukturangaben (K1) wie Anzahl der Werte, Zeiträume und Lückenanteile stehen zusätzlich in ADR-0003, ADR-0005, ADR-0006, ADR-0009, `datenbeschaffung.md` und PR-Texten; sie sind nach Regel 3 erlaubt. Kommentare enthalten nur Laufzeiten (#8), keine Ergebnisse.

Vorschlag: K2-Werte ohne Zahlen umformulieren (z. B. „höchste Korrelation bei gleichem Datum“). In Issue #11 und PR #76 den Wert aus dem Text nehmen. Die Git-Historie enthält die Werte weiter; ob das Repo mit bereinigter Historie oder als neues Repo öffentlich wird, entscheidet #54.

### Offene Issues mit Bezug auf GRON oder Global Infrastructure

#13, #49, #50, #51, #52, #54, #94 und #95 nennen GRON, Infra, iShares oder deren Stichprobengrößen. #93 ist betroffen, weil das synthetische Beispiel entfällt. Alle werden nach ADR-0010 angepasst.

## Ablauf

1. Entscheidungsregeln committen (erledigt)
2. Originaltexte lesen und Fundstellen notieren (erledigt, siehe oben)
3. Zwischenergebnis und Auswahlkriterien für Ersatzreihen committen (erledigt)
4. Kandidaten sichten: Lizenz, Abruf, Frequenz, Länge; Abrufe lokal prüfen (erledigt, siehe Ergebnis der Sichtung)
5. Bestand im Repo prüfen: iShares-Code, abgeleitete Werte in Doku, Issues und PR-Texten (erledigt, siehe Bestand im Repo)
6. Ergebnis in ADR-0010, Folgeänderungen und neue Issues (erledigt: [ADR-0010](../adr/0010-oeffentliche-datenquellen.md))
