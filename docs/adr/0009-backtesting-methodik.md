# ADR-0009: Backtesting von VaR-, ES- und Volatilitätsprognosen

- **Status:** angenommen
- **Datum:** 2026-11-30
- **Bezug:** Issue #46
- **Geändert:** 2026-12-01 (Stichproben und Teststärke für die neuen Reihen, ADR-0010), 2026-12-03 (Issue #117, Status angenommen), 2026-12-03 (Issue #95, Schätzfenster und Schätzrhythmus für GARCH(1,1)), 2026-12-15 (Issue #47, Mittelwertannahme der Baseline und Zerfallsfaktor von EWMA), 2026-12-15 (Issue #48, Risikofaktor-Ansatz als offener Punkt), 2026-12-15 (Issue #135, gemeinsame Tage im Modellvergleich)

## Kontext

Die im Projekt verwendeten Risikomodelle sollen anhand historischer Daten systematisch bewertet werden. Dafür müssen sowohl die Güte der Verlustprognosen als auch die Qualität der Volatilitätsprognosen untersucht werden.

Dieses ADR legt fest, welche Verfahren in Version 0.1 für das Backtesting verwendet werden, wie die Ergebnisse zu interpretieren sind und welche Einschränkungen bei der Aussagekraft berücksichtigt werden müssen. Es beantwortet die offenen Punkte zu Verteilungsannahmen, Backtesting-Verfahren und Verlustfunktionen aus ADR-0001 und wird in den Issues #12, #13 und #14 umgesetzt.

Die Auswertung umfasst zwei Datenreihen: GRON und Global Infrastructure. Beide Reihen unterscheiden sich deutlich in der Länge ihrer verfügbaren Historie. Diese Unterschiede sind insbesondere bei der Interpretation statistischer Tests zu berücksichtigen.

## Entscheidung

### E1 – Verteilungen und Vergleichsverfahren

Für die parametrische Berechnung von Value at Risk (VaR) und Expected Shortfall (ES) wird in Version 0.1 die Normalverteilung als Referenzmodell verwendet. Als alternatives, verteilungsfreies Verfahren wird die historische Simulation herangezogen.

Beide Verfahren werden für die Konfidenzniveaus 95 % und 99 % ausgewertet.

Ein theoretischer Vergleich mit einer Student-t-Verteilung mit 5 Freiheitsgraden, skaliert auf dieselbe Varianz, zeigt: Der Unterschied hängt vom Risikomaß und vom Konfidenzniveau ab. Bei 95 % liegt der Normal-VaR sogar leicht über dem t-VaR (1,645 gegenüber 1,561 Standardabweichungen). Bei 99 % kehrt sich das um, und der ES liegt unter der t-Verteilung um etwa 29 % höher (3,449 gegenüber 2,665). Die Normalverteilung unterschätzt damit vor allem den ES im äußeren Verteilungsrand.

Die Student-t-Verteilung wird in Version 0.1 trotzdem nicht implementiert. Sie erfordert die Schätzung der Freiheitsgrade als zusätzliche Modellentscheidung und SciPy als neue Abhängigkeit. Als verteilungsfreie Gegenprobe dient stattdessen die historische Simulation: Weicht sie bei 99 % deutlich von der Normalverteilung ab, deutet das auf dicke Verteilungsränder hin.

### E2 – Statistische Tests für VaR-Prognosen

Die VaR-Prognosen werden mit dem Kupiec-Test und dem Christoffersen-Test bewertet. Das Signifikanzniveau beträgt jeweils 5 %.

Dabei werden drei Testergebnisse betrachtet:

- **Kupiec-Test (Unconditional Coverage):** Prüft, ob die beobachtete Überschreitungsrate mit der durch das gewählte Konfidenzniveau erwarteten Rate vereinbar ist.
- **Christoffersen-Test (Independence):** Prüft, ob die VaR-Überschreitungen unabhängig voneinander auftreten oder zeitliche Häufungen aufweisen.
- **Christoffersen-Test (Conditional Coverage):** Verbindet die Prüfung der Überschreitungsrate mit der Prüfung der Unabhängigkeit.

Die Ergebnisse des Unabhängigkeitstests und des kombinierten Tests werden getrennt ausgewiesen. So lässt sich unterscheiden, ob Auffälligkeiten eher auf eine falsche Überschreitungsrate oder auf eine zeitliche Abhängigkeit der Überschreitungen zurückzuführen sind.

Die statistischen Tests werden auf den jeweils verfügbaren vollständigen Auswertungszeiträumen durchgeführt. Eine Anwendung des Kupiec-Tests auf rollierende 250-Tage-Fenster ist nicht vorgesehen. Eine exakte Berechnung über die Binomialverteilung zeigt, dass die χ²-Näherung bei 250 Beobachtungen und 99 % zu einer tatsächlichen Fehlerwahrscheinlichkeit (Fehler 1. Art) von 9,5 % statt der nominalen 5 % führt.

**Einschränkung der Testaussagekraft bei GRON**

Die Länge der verfügbaren Historie begrenzt insbesondere bei einem Konfidenzniveau von 99 % die Aussagekraft der statistischen Tests.

Für GRON stehen 1.168 Backtesting-Tage zur Verfügung. Bei 99 % Konfidenz sind damit ungefähr 12 Überschreitungen zu erwarten. Der Kupiec-Test lehnt bei 5 % Signifikanz erst ab, wenn weniger als 6 oder mehr als 18 Überschreitungen auftreten. Liegt die tatsächliche Überschreitungsrate bei 1,5 % statt 1 %, erkennt der Test das nur mit einer Wahrscheinlichkeit von etwa 39 %; bei 2 % sind es etwa 85 %. Die Werte sind exakt aus der Binomialverteilung berechnet.

Ein nicht signifikanter Testausgang ist bei GRON auf dem 99-%-Niveau daher ausdrücklich nicht als Beleg für eine gute Modellkalibrierung zu verstehen. Er bedeutet lediglich, dass die Nullhypothese mit den verfügbaren Daten nicht verworfen werden konnte.

Für Global Infrastructure stehen etwa 4.839 Backtesting-Tage zur Verfügung. Bei 99 % Konfidenz beträgt die Teststärke gegen eine tatsächliche Rate von 1,5 % etwa 0,89. Die Testaussagekraft ist damit deutlich höher als bei GRON.

Die Testergebnisse beider Reihen werden stets zusammen mit der jeweiligen Stichprobengröße und unter Berücksichtigung ihrer unterschiedlichen Teststärke interpretiert.

**Basel-Ampel**

Die Basel-Ampel ist für den 99-%-VaR über 250 Handelstage definiert. Sie wird deshalb nur für den 99-%-VaR und für die jeweils letzten 250 Backtest-Tage jeder Reihe ausgewiesen. Die Grenzen folgen aus der Binomialverteilung: Bei einem korrekten Modell treten mit 89,2 % Wahrscheinlichkeit höchstens 4 und mit 99,97 % Wahrscheinlichkeit höchstens 9 Überschreitungen auf.

Die Einteilung lautet:

- Grün: 0 bis 4 Überschreitungen
- Gelb: 5 bis 9 Überschreitungen
- Rot: ab 10 Überschreitungen

Die Ampel wird ausschließlich als beschreibender Kontext verwendet. Sie ersetzt keinen statistischen Test und wird nicht als eigenständiger Nachweis für die Güte eines Risikomodells interpretiert. Insbesondere sind die Ampelgrenzen nicht auf die vollständige GRON-Stichprobe mit 1.168 Tagen übertragbar.

### E3 – Bewertung von Expected Shortfall

In Version 0.1 wird für den Expected Shortfall kein formaler statistischer Backtesting-Test implementiert.

Stattdessen wird deskriptiv verglichen, wie hoch der durchschnittlich tatsächlich beobachtete Verlust an den Tagen mit einer VaR-Überschreitung ausfällt und wie hoch die ES-Prognose an genau diesen Tagen war. Da sich der ES täglich ändert, wird der durchschnittliche beobachtete Verlust mit dem Mittel der ES-Prognosen an denselben Überschreitungstagen verglichen.

Dieser Vergleich dient der Einordnung der ES-Prognosen, stellt aber keinen formalen statistischen Nachweis ihrer Güte dar. Bei GRON und 99 % Konfidenz beruht der Vergleich auf ungefähr 12 Überschreitungstagen und damit auf einer entsprechend kleinen Anzahl von Werten.

Der Acerbi-Székely-Test wird als mögliche spätere Erweiterung vorgemerkt. Bei der für GRON verfügbaren Stichprobengröße und den bei 99 % Konfidenz erwarteten ungefähr zwölf Überschreitungen wird von einer formalen ES-Testung in Version 0.1 abgesehen.

### E4 – Bewertung von Volatilitätsprognosen

Die Volatilitätsprognosen werden anhand der quadrierten Tagesrendite als Proxy für die Tagesvarianz bewertet.

Da keine Intraday-Daten vorliegen, kann keine Intraday-basierte realisierte Volatilität bestimmt werden. Die quadrierte Tagesrendite ist daher ausdrücklich als Proxy und nicht als Messung der tatsächlich realisierten Volatilität zu bezeichnen. Die Formulierung „realisierte Volatilität“ in ADR-0001 wird durch diese Präzisierung entsprechend eingeordnet.

Bei einem verrauschten, aber bedingt unverzerrten Proxy liefern nur bestimmte Verlustfunktionen eine verlässliche Rangfolge der Modelle. MSE und QLIKE auf der Varianzskala gehören dazu (Patton 2011). QLIKE reagiert weniger stark auf einzelne Extremtage und ist deshalb das Hauptkriterium.

Mit $r_t$ als Tagesrendite und $h_t$ als prognostizierter Tagesvarianz werden folgende Verlustfunktionen verwendet:

$$
\operatorname{QLIKE}_t = \frac{r_t^2}{h_t} + \ln(h_t)
$$

$$
\operatorname{MSE}_t = (r_t^2-h_t)^2
$$

Diese QLIKE-Form ist auch bei $r_t=0$ definiert, sofern $h_t>0$ gilt.

Die Verwendung von $r_t^2$ als Proxy für die Varianz setzt einen bedingten Renditemittelwert von null voraus. Bei einem von null verschiedenen bedingten Mittelwert enthält die quadrierte Rendite zusätzlich dessen quadrierten Beitrag.

Verglichen werden die historische Volatilität und das EWMA-Modell. Die Bewertung erfolgt mit QLIKE als Hauptkriterium und MSE als ergänzendem Kriterium. Beide Kennzahlen werden auf Basis der prognostizierten Varianz und der quadrierten Tagesrendite berechnet. Die Bewertung erfolgt relativ zwischen den beiden Modellen. Aus den Kennzahlen wird kein absoluter Nachweis der tatsächlichen Varianz abgeleitet.

GARCH(1,1) wird ergänzend in den Vergleich aufgenommen (Ergänzung vom 03.12.2026).

### E5 – Vorzeichenkonvention für VaR und ES

VaR und ES werden in den Backtesting-Ergebnissen als positive Verlustbeträge ausgewiesen.

Diese Konvention entspricht der üblichen Darstellung in der Risikoliteratur und im Basel-Kontext: Ein höherer positiver VaR- oder ES-Wert steht für einen größeren prognostizierten Verlust.

Grundlage sind Log-Renditen $r_t$. Der Verlust ist $L_t=-r_t$. Eine Überschreitung liegt vor, wenn $L_t>\mathrm{VaR_t}$.

Die Vorzeichenkonvention weicht bewusst von derjenigen in `metrics.py` ab, in der Verluste negativ dargestellt werden. Die dortige Konvention bleibt für die bestehende Rendite- und Verlustberechnung bestehen. Für die Darstellung und Interpretation der Risikokennzahlen im Backtesting wird dagegen eine positive Verlustgröße verwendet.

### E6 – Prognosehorizont und Auswertungszeiträume

VaR und ES werden für einen Prognosehorizont von einem Handelstag berechnet. Eine Annualisierung der Risikokennzahlen erfolgt nicht.

Die Volatilität wird wie in `metrics.py` mit `ddof = 1` berechnet und nur für die Darstellung mit $\sqrt{252}$ annualisiert. Backtests und Verlustfunktionen arbeiten mit Tageswerten.

Jede Datenreihe wird zunächst über ihre jeweils vollständige verfügbare Backtesting-Periode ausgewertet. Dadurch wird die gesamte verfügbare Information für die Beurteilung der jeweiligen Reihe genutzt.

Zusätzlich wird Global Infrastructure auf den Zeitraum beschränkt, der dem verfügbaren GRON-Auswertungszeitraum entspricht. Dieser zusätzliche Vergleich stellt sicher, dass die Ergebnisse nicht ausschließlich durch die deutlich längere Historie von Global Infrastructure geprägt werden.

Die Ergebnisse für Global Infrastructure werden somit sowohl für die vollständige verfügbare Historie als auch für den mit GRON vergleichbaren Zeitraum ausgewiesen.

### E7 – Schätzfenster und Informationsstand

Alle Prognosen werden rollierend aus den letzten 250 Handelstagen geschätzt. Die Prognose für Tag $t$ verwendet nur Beobachtungen bis einschließlich $t-1$ (ADR-0008). Das Schätzfenster aus ADR-0002 bleibt unverändert.

Die ersten 250 Renditen jeder Reihe dienen nur der Schätzung; ausgewertet werden die darauffolgenden Tage. Beim auf den GRON-Zeitraum beschränkten Vergleich darf das Schätzfenster von Global Infrastructure vor diesem Zeitraum liegen.

Für GARCH(1,1) gilt abweichend die Ergänzung vom 03.12.2026.

## Betrachtete Alternativen

| Alternative | Bewertung |
|---|---|
| Student-t-Verteilung | In Version 0.1 nicht umgesetzt. Die Freiheitsgrade müssten zusätzlich geschätzt werden; außerdem wäre SciPy als neue Abhängigkeit erforderlich. Die historische Simulation dient zunächst als verteilungsfreie Gegenprobe. |
| Acerbi-Székely-Test | In Version 0.1 nicht umgesetzt. Bei der geringen Zahl erwarteter Überschreitungen, insbesondere bei GRON und 99 %, wird der ES zunächst deskriptiv bewertet. |
| Kupiec auf 250-Tage-Fenstern | Nicht verwendet. Die χ²-Näherung weist bei 250 Beobachtungen und 99 % eine tatsächliche Fehlerwahrscheinlichkeit 1. Art von 9,5 % statt 5 % auf. |
| Ampel als Test | Abgelehnt. Die Basel-Ampel wird nur als beschreibender Kontext für den 99-%-VaR über 250 Handelstage ausgewiesen und ersetzt keinen statistischen Test. |
| MSE auf der Volatilität statt auf der Varianz | Nicht verwendet. Die Bewertung erfolgt auf der Varianzskala, damit die Verlustfunktion zur verwendeten Varianzprognose und zum quadrierten Rendite-Proxy passt. |
| Baseline mit Mittelwert null wie EWMA und GARCH | Nicht umgesetzt (15.12.2026, Issue #47). Die Baseline bleibt bei der Stichprobenvarianz mit Fenstermittelwert (E6), damit die veröffentlichten Ergebnisse aus M2 gültig bleiben. Ihre Varianz ist n/(n−1) · (m₂ − r̄²) statt m₂, mit m₂ als mittlerem Renditequadrat und r̄ als mittlerer Rendite im Fenster: um den Faktor 250/249 größer und um r̄² kleiner. Ein anhaltender Trend, steigend wie fallend, senkt die Baseline-Varianz daher systematisch. Im Datensatz mit Stichtag 30.11.2026 liegt das Verhältnis zur Varianz mit Mittelwert null im Median bei 1,001 (Bund-Referenz) und 1,002 (Anleihepaar), im Minimum bei 0,958 (Bund-Referenz, Fenster bis 10.03.2003) und 0,975 (Anleihepaar, Fenster bis 16.06.2022). Im Modellvergleich (#49) unterscheiden sich Baseline und EWMA deshalb in Gewichtung und Mittelwertannahme; der Report nennt das. |
| EWMA mit geschätztem Zerfallsfaktor | In Version 0.1 nicht umgesetzt (15.12.2026, Issue #47). EWMA verwendet λ = 0,94 nach RiskMetrics (1996), festgelegt an einer Stelle (`EWMA_DECAY`). Der Wert ist für Tagesrenditen von Aktien und Devisen kalibriert, nicht für Bundesanleihen. Bei λ = 0,94 halbiert sich das Gewicht einer Rendite nach rund 11 Handelstagen; auf Renditen vor dem 250-Tage-Fenster (E7) entfiele zusammen ein Gewicht von 0,94²⁵⁰ ≈ 2 · 10⁻⁷. |
| VaR als negatives Renditequantil | Nicht verwendet. VaR und ES werden als positive Verlustbeträge dargestellt, entsprechend der üblichen Risikokonvention. |
| Annualisierte VaR- und ES-Werte | Nicht verwendet. Die Risikoprognosen und Backtests beziehen sich auf einen Handelstag. Nur die Volatilität wird für die Darstellung annualisiert. |

## Konsequenzen

### Positiv

- Die Kombination aus Normalverteilung und historischer Simulation ermöglicht einen Vergleich zwischen einem parametrischen Referenzmodell und einem empirischen Verfahren.
- Die getrennte Ausweisung von Kupiec-, Christoffersen-Unabhängigkeits- und Christoffersen-Conditional-Coverage-Test macht unterschiedliche Ursachen für Auffälligkeiten in den VaR-Prognosen sichtbar.
- Die explizite Berücksichtigung der Teststärke verhindert, dass ein nicht signifikanter Testausgang bei kleinen Stichproben überinterpretiert wird.
- Die ergänzende Darstellung der Basel-Ampel erleichtert die Einordnung der Anzahl beobachteter Überschreitungen, ohne sie mit einem statistischen Test gleichzusetzen.
- Die Bewertung von Volatilitätsprognosen mit QLIKE und MSE schafft eine einheitliche Grundlage für den relativen Vergleich von historischer Volatilität und EWMA.
- Die positive Verlustkonvention sorgt für eine nachvollziehbare und mit der üblichen Risikodarstellung konsistente Interpretation von VaR und ES.
- Der Verzicht auf eine zusätzliche Abhängigkeit von SciPy hält die Implementierung der Version 0.1 schlank.

### Negativ und Grenzen

- Die Normalverteilung kann insbesondere bei hohen Konfidenzniveaus den ES im äußeren Verteilungsrand unterschätzen.
- Die historische Simulation hängt von der verfügbaren Stichprobe ab und kann seltene Extremereignisse nur eingeschränkt erfassen.
- Die statistische Teststärke ist bei GRON auf dem 99-%-Niveau gering. Die Ergebnisse erlauben daher nur eingeschränkte Aussagen über die Kalibrierung der VaR-Prognosen.
- Der deskriptive ES-Vergleich ersetzt keinen formalen statistischen Test und beruht bei GRON auf einer kleinen Anzahl von Überschreitungstagen.
- Die quadrierte Tagesrendite ist nur ein Proxy für die Tagesvarianz und kann die tatsächliche untertägige Volatilität nicht abbilden.
- Die Ergebnisse von QLIKE und MSE erlauben einen relativen Modellvergleich, aber keine direkte Aussage über die tatsächlich unbeobachtete Varianz.

### Implementierungsfolgen

Für die Berechnung des Normalquantils kann `statistics.NormalDist` aus der Python-Standardbibliothek verwendet werden. Die Berechnung der benötigten p-Werte kann mit `math.erfc` beziehungsweise `math.exp` erfolgen.

Für die in Version 0.1 vorgesehenen Verfahren ist damit keine zusätzliche Abhängigkeit von SciPy erforderlich. Eine Implementierung der Student-t-Verteilung würde dagegen eine zusätzliche Abhängigkeit von SciPy erfordern.

Kupiec- und Christoffersen-Test müssen den Fall ohne Überschreitungen abfangen ($0\cdot\ln 0=0$). Gibt es keine Übergänge aus einem Überschreitungstag, wird der Unabhängigkeitstest als nicht berechenbar ausgewiesen.

Die Implementierung muss die festgelegten Vorzeichenkonventionen berücksichtigen und sicherstellen, dass VaR-Überschreitungen konsistent anhand positiver Verlustbeträge bestimmt werden.

Die Auswertung muss außerdem die jeweils verwendete Stichprobe und den betrachteten Zeitraum dokumentieren, damit Ergebnisse aus vollständigen und zeitlich angeglichenen Auswertungen nicht miteinander verwechselt werden.

## Offene Punkte

- **Student-t-Verteilung (nach v0.1, kein Issue):** Es ist zu prüfen, ob die Student-t-Verteilung als zusätzliche parametrische Alternative zur Normalverteilung aufgenommen werden soll. Dabei sind insbesondere die Schätzung der Freiheitsgrade und ihr Einfluss auf VaR und ES bei hohen Konfidenzniveaus zu untersuchen.
- **Formales ES-Backtesting (nach v0.1, kein Issue):** Es ist zu prüfen, ob der Acerbi-Székely-Test bei einer erweiterten Datenbasis einen ausreichenden zusätzlichen Erkenntnisgewinn liefert.
- **Zerfallsfaktor von EWMA an die Daten anpassen (nach v0.1, kein Issue):** Es ist zu prüfen, ob ein aus den Daten geschätztes λ die Prognosen gegenüber λ = 0,94 verbessert. Die Schätzung darf nur Daten vor dem Auswertungszeitraum verwenden, sonst fließt Information aus der Auswertung in das Modell (ADR-0008).
- **Weitere Volatilitäts-Proxies (nach v0.1, kein Issue):** Bei Verfügbarkeit geeigneter Intraday-Daten kann geprüft werden, ob eine bessere Referenzgröße für die Bewertung von Volatilitätsprognosen verwendet werden kann.

## Folgeänderungen in diesem Pull Request

- **ADR-0001:** Präzisierung der Bezeichnung „realisierte Volatilität“ im Zusammenhang mit der Verwendung der quadrierten Tagesrendite als Varianz-Proxy.
- **ADR-0002:** Bezug auf das unveränderte rollierende Schätzfenster von 250 Handelstagen.
- **ADR-0005:** Anpassung an die in diesem ADR festgelegten Backtesting- und Auswertungskonventionen.

## Ergänzung vom 01.12.2026 (Issue #92, ADR-0010)

Nach ADR-0010 ersetzen die grüne Bundesanleihe 0 % 2030 (mit konventionellem Zwilling) und die Bundesbank-Zinsstruktur (5 Jahre) die Reihen GRON und Global Infrastructure. Die Methodik dieses ADR bleibt unverändert. Die Stichprobenzahlen und die Teststärke in E2 beziehen sich auf die alten Reihen; für die neuen Reihen gilt (Kupiec-Test, 5 % Signifikanz, exakt aus der Binomialverteilung):

| Reihe | Backtest-Tage | Niveau | Erwartete Überschreitungen | Annahmebereich | Power bei 1,5-facher Rate | Power bei 2-facher Rate |
|---|---:|---:|---:|---:|---:|---:|
| Grüne Anleihe (Schätzung) | ≈ 1.320 | 95 % | 66 | 52–82 | 0,96 | 1,00 |
| Grüne Anleihe (Schätzung) | ≈ 1.320 | 99 % | 13 | 7–20 | 0,42 | 0,88 |
| Bund 5 Jahre (Bundesbank) | 7.191 | 95 % | 360 | 324–396 | 1,00 | 1,00 |
| Bund 5 Jahre (Bundesbank) | 7.191 | 99 % | 72 | 57–89 | 0,97 | 1,00 |

Die Einordnung aus E2 gilt für die grüne Anleihe weiter: Ein nicht signifikanter Testausgang bei 99 % ist kein Beleg für eine gute Kalibrierung. Die Rolle der Reihe mit hoher Teststärke übernimmt die Bundesbank-Reihe. Die Basel-Ampel wird weiterhin nur für die letzten 250 Backtest-Tage jeder Reihe ausgewiesen. Der in E6 vorgesehene Vergleich auf dem GRON-Zeitraum entfällt; vergleichbare Zeiträume ergeben sich aus dem Beginn des Anleihepaars (September 2020). Die tatsächliche Zahl der Tage des Anleihepaars wird beim Einlesen ermittelt.

## Ergänzung vom 03.12.2026 (Issue #95): Schätzfenster und Schätzrhythmus für GARCH(1,1)

### Kontext

Das in ADR-0009 festgelegte rollierende 250-Tage-Fenster bleibt für Baseline und EWMA unverändert. Für GARCH(1,1) ist dieses Fenster zu kurz: Bei kleinen Stichproben treten häufiger unbrauchbare Parameterschätzungen und Randlösungen auf. Hwang/Valls Pereira (2006) empfehlen mindestens 500 Beobachtungen. Die folgenden Festlegungen ergänzen daher die Schätzmethodik für GARCH, ohne die bisherige Methodik für Baseline und EWMA zu verändern.

### Entscheidung

**G1 – Schätzfenster**

Für GARCH(1,1) wird ein wachsendes Schätzfenster mit mindestens 500 Renditebeobachtungen verwendet. Die erste Schätzung erfolgt nach den ersten 500 Renditen; die erste Prognose wird damit für Tag 501 erstellt. Bei späteren Neuschätzungen werden alle bis zum jeweiligen Prognosezeitpunkt verfügbaren Renditen bis einschließlich Tag $t-1$ einbezogen.

Das wachsende Fenster nutzt die gesamte verfügbare Historie und vermeidet eine zusätzliche, nicht durch die Literatur begründete Fensterlänge. Die dadurch mögliche Verzerrung der geschätzten Persistenz bei Veränderungen des Varianzniveaus wird als Einschränkung dokumentiert.

**G2 – Rhythmus der Neuschätzung**

Die Parameter werden am ersten Handelstag jedes Kalendermonats neu geschätzt. Die erste Schätzung findet unabhängig davon bereits an Tag 501 statt. Danach erfolgt die Neuschätzung jeweils am ersten Handelstag eines Monats.

Jede Schätzung verwendet ausschließlich Beobachtungen bis zum Vortag der Prognose. Zwischen zwei Neuschätzungen bleiben die Parameter fest. Die bedingte Varianz wird täglich fortgeschrieben:

$$
h_t = \omega + \alpha \cdot r_{t-1}^2 + \beta \cdot h_{t-1}
$$

Als Startwert nach einer Neuschätzung dient die bedingte Varianz des letzten Tages im jeweiligen Schätzfenster.

Der monatliche Rhythmus ist nachvollziehbar und passt zum monatlichen Rhythmus der Datenbereitstellung. Eine tägliche Neuschätzung würde den Rechenaufwand vervielfachen; ein wesentlicher Vorteil ist bei monatlich fortgeschriebener Varianz nicht zu erwarten.

**G3 – Mittelwertmodell**

Das GARCH-Modell verwendet einen Mittelwert von null (`mean="Zero"`). Das ist konsistent mit dem EWMA-Modell (#47) und dem Varianzproxy $r_t^2$ (E4). Die parametrische VaR- und ES-Berechnung (#12) verwendet aus demselben Grund ebenfalls einen Mittelwert von null.

Die Einstellung wird ausdrücklich gesetzt, da `arch` andernfalls standardmäßig einen konstanten Mittelwert schätzt.

**G4 – Nicht konvergierte Schätzungen und Randlösungen**

Für die Behandlung problematischer Schätzungen gelten folgende Definitionen:

- **Nicht konvergiert:** `convergence_flag != 0`.
- **Randlösung:** $\alpha < 0{,}001$ oder $\alpha + \beta > 0{,}999$.

Eine nicht konvergierte Schätzung wird nicht verwendet. Liegt bereits eine frühere konvergierte Schätzung vor, werden deren Parameter bis zur nächsten konvergierten Neuschätzung weiterverwendet. Nicht konvergierte Schätzungen werden gezählt und ausgewiesen.

Scheitert bereits die erste Schätzung, werden bis zur nächsten konvergierten Schätzung keine GARCH-Prognosen erstellt. Diese Tage werden gezählt und aus dem gemeinsamen Auswertungszeitraum aller Modelle ausgeschlossen.

Eine Randlösung wird dagegen als gültiges Schätzergebnis verwendet. Sie wird gezählt und ausgewiesen, aber nicht durch eine frühere Schätzung ersetzt. Das Ersetzen einer formal konvergierten Schätzung würde ohne zusätzliche Modellbegründung in das Schätzergebnis eingreifen.

Es erfolgt kein zusätzlicher Schätzversuch mit veränderten Startwerten.

**G5 – Auswertungstage**

Für die Auswertung werden zwei Zeiträume unterschieden:

- **VaR-Backtest von Baseline und EWMA:** Beginn ab Tag 251. Die ersten 250 Renditen dienen jeweils der Schätzung gemäß ADR-0009.
- **Modellvergleich einschließlich GARCH:** Beginn ab Tag 501. Damit stehen für alle Modelle gemeinsame Auswertungstage zur Verfügung, nachdem die Mindeststichprobe für GARCH erreicht ist.

Fehlen aufgrund einer anfänglich nicht konvergierten GARCH-Schätzung Prognosen, werden die betreffenden Tage für den Modellvergleich aus allen Modellen ausgeschlossen. Jede Ergebnistabelle weist den tatsächlichen Zeitraum und die Zahl der Beobachtungen aus.

Für den Vergleich der Bundesbank-Referenz mit dem Zeitraum des Anleihepaars wird die Bundesbank-Auswertung auf die Kalendertage des GARCH-Vergleichs der grünen Anleihe beschränkt. Das Schätzfenster der Bundesbank-Reihe darf aufgrund ihrer längeren Historie bereits vor diesem Vergleichszeitraum beginnen.

**G6 – Abhängigkeit `arch`**

Die Bibliothek `arch` wird ab Version 9.0 als reguläre Projektabhängigkeit verwendet (`arch>=9.0`). Eine optionale Zusatzinstallation oder eine eigene GARCH-Likelihood wird nicht umgesetzt.

Die Bibliothek bringt neben NumPy und pandas auch SciPy und statsmodels als Abhängigkeiten mit.

Für die parametrische Berechnung von VaR und ES (#12) und die Tests (#14) bleiben `statistics.NormalDist` und `math.erfc` vorgesehen. Ein Umbau dieser Berechnungen ist nicht erforderlich.

**G7 – Skalierung**

Die an `arch` übergebenen Renditen werden mit dem Faktor 100 in Prozent skaliert. Die Schätzung erfolgt mit `rescale=False`, sodass `arch` keine automatische Skalierung vornimmt.

Die Prognose der bedingten Varianz wird vor der weiteren Verwendung auf die ursprüngliche Renditeskala zurückgerechnet:

$$
h_t^{(\text{Rendite})} = \frac{h_t^{(\text{Prozent})}}{10^4}
$$

Gespeicherte $\omega$-Werte liegen auf der Prozentskala (Prozent²); $\alpha$ und $\beta$ hängen nicht von der Skalierung ab. Nach der Rückrechnung ist die Prognose mit dem Proxy $r_t^2$ vergleichbar.

### Stichproben und Teststärke

Die folgende Tabelle zeigt die Stichprobenstände zum 30.11.2026 und die daraus berechnete Teststärke des Kupiec-Tests bei 5 % Signifikanz. Die Annahmebereiche und Teststärken beruhen auf der exakten Binomialverteilung.

| Reihe | Renditen | Backtest ab Tag 251 | Modellvergleich ab Tag 501 | Niveau | Erwartete Überschreitungen | Annahmebereich | Power bei 1,5-facher Rate | Power bei 2-facher Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Grüne Anleihe | 1.588 | 1.338 | 1.088 | 95 % | 54,4 | 41–69 | 0,92 | 1,00 |
| Grüne Anleihe | 1.588 | 1.338 | 1.088 | 99 % | 10,9 | 6–17 | 0,37 | 0,82 |
| Zwilling | 1.592 | 1.342 | 1.092 | 95 % | 54,6 | 42–69 | 0,93 | 1,00 |
| Zwilling | 1.592 | 1.342 | 1.092 | 99 % | 10,9 | 6–17 | 0,38 | 0,83 |
| Bund 5 Jahre | 7.441 | 7.191 | 6.941 | 95 % | 347,1 | 313–383 | 1,00 | 1,00 |
| Bund 5 Jahre | 7.441 | 7.191 | 6.941 | 99 % | 69,4 | 54–86 | 0,96 | 1,00 |

Bei der grünen Anleihe und ihrem Zwilling ist die Teststärke auf dem 99-%-Niveau begrenzt. Bei einer tatsächlichen Überschreitungsrate von 1,5 % beträgt sie 0,37 beziehungsweise 0,38. Ein nicht signifikanter Testausgang ist daher nicht als Nachweis guter Modellkalibrierung zu interpretieren.

Die Bundesbank-Reihe bietet wegen ihrer deutlich längeren Historie eine wesentlich höhere Teststärke. Die tatsächliche Zahl der gemeinsamen Kalendertage für Vergleiche mit dem Anleihepaar wird aus den eingelesenen Daten bestimmt.

### Betrachtete Alternativen

| Alternative | Bewertung |
|---|---|
| Rollierendes Fenster mit 500 Beobachtungen | Passt sich an wie Baseline und EWMA, liegt aber genau an der Mindestempfehlung von Hwang/Valls Pereira (2006); jede Schätzung beruht dauerhaft auf der kleinstmöglichen Stichprobe. |
| Rollierendes Fenster mit 1.000 Beobachtungen | Begrenzt den Einfluss älterer Zinsregime, führt aber eine zusätzliche, nicht literaturgestützte Fensterlänge ein. |
| Neuschätzung alle 21 Handelstage | Ähnlicher Aufwand wie die monatliche Neuschätzung, aber weniger leicht anhand des Kalenders nachvollziehbar. |
| Tägliche Neuschätzung | Würde den Rechenaufwand vervielfachen; ein wesentlicher Vorteil ist bei monatlich fortgeschriebener Varianz nicht zu erwarten. |
| Jährliche Neuschätzung | Geringer Aufwand, aber bei sinkender Duration zu lange unveränderte Parameter. |
| Konstanter Mittelwert | Schätzt einen zusätzlichen Parameter, der bei Tagesrenditen voraussichtlich nur gering von null abweicht. |
| Erneute Schätzung mit anderen Startwerten nach Nichtkonvergenz | Kann zusätzliche konvergierte Ergebnisse liefern, erhöht aber die Komplexität. Für Version 0.1 wird stattdessen die letzte konvergierte Schätzung weiterverwendet. |
| Randlösung durch letzte Nicht-Randlösung ersetzen | Verbirgt problematische Schätzergebnisse und greift ohne zusätzliche Modellbegründung in das Ergebnis ein. |
| Alle Modelle erst ab Tag 501 auswerten | Vereinheitlicht den Zeitraum, verkürzt aber den VaR-Backtest von Baseline und EWMA unnötig um 250 Tage. |
| `arch` als optionales Extra, beispielsweise `[garch]` | Hält die Kernabhängigkeiten schlanker, erfordert aber eine zweite Installationsvariante in README, CI und CONTRIBUTING. |
| Eigene GARCH-Likelihood mit `scipy.optimize` | Bietet mehr Kontrolle, verursacht aber zusätzlichen Implementierungs- und Testaufwand und benötigt SciPy weiterhin. |
| Renditen mit Faktor 1.000 skalieren | Ändert die Schätzung nicht: $\alpha$ und $\beta$ hängen nicht von der Skalierung ab, $\omega$ skaliert mit dem Quadrat des Faktors. Verwendet aber eine ungewohnte Einheit. |
| Automatische Skalierung mit `rescale=True` | Die Bibliothek wählt den Faktor selbst; dadurch kann sich die Skalierung zwischen Reihen und Neuschätzungen unterscheiden. |

### Konsequenzen

**Positive Konsequenzen**

- GARCH(1,1) wird erst ab einer Mindeststichprobe von 500 Renditen eingesetzt.
- Die monatliche Neuschätzung begrenzt den Rechenaufwand und ist anhand des Kalenders nachvollziehbar.
- Nicht konvergierte Schätzungen und Randlösungen werden getrennt erfasst und ausgewiesen, statt unbemerkt in die Auswertung einzugehen.
- Der Modellvergleich erfolgt auf gemeinsamen Auswertungstagen.
- Die bisherige Methodik für Baseline und EWMA bleibt unverändert.
- Die Skalierung der GARCH-Renditen ist festgelegt und die Varianzprognosen werden vor der Auswertung auf die ursprüngliche Renditeskala zurückgeführt.

**Einschränkungen und negative Konsequenzen**

- Der gemeinsame Modellvergleich beginnt erst ab Tag 501, während der VaR-Backtest für Baseline und EWMA bereits ab Tag 251 beginnt.
- Die Teststärke für den 99-%-Kupiec-Test bleibt beim Anleihepaar begrenzt (0,37 für die grüne Anleihe und 0,38 für den Zwilling bei einer 1,5-fachen Überschreitungsrate).
- Ein wachsendes Schätzfenster kann bei Veränderungen des Varianzniveaus eine zu hohe Persistenz nahelegen. Bei sinkender Duration der grünen Anleihe kann sich dieser Effekt besonders bemerkbar machen. Auch bei der langen Bundesbank-Reihe können unterschiedliche Zinsregime die geschätzte Persistenz beeinflussen.
- Der Parameter $\alpha+\beta$ darf deshalb nicht ohne Weiteres als „echte“ Persistenz des Varianzprozesses interpretiert werden. Lamoureux und Lastrapes (1990) beschreiben den Einfluss von Strukturveränderungen im Varianzniveau auf die geschätzte GARCH-Persistenz.
- `arch` bringt SciPy und statsmodels als zusätzliche Abhängigkeiten mit.

### Folgen für bestehende Abschnitte von ADR-0009

- **E1:** Das Argument, Student-t wegen einer zusätzlichen SciPy-Abhängigkeit nicht aufzunehmen, entfällt mit der Entscheidung für `arch`. Die Schätzung der Freiheitsgrade bleibt jedoch zusätzlicher methodischer Umfang; Student-t wird deshalb weiterhin auf eine spätere Version verschoben.
- **E4:** Der Modellvergleich wird um GARCH(1,1) ergänzt. Statt nur die historische Volatilität und das EWMA-Modell zu vergleichen, werden die historische Volatilität, EWMA und GARCH(1,1) gegenübergestellt.
- **E7:** Für GARCH(1,1) gilt abweichend die Ergänzung vom 03.12.2026.
- **Konsequenzen und Implementierungsfolgen:** Die Aussagen, wonach der Verzicht auf SciPy die Implementierung schlank halte, gelten nicht mehr. SciPy und statsmodels sind durch `arch` zusätzliche Projektabhängigkeiten.

### Offene Punkte

- **Alternatives Schätzfenster oder Modell mit veränderlichem Varianzniveau (nach v0.1, kein Issue):** Es kann später geprüft werden, ob ein rollierendes Fenster oder ein Modell mit expliziter Berücksichtigung von Veränderungen des Varianzniveaus die Interpretation der Persistenz verbessert.
- **Student-t-Verteilung (nach v0.1, kein Issue):** Die Verteilung bleibt zurückgestellt, bis die Schätzung der Freiheitsgrade methodisch festgelegt ist.
- **Diebold-Mariano-Test (nach v0.1, kein Issue):** Ein formaler Test der Prognosegüte verschiedener Varianzmodelle bleibt offen.
- **Risikofaktor statt Kursreihe (nach v0.1, kein Issue):** Das Anleihepaar hat eine feste Fälligkeit. Mit sinkender Restlaufzeit sinken Duration und Volatilität, die Varianz der Kursrenditen ist also nicht stationär; GARCH(1,1) unterstellt dagegen eine konstante langfristige Varianz. Die Persistenz nahe eins beim Anleihepaar im lokalen Abgleich vom 30.11.2026 passt dazu, die Bund-Referenz mit konstanter Laufzeit zeigt sie nicht; ein Beleg für die Ursache ist das nicht. Zu prüfen ist, statt der Kursreihe den Risikofaktor zu modellieren: die Volatilität der täglichen Änderung der 5-Jahres-Rendite (Bund-Referenz) mit Baseline, EWMA und GARCH prognostizieren und mit der aktuellen Duration der Anleihe auf einen Verlust skalieren (σ_Rendite,t ≈ D_t · σ_Δy,t), anschließend im bestehenden Backtest mit der direkten Kursmodellierung vergleichen. Später kann der Risikofaktor mit den Svensson-Parametern der Bundesbank auf die Restlaufzeit der Anleihe statt auf fünf Jahre gelegt werden. Vor Beginn ist ein eigenes ADR nötig.

### Folgeänderungen

E4 und E7 erhalten je einen Hinweis auf diese Ergänzung.

## Ergänzung vom 15.12.2026 (Issue #135): Gemeinsame Tage im Modellvergleich

### Kontext

G5 unterscheidet zwei Zeiträume: den VaR-Backtest von Baseline und EWMA ab Tag 251 und den Modellvergleich einschließlich GARCH ab Tag 501. Stünden im Modellvergleich die VaR-Ergebnisse von Baseline und EWMA ab Tag 251 neben denen von GARCH ab Tag 501, lägen in einer Tabelle Zahlen aus verschiedenen Zeiträumen nebeneinander, mit unterschiedlich vielen Tagen und anderen Marktphasen. Ein Unterschied zwischen den Modellen wäre dann nicht vom Unterschied zwischen den Zeiträumen zu trennen.

### Entscheidung

- Im Modellvergleich (Issues #135 und #49) werden alle Modelle einer Reihe auf ihren gemeinsamen Prognosetagen ausgewertet, für QLIKE und MSE ebenso wie für den VaR- und ES-Backtest. Gemeinsame Tage sind die Tage, an denen jedes Modell eine Prognose hat: mit GARCH ab Tag 501, ohne GARCH ab Tag 251. Für den Modellvergleich ersetzt das den ersten Punkt von G5.
- Der Backtest der Baseline ab Tag 251 aus M2 (Issue #94) bleibt unverändert und wird weiter veröffentlicht. Ein Regressionstest hält seine Ergebnisse auf synthetischen Daten fest.
- Je Modell werden nur Normal-VaR und -ES ausgewertet, weil sie allein σ_t brauchen. Die historische Simulation hat kein Volatilitätsmodell und bleibt im Backtest aus M2.
- Die Bund-Referenz wird zusätzlich auf ihren eigenen Handelstagen zwischen dem ersten und dem letzten gemeinsamen Tag der grünen Anleihe ausgewertet, mit den Prognosen aus dem Lauf über ihre volle Historie (G5).
- Die Spanne von α + β in den GARCH-Kennzahlen bezieht sich auf die verwendeten, also konvergierten Schätzungen.

### Konsequenzen

- Positiv: Alle Zahlen einer Reihe im Modellvergleich beziehen sich auf dieselben Tage; Unterschiede gehen auf die Modelle zurück, nicht auf den Zeitraum.
- Negativ: Für Baseline und EWMA entfallen im Modellvergleich die Tage 251 bis 500. Beim Anleihepaar sinkt die Teststärke bei 95 % dadurch von 0,96 beziehungsweise 0,97 auf 0,92 beziehungsweise 0,93; bei 99 % bleibt sie mit 0,37 beziehungsweise 0,38 praktisch gleich (0,36 und 0,37 bei 1.338 und 1.342 Tagen), weil sich die Annahmebereiche in ganzen Überschreitungen verschieben (Tabelle „Stichproben und Teststärke“ der Ergänzung vom 03.12.2026).
- Die Ergebnisse der Baseline im Modellvergleich weichen von denen im Backtest aus M2 ab. Der Report kennzeichnet beide Zeiträume (Issue #49).

### Folgeänderungen

- Kopfzeile: Eintrag unter „Geändert“.

## Quellen

- Kupiec, P. (1995): Techniques for verifying the accuracy of risk measurement models. *Journal of Derivatives* 3(2), 73–84.
- Christoffersen, P. (1998): Evaluating interval forecasts. *International Economic Review* 39(4), 841–862.
- Basel Committee on Banking Supervision (1996): [Supervisory framework for the use of "backtesting" in conjunction with the internal models approach to market risk capital requirements](https://www.bis.org/publ/bcbs22.htm).
- Kaszyński, D., Kamiński, B., Pankratz, B. (2020): Assessment of the size of VaR backtests for small samples. *Przegląd Statystyczny* 67(2), 114–151. [https://doi.org/10.5604/01.3001.0014.5726](https://doi.org/10.5604/01.3001.0014.5726).
- Patton, A. J. (2011): Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics* 160(1), 246–256. [https://doi.org/10.1016/j.jeconom.2010.03.034](https://doi.org/10.1016/j.jeconom.2010.03.034).
- Acerbi, C., Székely, B. (2014): [Backtesting Expected Shortfall](https://www.msci.com/documents/10199/22aa9922-f874-4060-b77a-0f0e267a489b). MSCI.
- Bollerslev, T. (1986): Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics* 31(3), 307–327.
- Hwang, S., Valls Pereira, P. L. (2006): Small sample properties of GARCH estimates and persistence. *European Journal of Finance* 12(6–7), 473–494. [https://doi.org/10.1080/13518470500039436](https://doi.org/10.1080/13518470500039436)
- Lamoureux, C. G., Lastrapes, W. D. (1990): Persistence in variance, structural change, and the GARCH model. *Journal of Business & Economic Statistics* 8(2), 225–234.
- Sheppard, K.: `arch` – ARCH models in Python. [https://github.com/bashtage/arch](https://github.com/bashtage/arch)