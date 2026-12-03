# Quellenklärung (Stand 16.11.2026, aktualisiert am 19.11.2026 (Rolle von CSEC, API-Test))

> Geändert am 03.12.2026 (Issue #103): Werte, die aus iShares-Daten berechnet oder von der Fondsseite übernommen wurden, stehen hier nur noch ohne Zahlen (ADR-0010). Anzahlen, Zeiträume und Lücken bleiben.

Status je Eintrag: **belegt** = in einer Quelle gefunden oder im Prüflauf geladen, **offen** = muss im Spike geprüft werden. Keine Serienschlüssel erfunden: wo kein Key belegt ist, steht "offen".

## 1. Zinsfaktor (ECB)
**Status: gut geklärt.**
- ECB-Zinsstrukturkurve, Datensatz `YC`, Euro-Raum, Svensson-Modell, täglich (Arbeitstage).
- Beispiel-Keys (belegt auf data.ecb.europa.eu):
  - `YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y` (10 Jahre Spot, AAA-Staatsanleihen)
  - `YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y`, `...SR_2Y`, `...SR_1Y`, `...SR_3M`
  - `YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SRS_10Y_3M` (Spread 10 Jahre minus 3 Monate)
- Variante `G_N_C` = Staatsanleihen aller Emittenten und aller Ratings (Metadaten der EZB-API, Prüflauf 16.11.2026), `G_N_A` = nur AAA. Beide laden fehlerfrei. Entscheidung (ADR-0003): `G_N_A`.
- Abruf: `https://data-api.ecb.europa.eu/service/data/YC/<key ohne Präfix>?format=csvdata`, also `.../YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y`. Das Dataset-Präfix `YC.` aus der Portalanzeige darf nicht doppelt in der URL stehen (sonst HTTP 400). `sichtung.py` entfernt es selbst.
- Gemessen (16.11.2026): 5.673 Tageswerte seit 04.09.2004, Lückenanteil 2,0 %, keine 12-Monats-Fenster ohne Variation.
- Entschieden (ADR-0003, Rückfallregel 5): Laufzeit 5 Jahre. Die optionsbereinigte Duration von GRON laut Fondsseite (Stand 12.11.2026) lag der 5-Jahres-Laufzeit am nächsten. Das ist die Grundlage für die Zinssensitivität (#50).
- Wichtig: Ein stufiger Leitzins wäre für Sensitivität ungeeignet (lange Fenster ohne Variation). Marktzinsen aus `YC` variieren täglich.

## 2. Kontextgrößen: ECB-Klimaindikatoren
**Status: Keys für CSEC und SHSS belegt und per API abgerufen**
- Belegt: Die Indikatoren zu nachhaltigen Schuldverschreibungen (Emissionen und Bestände, grün/sozial/nachhaltig/nachhaltigkeitsgebunden) liegen im ECB Data Portal in den Datensätzen **CSEC** (Emissionen, abgeleitet aus CSDB und aussthende Bestände) und **SHSS** (Bestände bei Investmentfonds).
- Belegt: CSEC-Schlüssel haben 19 Dimensionen, Frequenz monatlich, nicht saisonbereinigt. Grün ist als eigene Kategorie enthalten, ebenso Varianten mit Second-Party-Opinion.
- Belegt: Neue Aggregate nach Laufzeit, Währung und Zinsart seit November 2025, zusätzliche Reihen seit September 2024. Daraus folgt: Teile der Historie sind kurz oder neu.
  - Gewählt als Kontextgrößen (API-Abruf am 19.11.2026, Dataflow `CSEC`, Key ohne Präfix):
  - Gesamtbestand `M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX`: 71 Monate, 2020-12 bis 2026-10, nichtfinanzielle Unternehmen (S11), ausstehende Bestände, Mio. EUR, Face Value (laut Klimaindikator-Spike).
  - SPO-Bestand `...G_SX`: gleicher Zeitraum und gleiche Länge. Der Anteil am Gesamtbestand ist fast konstant (89,8 bis 95,0 %), daher nicht als eigene Größe verwendet.
  - SHSS `SHSS/Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX`: Bestände grüner Schuldtitel bei Investmentfonds (S124), 22 Quartale, 2021-Q1 bis 2026-Q2, das letzte Quartal laut Spike vorläufig.
- Geprüft, nicht gewählt (Prüflauf 16.11.2026, je 71 Werte, 2020-12 bis 2026-10): Nettoemissionen `CSEC.M.N.U2.W0.S1.S1.N.L.F.F3.T._Z.EUR._T.F.V.N.G_XX` und Bruttoemissionen `CSEC.M.N.U2.W0.S1.S1.N.LI.F.F3.T._Z.EUR._T.F.V.N.G_XX` der gesamten Volkswirtschaft (S1), Mio. EUR, Euroraum mit wechselnder Zusammensetzung. Netto und Brutto verlaufen fast identisch. Bewertungsart nicht geprüft. Der Oktober-Wert hat Status P.
- Nicht vorhanden: Ein Outstanding-amounts-Datensatz für grüne Schuldverschreibungen (im Data Portal gesucht).
- Offen:
  - Revisionen: Vergleich beim zweiten Lauf (Snapshot vom 16.11.2026 liegt vor) (Issue #43)
  - Physische Risiken und finanzierte Emissionen: Frequenz laut Seite nicht belegt, vermutlich jährlich/halbjährlich und damit für Zeitreihenanalyse zu grob. Nur prüfen, nicht annehmen.


## 3. Zielreihe (Green-Bond-/Infrastruktur-Rendite)
**Status: Kandidaten gesichtet und geladen, Auswahl getroffen (ADR-0003): GRON Gesamtertrag als Zielreihe, iShares Global Infrastructure (USD) als Erweiterung. Lizenz sinngemäß bekannt, Originaltext noch zu prüfen.**

Beide iShares-Exporte (Fonds-Detailseite, Excel-Datei mit den Blättern "Historical NAVs" und "Growth of Hypothetical 10,000") liefern Fonds und Vergleichsindex auf Basis 10.000. Die Daten liegen nur lokal in `daten/` (per `.gitignore` und Hook vom Repo ausgeschlossen).

| Kandidat | Was gemessen ist (Prüflauf 16.11.2026) | Offen |
|---|---|---|
| iShares € Green Bond UCITS ETF (GRON), Gesamtertrag | täglich seit 25.03.2021, 1.456 Werte, Lückenanteil 1,0 %, EUR, Ertrag reinvestiert | Originaltext der Lizenz prüfen |
| Index Bloomberg MSCI Euro Green Bond SRI incl. Nuclear Power (selber Export) | wie Gesamtertrag; Monatsrenditen von Index und Fonds verlaufen nahezu gleich, der Fonds weicht nur wenig vom Index ab | Lizenz Bloomberg/MSCI im Originaltext prüfen |
| GRON NAV (ausschüttende Klasse) | 1.427 Werte, auf 2 Nachkommastellen, ohne Ausschüttungen | voraussichtlich verworfen |
| iShares € Green Bond UCITS ETF (CBUP) | Listing 05.08.2022, gleicher Index | zu kurz für Prognosen |
| iShares Green Bond Index Fund (IE), Index BBG MSCI Global Green Bond (EUR) | Auflegung 16.03.2017 | NAV-Historie nicht geladen; gehedgt und global, kein reiner Euro-Raum |
| Bloomberg MSCI Global Green Bond Index (Index selbst) | Historie nicht belegt | Download vermutlich nur mit Zugang |
| S&P Green Bond Index | Cbonds zeigt "Daten nicht zum Download" | praktisch nicht frei verfügbar |
| Infrastruktur: iShares Global Infrastructure UCITS ETF (USD, Dist), ISIN IE00B1FZS467, und FTSE Global Core Infrastructure Index (USD) | täglich seit 20.10.2006, 5.222 Werte, Lückenanteil 0,2 %, keine 12-Monats-Fenster ohne Variation; 68 Monate Überlappung mit GRON; Monatsrenditen nur mäßig mit GRON korreliert | USD statt EUR (Umrechnung mit EZB-Referenzkurs oder Vermerk); Aktien statt Anleihen; Lizenz wie GRON |
| BNP Paribas Easy ECPI Global ESG Infrastructure (EUR, IE000FF2EBQ8) | Download liefert nur Bestände zu einem Stichtag (11.11.2026) | keine Zeitreihe; ausgeschieden |

Einschätzung: Für Green Bonds trägt die GRON-Gesamtertragsreihe (oder der Index, praktisch dieselbe Information). Für "Infrastruktur" gibt es mit dem iShares-Fonds eine freie Reihe, aber in USD. Der Erweiterungsvorschlag dazu steht in der Spike-Dokumentation.

Lizenz (Stand 16.11.2026, Originaltext noch zu prüfen): Eigene, nicht-kommerzielle Analyse ist erlaubt; Weitergabe, Vervielfältigung und abgeleitete Werke sind untersagt. Daher keine Daten und keine abgeleiteten Reihen im Repo.

### 3a. iShares-Fondsdaten (Wachstumsblatt und NAV-Blatt)

**Quelle:** Offizielle iShares-Fondsexporte im Excel-Format  
**Betroffene Fonds:** GRON und Global Infrastructure  
**Verarbeitung:** `ishares.py`  
**Validierung:** Issue #42

#### Herkunft und Aufbau der Daten

Die historischen Fondsdaten werden aus den offiziellen iShares-Exportdateien bezogen. Diese enthalten insbesondere zwei relevante Tabellenblätter:

- **Wachstumsblatt:** Enthält die historische Entwicklung des Fonds auf Basis des ausgewiesenen Wachstumswerts.
- **NAV-Blatt:** Enthält die historischen Nettoinventarwerte (NAV bzw. NIW) des Fonds mit den zugehörigen Bewertungsdaten.

Das Wachstumsblatt bildet die Grundlage für die historische Gesamtrendite. Der NAV wird ergänzend zur Überprüfung der Datumszuordnung und zur Identifikation künstlicher Füllzeilen verwendet.

Der Hinweistext im iShares-Export bestätigt die Darstellung auf NIW-Basis und die mögliche Berücksichtigung reinvestierter Bruttoerträge in Fondswährung.

#### Datumssemantik

Das Datum im Wachstumsblatt entspricht dem Bewertungsdatum des Fonds. Diese Zuordnung wurde anhand der Tagesrenditen aus dem Wachstumsblatt und den NAV-Renditen überprüft.

Dazu wurden die Logrenditen beider Datenreihen auf gemeinsamen Handelstagen verglichen, bei identischem Datum und mit einem Tag Versatz in beide Richtungen.

Die höchste Korrelation ergibt sich bei beiden Fonds jeweils bei identischem Datum; bei einem Tag Versatz ist kein Zusammenhang erkennbar. Daher wird keine zeitliche Verschiebung zwischen Wachstumsblatt und NAV-Blatt vorgenommen.

Die niedrigere Korrelation bei GRON ist plausibel durch die Rundung der NAV-Werte auf zwei Nachkommastellen und durch Ausschüttungstage erklärbar. An Ausschüttungstagen kann der NAV sinken, obwohl der Gesamtertrag die Ausschüttung berücksichtigt.

#### Behandlung der Daten beim Einlesen

Die Verarbeitung in `ishares.py` berücksichtigt die Besonderheiten der iShares-Exporte:

1. **Platzhalter vor der Fondsauflegung:** Zeilen vor dem ersten im NAV-Blatt enthaltenen Datum werden entfernt. Diese Zeilen enthalten Platzhalterwerte von 10.000 und stellen keine tatsächlichen Fondswerte dar.

2. **Künstliche Füllzeilen:** Eine Zeile wird entfernt, wenn beide folgenden Bedingungen erfüllt sind:
   - Das Datum der Zeile kommt nicht im NAV-Blatt vor.
   - Der Wachstumswert entspricht dem Wert der unmittelbar vorhergehenden Zeile.

   Durch diese kombinierte Prüfung werden künstliche Nullrenditen entfernt, ohne tatsächliche unveränderte Fondswerte an regulären Bewertungstagen zu löschen.

3. **Zeilen mit ausschließlich Indexwerten:** Zeilen ohne Datum und ohne Fondswert werden übersprungen. Sie enthalten lediglich einen Indexwert und sind für die Fondspreiszeitreihe nicht relevant.

4. **Fehlende Wachstumswerte:** Bewertungstage, für die im Wachstumsblatt kein Fondswert vorhanden ist, bleiben als fehlende Werte bestehen. Es erfolgt keine künstliche Interpolation oder Fortschreibung. Die entsprechende Validierung erfolgt über Issue #9.

Die Filterung verhindert, dass künstliche Nullrenditen in die Zeitreihe eingehen und dadurch die gemessene Volatilität systematisch unterschätzt wird.

#### Ergebnisse der Datenprüfung (Issue #42)

Die Einleseregel wurde anhand der iShares-Exporte für GRON und Global Infrastructure überprüft.

| Kennzahl | GRON | Global Infrastructure |
|---|---:|---:|
| Zeilen mit Datum im Wachstumsblatt | 1.458 | 5.222 |
| Platzhalter vor Auflegung | 2 | 0 |
| Entfernte Füllzeilen | 37 | 100 |
| Zeilen ohne NAV-Datum, aber mit neuem Wert | 0 | 2 |
| Übersprungene Zeilen nur mit Indexwert | 10 | 9 |
| Verbleibende Werte nach Einleseregel | **1.419** | **5.122** |
| Datenzeitraum | 25.03.2021–12.11.2026 | 20.10.2006–12.11.2026 |

Bei GRON verbleiben sieben Bewertungstage ohne Wachstumswert, bei Global Infrastructure neun. Diese Lücken werden nicht künstlich geschlossen.

Die Verwendung sämtlicher Füllzeilen würde die Standardabweichung der Tagesrenditen bei beiden Fonds spürbar reduzieren (Werte nicht veröffentlicht, ADR-0010). Die Entfernung der Füllzeilen ist daher für eine unverfälschte Risikomessung relevant.

#### Einschränkungen und bekannte Besonderheiten

- Die Erkennung der Platzhalter setzt voraus, dass das NAV-Blatt bis zur Fondsauflegung zurückreicht. Als Plausibilitätsprüfung wird erwartet, dass der erste Wert ab Auflegung 10.000 beträgt. Diese Prüfung erkennt allerdings nicht jede mögliche Kürzung der Datenhistorie.
- Zeilen ohne NAV-Datum, aber mit einem neuen Wachstumswert werden beibehalten. Ob diese Werte tatsächlich reguläre Fondsbewertungen darstellen, lässt sich anhand der vorliegenden Daten nicht abschließend feststellen. Dies betrifft zwei Zeilen von Global Infrastructure (20.09. und 23.09.2013).
- Es werden ausschließlich deutschsprachige iShares-Exporte unterstützt. Andere Sprachversionen führen zu einem Fehler, statt möglicherweise unbemerkt unvollständige Daten zu erzeugen.
- Bei GRON beträgt der Wachstumswert am 26.03.2021 weiterhin 10.000, obwohl sich der NAV bereits geändert hat. Dadurch entsteht für diesen Tag eine Nullrendite. Dieser Sachverhalt bleibt bestehen und wird über Issue #9 gemeldet.

Die beschriebenen Einleseregeln und Ergebnisse beziehen sich auf die im Rahmen von Issue #42 untersuchten iShares-Exporte. Änderungen am Exportformat oder an der Tabellenstruktur müssen vor einer weiteren Verwendung überprüft werden.

**Weiterführende Dokumentation:** ADR-0006 (Datumssemantik und Behandlung künstlicher Füllzeilen), Issue #42 und Issue #9.

## 4. Greenium
**Status: wahrscheinlich nicht frei reproduzierbar.**
- Belegt: Die ECB-Studie (Pietsch/Salakhova, Working Paper 2728) schätzt das Greenium aus gepaarten grünen und konventionellen Anleihen desselben Emittenten, mit Spreads auf Basis von Bloomberg-Daten. Eine neuere Banque-de-France-Studie (DT 1010) nutzt zusätzlich ECB-Wertpapierbestandsstatistiken und Bloomberg und deckt 2016-2023 ab. Beide beruhen auf Daten, die nicht frei zugänglich sind.
- Belegt: Die Höhe des Greeniums ist umstritten und emittenten-, laufzeit- und zeitabhängig (Ardea: im Mittel gering, bei Bunds einige bp, nicht stabil).
- Konsequenz für den Spike, drei Optionen bewerten:
  1. **Streichen** und Umweltfaktor allein über CSEC/SHSS abbilden (ehrlich und machbar). **Gewählt**
  2. **Proxy** bauen: Rendite grüner Bund gegen konventionelle Bundesanleihe gleicher Laufzeit. Erfordert Einzelanleihe-Kurse, frei kaum verfügbar.
  3. **Literaturwert** als Konstante oder Szenarioparameter verwenden (kein Zeitreihenfaktor mehr).
- Im Projekt-Memo steht Greenium als Teil von "Umweltfaktoren". 
-  Entscheidung ist gefallen, “Umweltfaktoren” sind jetzt         Kontextgrößen (CSEC, SHSS), Greenium entfällt

## 5. Weitere Optionen (nur bei Bedarf)
- Zusätzliche ECB-Marktreihen (Wechselkurs `EXR`, Anleihe- und Aktienindizes) als Kontrollfaktoren. Nur aufnehmen, wenn die Kernreihen stehen.

## Technische Randbedingungen
- ECB-API: `https://data-api.ecb.europa.eu/service/data/<Dataflow>/<Key>`, Parameter `startPeriod`, `endPeriod`, `format=csvdata`. Wildcards per leerem Segment, Alternativen per `+`. Dataflows: `/service/dataflow`.
- Alle Abrufe und Messungen laufen lokal mit `sichtung.py`; Ergebnisse landen in `ergebnis/` und `snapshots/` (beide nicht im Repo).
- API-Werte können zwischen Abrufen abweichen (Revisionen); der letzte CSEC-Wert ist vorläufig. Pro Reihe Abrufdatum speichern (macht `sichtung.py` im Ordner `snapshots/`).

## Quellen
- ECB: Indicators on sustainable finance, https://www.ecb.europa.eu/stats/ecb_statistics/sustainability-indicators/data/html/ecb.climate_indicators_sustainable_finance.en.html
- ECB Data Portal, CSEC-Beschreibung, https://data.ecb.europa.eu/data/concepts/asset-price-linked-variable-rate-debt-securities-issued-by-financial-corporations-other-than-banks-pension-funds-insurers/data-information
- ECB Data Portal API-Hilfe, https://data.ecb.europa.eu/help/api/data
- ECB Data Portal, Zinsstrukturkurve, z.B. https://data.ecb.europa.eu/data/datasets/YC/YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y
- ECB Working Paper 2728 (Greenium), https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2728~7baba8097e.en.pdf
- Banque de France DT 1010 (Greenium-Dynamik), https://www.banque-france.fr/en/publications-and-statistics/publications/pricing-green-bonds-greenium-dynamics-and-role-retail-investors
- iShares € Green Bond UCITS ETF (GRON), https://www.ishares.com/uk/individual/en/products/316502
- iShares Green Bond Index Fund (IE), https://www.ishares.com/uk/individual/en/products/316313/ishares-green-bond-index-fund-ie
- Bloomberg MSCI Global Green Bond Index, https://www.bloomberg.com/professional/products/indices/quote/GBGLTRUU:IND
- Cbonds S&P Green Bond Index, https://cbonds.com/indexes/100122/
