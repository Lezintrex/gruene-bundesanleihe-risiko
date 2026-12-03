# ADR-0009: Backtesting von VaR-, ES- und Volatilitätsprognosen

- **Status:** vorgeschlagen
- **Datum:** 2026-11-30
- **Bezug:** Issue #46
- **Geändert:** 2026-12-01 (Stichproben und Teststärke für die neuen Reihen, ADR-0010)

## Kontext

Die im Projekt verwendeten Risikomodelle sollen anhand historischer Daten systematisch bewertet werden. Dafür müssen sowohl die Güte der Verlustprognosen als auch die Qualität der Volatilitätsprognosen untersucht werden.

Dieses ADR legt fest, welche Verfahren in Version 0.1 für das Backtesting verwendet werden, wie die Ergebnisse zu interpretieren sind und welche Einschränkungen bei der Aussagekraft berücksichtigt werden müssen.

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

## Betrachtete Alternativen

| Alternative | Bewertung |
|---|---|
| Student-t-Verteilung | In Version 0.1 nicht umgesetzt. Die Freiheitsgrade müssten zusätzlich geschätzt werden; außerdem wäre SciPy als neue Abhängigkeit erforderlich. Die historische Simulation dient zunächst als verteilungsfreie Gegenprobe. |
| Acerbi-Székely-Test | In Version 0.1 nicht umgesetzt. Bei der geringen Zahl erwarteter Überschreitungen, insbesondere bei GRON und 99 %, wird der ES zunächst deskriptiv bewertet. |
| Kupiec auf 250-Tage-Fenstern | Nicht verwendet. Die χ²-Näherung weist bei 250 Beobachtungen und 99 % eine tatsächliche Fehlerwahrscheinlichkeit 1. Art von 9,5 % statt 5 % auf. |
| Ampel als Test | Abgelehnt. Die Basel-Ampel wird nur als beschreibender Kontext für den 99-%-VaR über 250 Handelstage ausgewiesen und ersetzt keinen statistischen Test. |
| MSE auf der Volatilität statt auf der Varianz | Nicht verwendet. Die Bewertung erfolgt auf der Varianzskala, damit die Verlustfunktion zur verwendeten Varianzprognose und zum quadrierten Rendite-Proxy passt. |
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

## Quellen

- Kupiec, P. (1995): Techniques for verifying the accuracy of risk measurement models. *Journal of Derivatives* 3(2), 73–84.
- Christoffersen, P. (1998): Evaluating interval forecasts. *International Economic Review* 39(4), 841–862.
- Basel Committee on Banking Supervision (1996): [Supervisory framework for the use of "backtesting" in conjunction with the internal models approach to market risk capital requirements](https://www.bis.org/publ/bcbs22.htm).
- Kaszyński, D., Kamiński, B., Pankratz, B. (2020): Assessment of the size of VaR backtests for small samples. *Przegląd Statystyczny* 67(2), 114–151. [https://doi.org/10.5604/01.3001.0014.5726](https://doi.org/10.5604/01.3001.0014.5726).
- Patton, A. J. (2011): Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics* 160(1), 246–256. [https://doi.org/10.1016/j.jeconom.2010.03.034](https://doi.org/10.1016/j.jeconom.2010.03.034).
- Acerbi, C., Székely, B. (2014): [Backtesting Expected Shortfall](https://www.msci.com/documents/10199/22aa9922-f874-4060-b77a-0f0e267a489b). MSCI.