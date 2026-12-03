# Spike: EZB-Klimaindikatoren als mögliche Umweltfaktoren

- **Issue:** #5
- **Datum:** 2026-11-15
- **Zeitaufwand:** 4 Stunden
- **Abruf der Daten:** 2026-11-15 (ECB Data Portal, CSV-Export)
- **Status:** abgeschlossen

## Fragestellung

Welche EZB-Indikatoren eignen sich als Umweltfaktoren für M3, also als Erklärungsgrößen neben den ETF-Risikokennzahlen? Bewertet werden Frequenz, Zeitraum, Zugang und Nutzbarkeit als Zeitreihe.

## Ergebnis auf einen Blick

| Quelle | Zeitreihe? | Frequenz | Zeitraum | Beobachtungen | Zugang | Urteil für M3 |
|---|---|---|---|---|---|---|
| CSEC (Green Bonds nichtfinanzieller Unternehmen, Bestand) | Ja | monatlich | 2020-12 bis 2026-10 | 71 | Data Portal, SDMX-API | Kontext |
| SHSS (grüne Schuldtitel im Besitz von Investmentfonds) | Ja | quartalsweise | 2021-Q1 bis 2026-Q2 | 22 | Data Portal, SDMX-API | Kontext |
| Emissions-Indikatoren | Ja, aber kurz | jährlich | 2018–2024 | höchstens 7 je Reihe | CSV-Download | ergänzende Querschnittsanalyse |
| Emissions-Zerlegung | Ja, aber kurz | jährlich | 2018–2024 | höchstens 7 je Reihe | CSV-Download | nur Hintergrund |
| Physical Risk (Scores, Expected Loss) | Nein | Stichtag | 12/2024, mehrere Szenarien | 1 Zeitpunkt | CSV-Download | nicht verwendbar als Zeitreihe |

