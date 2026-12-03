# ADR-0007: Berechnungswährung und Behandlung des Wechselkursrisikos

- **Status:** gegenstandslos durch ADR-0010
- **Datum:** 2026-11-27
- **Bezug:** Issue #39
- **Geändert:** 2026-12-01 (Status, ADR-0010)
- **Hinweis:** Nach ADR-0010 verwendet das Projekt keine Reihe in USD mehr; eine Währungsumrechnung entfällt. Der Inhalt bleibt als Historie unverändert.
- **Konkretisiert:** ADR-0005 (Konsequenzen, Währung), ADR-0006 (Umrechnungskonvention)

## Kontext

ADR-0005 legt GRON als Zielreihe in EUR und den Infrastruktur-ETF als Erweiterung in USD fest. Paarvergleiche sind ausgeschlossen. Die monatliche Zinsregression verwendet ausschließlich GRON.

Die Währungsfrage betrifft daher ausschließlich die täglichen Risikokennzahlen und Backtests der Infrastrukturreihe. Für diese Auswertungen muss eine einheitliche Berechnungswährung festgelegt werden.

Beim iShares Global Infrastructure UCITS ETF (ISIN IE00B1FZS467) sind drei Währungsbegriffe zu unterscheiden:

- **Fondswährung:** Die Basiswährung des Fonds und seiner Anteilsklasse ist USD. Der Nettoinventarwert (NAV) wird in USD ausgewiesen. Diese Währung beschreibt die Rechnungs- und Berichtswährung des Fonds, nicht unmittelbar das tatsächliche Währungsrisiko seiner Anlagen.
- **Handelswährung:** Die Fondsanteile werden an verschiedenen Börsen in unterschiedlichen Währungen gehandelt, unter anderem in EUR an Euronext Amsterdam sowie in GBP und USD an der London Stock Exchange. Die Handelswährung bestimmt die Abrechnungswährung beim Kauf und Verkauf, verändert aber nicht das wirtschaftliche Währungsrisiko des Fonds.
- **Tatsächliches Währungsrisiko:** Dieses ergibt sich aus den Währungen und wirtschaftlichen Exponierungen der im Fonds gehaltenen Unternehmen und Anlagen. Das globale Infrastrukturportfolio umfasst unter anderem Versorger, Industrie- und Energieunternehmen. Die Fondswährung USD ist daher kein geeigneter Ersatz für die Betrachtung der tatsächlichen Währungsexponierungen.

Ein Euro-Anleger trägt das Wechselkursrisiko der zugrunde liegenden Anlagen auch dann, wenn er die Fondsanteile in EUR kauft. Umgekehrt bedeutet eine Anlage in europäische Unternehmen nicht automatisch, dass deren Währungsexponierung durch die Fondswährung USD bestimmt wird.

Der in USD ausgewiesene NAV enthält bereits die Bewertung der zugrunde liegenden Anlagen in USD. Seine Umrechnung in EUR ergibt deshalb den entsprechenden EUR-Wert des Fondsanteils. Eine zusätzliche Einzelumrechnung der Fondsbestände wäre eine Doppelumrechnung.

ADR-0006 legt bereits fest, dass eine Umrechnung nur an Tagen erfolgt, an denen sowohl ein Fondswert als auch ein Wechselkurs für dasselbe Datum vorliegen. Fehlende Werte werden weder fortgeschrieben noch interpoliert. Offen sind die Berechnungswährung, die Wechselkursquelle und die konkrete Umrechnungskonvention.

## Entscheidung

### E1: Berechnungswährung EUR

Die täglichen Risikokennzahlen und Backtests der Infrastrukturreihe werden in EUR berechnet.

Damit wird die Perspektive eines Euro-Anlegers zugrunde gelegt. Außerdem entspricht die Berechnungswährung derjenigen der GRON-Zielreihe und ermöglicht eine einheitliche Währungsbasis innerhalb des Projekts.

Die USD-Fondswährung wird nicht als Berechnungswährung verwendet. Zusätzliche USD-Kennzahlen werden im Report nicht ausgewiesen.

### E2: Wechselkursrisiko bleibt Bestandteil des Risikos

Das Wechselkursrisiko wird nicht herausgerechnet und nicht rechnerisch abgesichert.

Die verwendete Datenreihe entspricht der ungesicherten USD-Anteilsklasse des Fonds. Eine EUR-gesicherte Anteilsklasse dieses Fonds ist nicht belegt.

Das Wechselkursrisiko wird daher als Bestandteil des gesamten Infrastrukturrisikos behandelt. Es kann die gemessene Volatilität und die Drawdowns sowohl erhöhen als auch reduzieren. Die lokale Auswertung zeigt, dass sich auch die Richtung des Wechselkurseinflusses auf den Drawdown je nach betrachtetem Zeitraum unterscheidet.

Eine synthetische Absicherung wird nicht simuliert. Sie würde zusätzliche Annahmen zu Zinsdifferenzen und Absicherungskosten erfordern und den Umfang der Analyse erweitern.

### E3: Wechselkursquelle EZB

Als Wechselkursquelle wird der tägliche EZB-Referenzkurs aus dem Datensatz EXR verwendet:

- Datensatz: `EXR`
- Schlüssel: `D.USD.EUR.SP00.A`
- Notierung: USD je 1 EUR
- Kursart: Referenzkurs, Durchschnitt

Der Kurs gibt an, wie viele US-Dollar einem Euro entsprechen.

Für die Umrechnung eines USD-Fondswerts in EUR wird daher durch den Wechselkurs dividiert:

$$
NAV_{EUR,t} = \frac{NAV_{USD,t}}{K_t}
$$

Beispiel: Bei einem Kurs von 1,10 USD je EUR entsprechen 110 USD einem Wert von 100 EUR.

Die EZB-Referenzkurse werden an Arbeitstagen außer TARGET-Schließtagen festgestellt. Die Kursfeststellung erfolgt gegen 14:10 MEZ, die Veröffentlichung gegen 16:00 MEZ.

Die Kurse werden über den vorhandenen EZB-Client bezogen:

`fetch("EXR", "D.USD.EUR.SP00.A", start=...)`

### E4: Umrechnung vor der Renditeberechnung

Die USD-Fondswerte werden zunächst in EUR umgerechnet. Erst anschließend werden Renditen und Risikokennzahlen berechnet.

Es gilt die Konvention aus ADR-0006:

- Fondswert und Wechselkurs müssen am selben Datum vorliegen.
- Verwendet wird ausschließlich die Schnittmenge der verfügbaren Bewertungstage.
- Fehlende Wechselkurse werden nicht fortgeschrieben.
- Es erfolgt keine Interpolation.
- Für Tage ohne Wechselkurs wird kein EUR-Fondswert berechnet.

Die Umrechnung erfolgt auf Wertebene vor der Renditeberechnung. Dafür sprechen drei Gründe:

- Bei Log-Renditen sind die Umrechnung der Werte vor der Renditeberechnung und die entsprechende Umrechnung der Renditen mathematisch gleichwertig. Bei einfachen Renditen ist eine Subtraktion der Wechselkursrendite dagegen nur eine Näherung.
- Drawdowns werden auf Basis der Wertentwicklung der Reihe berechnet, nicht durch eine nachträgliche Anpassung einzelner Renditen.
- Die Regel für fehlende Wechselkurse aus ADR-0006 greift auf Wertebene und lässt sich so unmittelbar anwenden.

Für Log-Renditen lässt sich der Zusammenhang zusätzlich ausdrücken als:

$$
r_{EUR,t} = r_{USD,t} - \Delta \ln(K_t)
$$

Dabei bezeichnet $K_t$ den Wechselkurs in USD je EUR.

Ein steigender Wechselkurs bedeutet eine Aufwertung des Euro. Bei unverändertem USD-Fondswert sinkt dadurch dessen EUR-Gegenwert.

Die Varianz der EUR-Renditen ergibt sich aus:

$$
Var(r_{EUR}) =
Var(r_{USD}) +
Var(\Delta \ln K) -
2 \cdot Cov(r_{USD},\Delta \ln K)
$$

Der Wechselkurseinfluss ist deshalb nicht grundsätzlich risikosteigernd. Seine Wirkung hängt auch vom Zusammenhang zwischen Fondsrenditen und Wechselkursbewegungen ab.

### E5: Ausweis im Report ausschließlich in EUR

Der Report weist für die Infrastrukturreihe ausschließlich EUR-basierte Risikokennzahlen und Backtests aus.