Kein Indikator liefert eine Reihe, die lang und dicht genug ist, um in einem täglichen Risikomodell als Einflussgröße geschätzt zu werden. In v0.1 werden sie nicht benötigt, danach dienen sie als Kontextgrößen (Issue #51)

## Quellen im Detail

### 1. CSEC: Green Bonds nichtfinanzieller Unternehmen

- **Schlüssel Gesamtbestand:** `CSEC.M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX`
- **Schlüssel Bestand mit Second Party Opinion (SPO):** `CSEC.M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_SX`
- **Abgrenzung:** Euroraum (U2), nichtfinanzielle Unternehmen (S11), ausstehende Bestände, Schuldverschreibungen, alle Laufzeiten, Face Value (`F`), Einheit Millionen.
- **Beobachtungen:** beide Reihen haben 71 Monatswerte von 2020-12 bis 2026-10, ohne Lücken und ohne doppelte Perioden. Die Dimensionen stimmen bis auf `CUST_BREAKDOWN` überein.
- **Revisionen:** laut Data Portal am 15.11.2026: 2022-12 und 2026-10 sind als vorläufig (`P`) markiert und können sich noch ändern. Nachtrag 28.11.2026: 2026-10 ist inzwischen mit `A` gekennzeichnet; der frühere Status lässt sich über die API nicht abrufen. Umgang mit Revisionen: [ADR-0008](../adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md).
- **Auswertung SPO-Anteil** (SPO-Bestand geteilt durch Gesamtbestand): 90,65 % im März 2021, 93,86 % im Oktober 2026, Minimum 89,78 % (2022-07), Maximum 94,96 % (2026-05), Mittelwert 92,65 %.
- **Bestandswachstum:** der Gesamtbestand wächst vom Anfang bis zum Ende des Zeitraums auf das, ab 2021-03: 3,6-Fache, ab 2020-12: 4,1-Fache.
- **Hinweis zur Bewertung:** die Variante mit Nominal Value (`N`) liefert andere Werte (SPO-Anteil im März 2021 etwa 90,96 %). Für die Auswertung wurde durchgehend Face Value verwendet.
- **Einschränkung:** die Reihen zeigen ausstehende Bestände. Aussagen über Neuemissionen sind nicht möglich.

### 2. SHSS: grüne Schuldtitel im Besitz von Investmentfonds

- **Schlüssel:** `SHSS.Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX`
- **Inhalt:** von Nicht-Geldmarkt-Investmentfonds (S124) gehaltene grüne Schuldtitel, Emittent weltweit, Face Value, Einheit Millionen.
- **Beobachtungen:** 22 Quartale von 2021-Q1 bis 2026-Q2. Das letzte Quartal ist vorläufig.
- **Relevanz:** die Reihe zeigt, wie stark Investmentfonds in grüne Anleihen investiert sind. Das ist der Markt, in dem Green-Bond-ETFs liegen. Mit 22 Quartalen ist sie für eine Schätzung zu kurz.

### 3. Emissions-Indikatoren (Veröffentlichung Nov 2025)

- **Inhalt:** finanzierte Emissionen, Kohlenstoffintensität, gewichtete durchschnittliche Kohlenstoffintensität und Carbon Footprint der Portfolios von Banken (S122), Investmentfonds (S124) und Versicherern/Pensionsfonds (S128-S129), getrennt nach Land, Wirtschaftszweig, Instrument, Scope 1/2 und Konsolidierungsebene.
- **Umfang:** 3.136 Zeilen, Referenzjahre 2018 bis 2024. 348 Reihen haben 7 Jahreswerte, 116 haben 6, 4 haben 1.
- **Zugang:** CSV-Download auf der EZB-Website, kein dokumentierter, stabiler API-Zugang. Für die Pipeline müsste die Datei manuell geholt und versioniert referenziert werden.
- **Grenzen:** die Daten beschreiben Portfolios der Kreditgeber, nicht einzelne ETFs. Mit höchstens 7 Jahreswerten ist keine Verknüpfung mit täglichen Renditen und keine Schätzung möglich. Der Datensatz ist als analytisch gekennzeichnet.

### 4. Emissions-Zerlegung

- **Inhalt:** Zerlegung der Indikatoren in Komponenten (Emissionen, Umsatz, Inflation, Wechselkurs, EVIC u. a.). 27.695 Zeilen, Referenzjahre 2018–2024, nur balancierte Stichprobe.
- **Urteil:** erklärt, warum sich Indikatoren verändern. Für das Risikomodell kein eigener Beitrag.

### 5. Physical Risk (Scores und Expected Loss)

- **Inhalt:** physische Klimarisiken (Überschwemmung, Waldbrand, Wind, Wasserstress u. a.) als Anteil am Portfolio der Kreditgeber. Laut Beschreibungsdatei 41 Gefahrentypen, darunter historische Werte und Szenarien (RCP 4.5/8.5, SSP).
- **Umfang:** Scores 1.435 Zeilen, Expected Loss 609 Zeilen. Alle Zeilen haben denselben Stichtag, 12/2024.
- **Urteil:** keine Zeitreihe. Die Zeitdimension besteht aus Szenarien, nicht aus Beobachtungen. Für die ETF-Risikomodelle nicht verwendbar.

## Entscheidung

1. Für **v0.1** werden keine EZB-Klimaindikatoren benötigt. Die Risikomodelle laufen allein auf ETF-Kursdaten.
2. Für **M3** werden CSEC und SHSS als Kontextgrößen vorgesehen. Sie zeigen das Marktwachstum und den Anteil der Fonds am Markt. Vorgesehen ist eine deskriptive Gegenüberstellung mit den Risikokennzahlen, keine Schätzung eines Wirkungszusammenhangs.
3. Der SPO-Anteil ist über den gesamten Zeitraum fast konstant (89,8 bis 95,0 %) und taugt nicht als erklärende Größe.
4. Die Emissions-Indikatoren sind höchstens eine ergänzende Querschnittsbetrachtung. Physical Risk wird nicht verwendet.
5. **Greenium:** Gestrichen, siehe ADR-0003 (Rückfallregel 4)

## Offene Punkte

- Erledigt am 19.11.2026: Der Abruf per SDMX-API ist für CSEC und SHSS getestet (`scripts/fetch_demo.py`, Dataflow und Key ohne Präfix). Gesamtbestand und SPO-Bestand liefern je 71 Monatswerte von 2020-12 bis 2026-10, SHSS 22 Quartale von 2021-Q1 bis 2026-Q2. Der Status der Beobachtungen (`OBS_STATUS`) ist damit nicht geprüft, weil der Client ihn nicht zurückgibt.
- Vorläufige Werte (Stand 15.11.2026: 2022-12 und 2026-10 bei CSEC, 2026-Q2 bei SHSS) können revidiert werden. Den Umgang damit regelt [ADR-0008](../adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md).

## Quellen

- ECB Data Portal, Datensatz CSEC (Securities issues statistics), abgerufen am 2026-11-15
- ECB Data Portal, Datensatz SHSS (Securities holdings statistics), abgerufen am 2026-11-15
- EZB-Klimaindikatoren: Dateien zu Emissionen, Zerlegung und Physical Risk samt Metadaten, Veröffentlichung Nov 2025, als CSV heruntergeladen am 2026-11-15