Eine zusätzliche USD-Vergleichszeile wird nicht aufgenommen. Damit bleibt die Perspektive des Reports einheitlich und die Anzahl paralleler Auswertungen begrenzt.

Die Umsetzung erfolgt in Issue #44 gemäß E1.

## Betrachtete Alternativen

### Berechnungswährung

| Alternative | Bewertung |
|---|---|
| EUR | Gewählt. Entspricht der Perspektive eines Euro-Anlegers und der Währung der GRON-Zielreihe. |
| USD (Fondswährung) | Nicht gewählt. Entspricht nicht der Anlegerperspektive des Projekts und würde unterschiedliche Berechnungswährungen im Report belassen. |
| Beide Währungen | Nicht gewählt. Würde doppelte Kennzahlen und Backtests erfordern und den Projektumfang erweitern. |

### Behandlung des Wechselkursrisikos

| Alternative | Bewertung |
|---|---|
| Ungesichert, Bestandteil des Risikos | Gewählt. Entspricht der verwendeten Anteilsklasse und der Perspektive eines Euro-Anlegers ohne Absicherung. |
| Gesicherte Anteilsklasse | Nicht gewählt. Die verwendete Datenreihe ist die ungesicherte USD-Klasse; eine EUR-gesicherte Klasse dieses Fonds ist nicht belegt. |
| Wechselkursrisiko rechnerisch herausrechnen | Nicht gewählt. Eine simulierte Absicherung würde zusätzliche Annahmen und Berechnungen erfordern. |

### Wechselkursquelle

| Alternative | Bewertung |
|---|---|
| EZB-Referenzkurs EXR | Gewählt. Frei verfügbar, über den vorhandenen Client abrufbar und konsistent mit den übrigen EZB-Daten des Projekts. |
| WM/Reuters-Fixing | Nicht gewählt. In der Fondsbewertung verbreitet, aber lizenzpflichtig und nicht frei verfügbar. |
| Wechselkurs aus dem iShares-Export | Nicht gewählt. Der verwendete Export enthält keinen entsprechenden Wechselkurs. |

### Umrechnungskonvention

Die tägliche Umrechnung auf Basis gleicher Bewertungstage ist bereits durch ADR-0006 festgelegt. Die Umrechnung erfolgt auf Wertebene vor der Renditeberechnung. Die Gründe dafür sind in E4 beschrieben.

### Ausweis im Report

Es werden ausschließlich EUR-Kennzahlen ausgewiesen. Eine zusätzliche USD-Vergleichszeile wird wegen des begrenzten Projektumfangs und der einheitlichen Anlegerperspektive nicht aufgenommen.

## Konsequenzen

### Positiv

- Die Risikokennzahlen der Infrastrukturreihe entsprechen der Perspektive eines Euro-Anlegers.
- GRON und Infrastruktur werden hinsichtlich ihrer Berechnungswährung einheitlich behandelt.
- Das tatsächliche Wechselkursrisiko der Infrastrukturreihe wird berücksichtigt, statt durch die Verwendung der Fondswährung USD ausgeblendet zu werden.
- Die EZB-Referenzkurse sind frei verfügbar und können über den vorhandenen Datenclient bezogen werden.
- Die Umrechnung erfolgt nachvollziehbar und reproduzierbar vor der Renditeberechnung.
- Die bestehende Synchronisierungsregel aus ADR-0006 bleibt erhalten.

### Negativ und Grenzen

**Wechselkursrisiko als Bestandteil des Infrastrukturrisikos**

Die EUR-Risikokennzahlen enthalten sowohl die Wertentwicklung des Fonds als auch die Wechselkursbewegungen. Der Anteil des Wechselkurses lässt sich aus den resultierenden EUR-Kennzahlen nicht getrennt ablesen.

Die Wechselkursbewegungen können das gemessene Risiko sowohl erhöhen als auch reduzieren. Eine lokale Auswertung vom 27.11.2026 zeigt, dass der Wechselkurseinfluss auf den maximalen Drawdown je nach betrachtetem Zeitraum unterschiedlich ausfällt: Über die volle Historie ist der Drawdown in EUR flacher als in USD, ab dem 25.03.2021 dagegen tiefer.

Die Auswertung basiert auf lizenzierten Fondsdaten, wurde deshalb nur lokal durchgeführt und ist nicht Bestandteil des Repositories.

Die Änderung des Kurses (USD je EUR) ist positiv mit den USD-Fondsrenditen korreliert und dämpft dadurch einen Teil der Wechselkursschwankungen. Die tatsächliche Wirkung hängt vom betrachteten Zeitraum ab.

Eine isolierte Modellierung der Währungsexponierungen der einzelnen Fondsbestände findet nicht statt.

**Zeitlicher Versatz der Bewertung**

Der EZB-Referenzkurs bezieht sich auf die Kursfeststellung gegen 14:10 MEZ. Der Fonds-NAV wird zu einem eigenen Bewertungszeitpunkt ermittelt. Beide Werte beziehen sich daher trotz identischen Datums nicht zwingend auf denselben Zeitpunkt.

Die tägliche EUR-Rendite kombiniert somit Fonds- und Wechselkursbewegungen aus unterschiedlichen Bewertungszeitpunkten. Dies kann insbesondere bei Tagesrenditen zusätzliches Rauschen erzeugen.

Die lokale Auswertung vom 27.11.2026 zeigt, dass der Zusammenhang zwischen Fonds- und Wechselkursrenditen auf Monatsbasis deutlich stärker ist als auf Tagesbasis. Das stützt die Annahme, dass sich der Einfluss des zeitlichen Versatzes über längere Betrachtungszeiträume teilweise ausgleicht. Die zugrunde liegenden Fondsauswertungen sind wegen der verwendeten lizenzierten Daten nicht im Repository enthalten.

Der zeitliche Versatz betrifft die Messgenauigkeit und ist von der zeitlichen Verfügbarkeit der Daten und möglichen Look-ahead-Effekten zu unterscheiden. Letztere werden in Issue #38 behandelt.

**Einschränkung der EZB-Referenzkurse**

Die EZB veröffentlicht ihre Referenzkurse ausschließlich zu Informationszwecken und rät ausdrücklich davon ab, sie für Transaktionen zu verwenden.

Der verwendete Kurs ist daher eine einheitliche und nachvollziehbare Berechnungsgrundlage, aber kein garantierter Ausführungskurs und nicht notwendigerweise identisch mit dem für die Fondsbewertung verwendeten Wechselkurs.

**Einschränkung der verfügbaren Bewertungstage**

Die Schnittmenge aus Fondsbewertungstagen und EZB-Wechselkurstagen ist geringfügig kleiner als die ursprüngliche Fondshistorie. Die wegfallenden Tage liegen ausschließlich auf TARGET-Schließtagen und machen weniger als 1 % der Bewertungstage aus.

Die Einschränkung ist damit kalenderbedingt und stellt keinen Hinweis auf fehlerhafte Fondsdaten dar.

**Handelswährung und tatsächliche Währungsexponierung**

Die Handelswährung eines Fondsanteils verändert das wirtschaftliche Währungsrisiko der zugrunde liegenden Anlagen nicht. Die Fondswährung USD beschreibt lediglich die Rechnungswährung des Fonds.

Die tatsächlichen Währungsexponierungen der einzelnen Bestände werden nicht separat ermittelt oder modelliert. Die Umrechnung des gesamten USD-NAV in EUR bildet die Wertentwicklung aus Sicht eines Euro-Anlegers ab, ersetzt aber keine detaillierte Analyse der einzelnen Währungsrisiken im Portfolio.

## Offene Punkte

- **Issue #44:** Umsetzung der täglichen Umrechnung vor der Renditeberechnung sowie Umstellung der Reports auf EUR-basierte Kennzahlen. Fehlende Wechselkurse müssen entsprechend ADR-0006 sichtbar gemeldet werden.
- **Issue #38:** Prüfung der zeitlichen Verfügbarkeit der EZB-Referenzkurse und Ausschluss möglicher Look-ahead-Effekte.
- **Bewertungszeitpunkt:** Den konkreten NAV-Bewertungszeitpunkt des Fonds im Verkaufsprospekt verifizieren und gegebenenfalls dokumentieren.

## Quellen

- iShares: [iShares Global Infrastructure UCITS ETF – Fondsseite](https://ishares.com/ch/professionals/en/products/251809/ishares-global-infrastructure-ucits-etf)
- BlackRock: [Produktinformationen und Börsennotierungen](https://www.blackrock.com/fi/professionals/products/251809)
- Europäische Zentralbank: [Euro foreign exchange reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)