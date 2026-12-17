# Methodik des climate-risk-trackers

## 1. Datenbasis und Renditeberechnung

**Log-Renditen** (`metrics.py`, `log_returns`, ADR-0010 E1; Tests: `tests/analysis/test_metrics.py`)

Für die grüne Bundesanleihe 0 % 2030 und ihren konventionellen Zwilling werden die Tagesrenditen aus den Bundesbank-Kursen als Log-Renditen berechnet:

$$
r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)
$$

Log-Renditen lassen sich über mehrere Tage addieren, während einfache Renditen miteinander multipliziert werden müssen. Die Vergleichbarkeit über den gesamten Zeitraum ist eingeschränkt, weil die Restlaufzeit von etwa zehn auf unter vier Jahre sinkt und damit auch Duration und Zinssensitivität abnehmen.

**Renditen aus Spot-Rates** (`zero_coupon_returns`, ADR-0010 E2; Tests: `tests/analysis/test_metrics.py`)

Aus der fünfjährigen Bundesbank-Referenzreihe (BBSIS, ab 1997) wird eine synthetische Nullkuponanleihe mit konstanter Restlaufzeit von fünf Jahren konstruiert. Ihre Tagesrendite wird näherungsweise aus dem laufzeitbezogenen Ertrag und der Kursveränderung infolge der Spot-Rate-Änderung berechnet:

$$
r_t \approx \ln(1+y_{t-1})\,\Delta - T\left[\ln(1+y_t) - \ln(1+y_{t-1})\right]
$$

Dabei gelten $T=5$ und $\Delta=1/252$; die Verzinsung erfolgt jährlich und der Roll-down wird vernachlässigt. Die rund 7.400 Beobachtungen machen diese Reihe zur wichtigsten Validierungsgrundlage. Sie ist allerdings kein handelbares Wertpapier, und die Veröffentlichung der Spot-Rate mit zwei Nachkommastellen führt zu groben Tagesrenditen.

**Informationsstand** (ADR-0008; Test: `test_changing_returns_from_t_keeps_forecasts_up_to_t`)

Für Prognosen am Tag $t$ werden ausschließlich Informationen bis zum vorherigen Handelstag $t-1$ verwendet, um Look-ahead-Bias zu vermeiden. Die Reproduzierbarkeit der Bundesbank-Hauptreihen stützt sich auf eine committete Adressliste, Prüfsummen und einen gemeinsamen Datenstichtag. Lokale Snapshots existieren nur für die EZB-Reihen; spätere Änderungen historischer Bundesbank-Werte werden damit nicht erkannt.

## 2. Beschreibende Risikokennzahlen

**Volatilität und maximaler Drawdown** (`metrics.py`, ADR-0009 E6; Tests: `tests/analysis/test_metrics.py`)

Die Volatilität misst die Schwankungsintensität der Tagesrenditen und wird mit $\sqrt{252}$ annualisiert. Diese Hochrechnung setzt insbesondere unkorrelierte Tagesrenditen und ein hinreichend stabiles Varianzniveau voraus. Der maximale Drawdown misst den größten Rückgang des kumulierten Anlagewerts gegenüber einem vorherigen Höchststand und ergänzt damit die Volatilität um die Betrachtung tatsächlicher Verlustphasen. Seine Schwäche ist, dass er ein einzelner pfadabhängiger Extremwert ist und stark vom gewählten Beobachtungszeitraum abhängt.

## 3. Risikoprognose (M2)

**Walk-forward mit rollierendem 250-Tage-Fenster** (`backtest.py`, ADR-0008 E1 und ADR-0009 E7; Test: `test_changing_returns_from_t_keeps_forecasts_up_to_t`)

Die Prognosen werden täglich auf Basis der jeweils letzten 250 Handelstage berechnet, wobei ausschließlich Informationen bis $t-1$ einfließen. Das Fenster entspricht ungefähr einem Handelsjahr und die historische Volatilität daraus bildet die Baseline. Ein kürzeres Fenster reagiert schneller auf Marktveränderungen, ist aber anfälliger für Einzelbeobachtungen; ein längeres Fenster liefert stabilere Schätzungen, kann Regimewechsel jedoch verzögert erfassen. Der Test prüft, dass Änderungen der Renditen ab dem Prognosetag frühere Prognosen nicht verändern.

**Historischer VaR und Expected Shortfall** (`risk.py`, ADR-0009 E1/E5; Tests: `tests/analysis/test_risk.py`)

Der historische Value at Risk ist das empirische Verlustquantil: Der Verlust wird mit Wahrscheinlichkeit $\alpha$ nicht überschritten. Bei $n$ Beobachtungen wird die Position mit $k=\lceil n\alpha\rceil$ und `inverted_cdf` ohne Interpolation bestimmt. Bei 250 Beobachtungen und 99 % Konfidenzniveau entspricht dies dem drittgrößten Verlust. Der Expected Shortfall ergänzt den VaR um den durchschnittlichen Verlust jenseits dieser Schwelle. Beide Kennzahlen setzen voraus, dass die zukünftige Verlustverteilung derjenigen des historischen Fensters ähnelt; insbesondere der 99-%-VaR reagiert empfindlich auf einzelne Extrembeobachtungen.

**Normal-VaR und Normal-ES mit Mittelwert null** (`risk.py`, ADR-0009, Ergänzung G3; Tests: `tests/analysis/test_risk.py`)

Alternativ werden VaR und ES unter Annahme normalverteilter Tagesrenditen mit einem Mittelwert von null berechnet:

$$
\mathrm{VaR}_\alpha = z_\alpha\,\sigma
$$

$$
\mathrm{ES}_\alpha = \sigma\,\frac{\varphi(z_\alpha)}{1-\alpha}
$$

Der Mittelwert wird auf null gesetzt, weil der durchschnittliche Tagesertrag gegenüber den täglichen Schwankungen gering ist. Dadurch verwenden Baseline, EWMA und GARCH dieselbe Mittelwertannahme. Der Backtest-Report weist den Normal-VaR bei 99 % in allen untersuchten Zeilen als abgelehnt aus; die historische Simulation besteht dagegen den Kupiec-Test bei der grünen Anleihe und ihrem Zwilling. Auch beim ES zeigt der Report eine Unterschätzung, allerdings nicht ausschließlich bei der Normalverteilung: Die 16 Vergleichszeilen umfassen auch die historische Simulation. Bei der grünen Anleihe auf 99-%-Niveau stehen beispielsweise 1,00 % Schätzung einem Vergleichswert von 1,12 % gegenüber. Der Report bezeichnet diesen ES-Vergleich ausdrücklich als beschreibend und nicht als statistischen Test. Der Befund spricht daher für eine zu niedrige Risikoschätzung der 250-Tage-Baseline, ohne die Normalverteilungsannahme allein als Ursache zu identifizieren.

**EWMA – Exponentially Weighted Moving Average** (`volatility_models.py`, `EWMAVolatility`, `EWMA_DECAY`, ADR-0009 E7 und Betrachtete Alternativen; Tests: `tests/analysis/test_volatility_models.py`, `tests/analysis/test_backtest.py`)

EWMA prognostiziert die bedingte Varianz, indem jüngere Renditebeobachtungen stärker gewichtet werden als ältere. Im Unterschied zur historischen Volatilität mit Gleichgewichtung nimmt der Einfluss vergangener Beobachtungen exponentiell ab.

Die Varianzprognose für Zeitpunkt $t$ basiert auf den letzten 250 Renditebeobachtungen:

$$
\hat h_t = \sum_{i=1}^{250} w_i\, r_{t-i}^2
$$

Die Gewichte werden durch den Glättungsparameter $\lambda$ bestimmt und auf eins normiert:

$$
w_i = \frac{(1-\lambda)\,\lambda^{i-1}}{1-\lambda^{250}}
$$

EWMA rechnet mit einem bedingten Mittelwert von null, während die historische Volatilitäts-Baseline den Mittelwert des Schätzfensters abzieht. Der Unterschied ist empirisch gering: Das Verhältnis der Baseline-Varianz zur Varianz mit Mittelwert null liegt im Median bei 1,001 bis 1,002 und im Minimum bei 0,958 (Bund-Referenz, März 2003) beziehungsweise 0,975 (Anleihepaar, Juni 2022) (ADR-0009, „Betrachtete Alternativen“).

Für die Modellkonfiguration wird $\lambda=0{,}94$ verwendet. Das Gewicht einer Beobachtung halbiert sich damit nach rund 11 Handelstagen:

$$
t_{1/2} = \frac{\ln(0{,}5)}{\ln(0{,}94)} \approx 11{,}2
$$

Ein niedrigerer Lambda-Wert führt zu einer schnelleren Reaktion auf neue Renditebewegungen, ein höherer Wert zu einer stärkeren Glättung. Obwohl das Modell auf 250 Beobachtungen begrenzt ist, ist der Einfluss älterer Renditen vernachlässigbar: Bei $\lambda=0{,}94$ entfällt auf alle Beobachtungen außerhalb des Fensters zusammen nur ein Gewicht von ungefähr $2\cdot10^{-7}$.

EWMA reagiert auf Volatilitätsschocks, ohne dass die Gewichte laufend neu geschätzt werden müssen. Es besitzt jedoch keinen eigenständigen langfristigen Varianzparameter. In der GARCH-Darstellung entspricht diese Eigenschaft dem Grenzfall:

$$
\omega=0,\qquad \alpha+\beta=1
$$

Eine Sensitivitätsanalyse alternativer Lambda-Werte ist nach v0.1 vorgesehen (ADR-0009, offene Punkte). Die Auswahl eines Lambda-Wertes darf dabei ausschließlich anhand von Daten vor dem Auswertungszeitraum erfolgen, damit der Modellvergleich nicht durch eine Optimierung auf den Bewertungsdaten verzerrt wird.

**GARCH(1,1) – Generalized Autoregressive Conditional Heteroskedasticity** (volatility_models.py, GARCHVolatility, estimate_garch, ADR-0009, Ergänzung vom 03.12.2026, G1–G7; Tests: tests/analysis/test_volatility_models.py, tests/analysis/test_backtest.py)

GARCH(1,1) prognostiziert die bedingte Varianz anhand vergangener Renditeschocks und der vorherigen Varianzschätzung:

$$
h_t = \omega + \alpha\,r_{t-1}^{2} + \beta\,h_{t-1}
$$

Dabei beschreibt $\alpha$ den Einfluss des letzten Renditeschocks und $\beta$ das Fortwirken der vorherigen Varianz. Die Summe $\alpha+\beta$ wird als Persistenz bezeichnet: Je näher sie an eins liegt, desto langsamer klingt der Einfluss eines Schocks ab. Anders als EWMA besitzt GARCH bei $\alpha+\beta<1$ ein langfristiges Varianzniveau, zu dem die Prognose zurückkehrt:

$$
\bar h = \frac{\omega}{1-\alpha-\beta}
$$

Die Parameter $\omega$, $\alpha$ und $\beta$ werden durch Maximum-Likelihood-Schätzung mit der Python-Bibliothek arch bestimmt. Verwendet werden eine Nullannahme für den bedingten Mittelwert und normalverteilte Innovationen. Die erste Schätzung erfolgt nach 500 Renditebeobachtungen, um bei kleinen Stichproben unzuverlässige Schätzungen zu vermeiden (Hwang und Valls Pereira, 2006); danach wächst das Schätzfenster. Die Parameter werden am ersten Handelstag jedes Monats neu geschätzt, die Varianz dazwischen täglich fortgeschrieben. Renditen werden für die Schätzung mit 100 skaliert und die Prognose anschließend durch $10^4$ zurückskaliert. Bei nicht konvergierten Schätzungen werden die zuletzt konvergierten Parameter weiterverwendet; Randlösungen werden dagegen verwendet und gezählt. Alle Schätzungen berücksichtigen ausschließlich Renditen bis zum jeweiligen Prognosezeitpunkt $t-1$ (ADR-0008).

Beim lokalen Abgleich bis zum 30.11.2026 entstanden für die Bundesbank-Referenzreihe 6.941 Prognosen aus 328 Schätzungen. Für die grüne Bundesanleihe waren es 1.088 Prognosen aus 52 Schätzungen, für den konventionellen Zwilling 1.092 Prognosen aus ebenfalls 52 Schätzungen. Bei der Bundesbank-Referenz lag $\alpha+\beta$ zwischen 0,969 und 0,999, ohne Randlösungen. Beim Anleihepaar lag der Wert durchgehend nahe eins (grüne Anleihe: 0,994–1,000; Zwilling: 0,995–1,000), in 15 beziehungsweise 16 von 52 Schätzungen über der Randgrenze von 0,999. Bei der grünen Anleihe wurden 15 Randlösungen erfasst, darunter eine nicht konvergierte Schätzung; 14 Randlösungen wurden tatsächlich verwendet. Beim Zwilling waren es 16 Randlösungen. Die hohe geschätzte Persistenz beim Anleihepaar ist vorsichtig zu interpretieren: Verschiebungen des Varianzniveaus können im GARCH-Modell eine scheinbar hohe Persistenz erzeugen (Lamoureux und Lastrapes, 1990).

Weitere Grenzen sind die angenommene Normalverteilung und die geringe Zahl von 52 Schätzungen beim Anleihepaar. Eine Student-t-Verteilung ist nach v0.1 zu prüfen (ADR-0009, offene Punkte). Als weitere Erweiterung ist ein Risikofaktor-Ansatz vorgesehen (ADR-0009, offene Punkte), der die Zinsänderungsvolatilität mit der aktuellen Duration verbindet und damit die veränderliche Zinssensitivität der Anleihen berücksichtigt.

## 4. Validierung der Prognosen

**Kupiec-, Christoffersen- und Conditional-Coverage-Test** (`var_backtest.py`, ADR-0009 E2; Tests: `tests/analysis/test_var_backtest.py`)

Der Kupiec-Test prüft, ob die beobachtete Überschreitungsquote der erwarteten Quote entspricht. Der Christoffersen-Test prüft, ob Überschreitungen zeitlich unabhängig auftreten; Conditional Coverage verbindet beide Anforderungen. Dass die Prüfungen unterschiedliche Ergebnisse liefern können, zeigt der grüne Normal-VaR bei 95 %: 66 beobachtete Überschreitungen liegen nahe an den erwarteten 66,9, dennoch wird die Unabhängigkeit mit $p=0{,}005$ abgelehnt. Die Überschreitungen treten somit gehäuft auf, obwohl die Gesamtquote stimmt. Die Teststärke beträgt bei 1.338 Backtest-Tagen für die grüne Anleihe, einem Signifikanzniveau von 5 % und einer Gegenhypothese mit 1,5-facher Überschreitungsrate rund 0,36; der Annahmebereich umfasst 7 bis 21 Überschreitungen.

**Basel-Ampel** (`var_backtest.py`, Funktion `traffic_light`, ADR-0009; Backtest-Report)

Die Basel-Ampel ordnet die Überschreitungen der letzten 250 Handelstage bei einem 99-%-VaR ein: grün bei höchstens vier, gelb bei fünf bis neun und rot ab zehn Überschreitungen. Die Grenzen orientieren sich an der aufsichtlichen Backtesting-Ampel des Basler Ausschusses (1996). Im Projekt dient sie ausschließlich als beschreibender Kontext, da sie weder die zeitliche Unabhängigkeit noch die statistische Güte der Risikoprognose umfassend prüft. Sie ersetzt daher keinen formalen Backtest.

**Quelle:** Basler Ausschuss für Bankenaufsicht (1996): *Supervisory framework for the use of “backtesting” in conjunction with the internal models approach to market risk capital requirements*. [bis.org/publ/bcbs22.htm](https://www.bis.org/publ/bcbs22.htm)

## 5. Modellvergleich (M3)

**Bewertungsfunktionen für Varianzprognosen** (`losses.py`, `qlike`, `mse`, `compare`, ADR-0009 E4; Tests: `tests/analysis/test_losses.py`)

QLIKE ist das Hauptkriterium für den Vergleich der Varianzprognosen. Der mittlere quadratische Fehler (MSE) wird ergänzend als alternatives Bewertungskriterium ausgewiesen. Beide Funktionen vergleichen die prognostizierte bedingte Varianz $\hat h_t$ mit dem Quadrat der beobachteten Rendite $r_t^2$, das als Proxy für die nicht direkt beobachtbare bedingte Varianz dient (Patton, 2011; ADR-0009 E4).

Die tagesbezogenen Verlustfunktionen lauten:

$$
\mathrm{QLIKE}_t = \frac{r_t^2}{\hat h_t} + \ln(\hat h_t)
$$

$$
\mathrm{MSE}_t = (r_t^2 - \hat h_t)^2
$$

Die Wahl von QLIKE als Hauptkriterium begründet sich durch seine asymmetrische Bestrafung von Prognosefehlern: Eine Unterschätzung der Varianz wird stärker bestraft als eine Überschätzung. Wenn die prognostizierte Varianz $\hat h_t$ gegen null geht, wächst der Term $r_t^2/\hat h_t$ unbegrenzt. Bei einer Überschätzung steigt dagegen nur der logarithmische Term $\ln(\hat h_t)$. Diese Gewichtung ist für Risikomodelle sinnvoll, da eine zu niedrige Risikoprognose problematischer ist als eine entsprechend hohe. Der MSE gewichtet Abweichungen dagegen symmetrisch und bestraft große Fehler quadratisch. Er ergänzt QLIKE daher um eine andere Perspektive auf die Prognosegüte.

Beide Bewertungsfunktionen ergeben trotz des verrauschten Proxys $r_t^2$ im Erwartungswert dieselbe Rangfolge von Prognosemodellen  wie eine Bewertung anhand der wahren bedingten Varianz (Patton, 2011; ADR-0009 E4). Voraussetzung dafür ist, dass der Proxy bedingt erwartungstreu ist: Der Erwartungswert von $r_t^2$ gegeben die bis $t-1$ verfügbare Information entspricht der wahren bedingten Varianz. Dies gilt bei einem bedingten Mittelwert von null. Das entspricht der Nullmittelwertannahme bei der Normal-VaR-Berechnung. Die Rangfolge ist jedoch nicht für jede endliche Stichprobe garantiert; aufgrund der Streuung des Proxys kann sie empirisch abweichen. Ein Diebold-Mariano-Test zur statistischen Prüfung von Verlustdifferenzen ist in ADR-0009 als offener Punkt vorgesehen.

Für den Modellvergleich wird der mittlere Verlust $L$ über die gemeinsamen Prognosetage der jeweils verglichenen Modelle berechnet. Damit beruhen beide Verlustwerte auf denselben Beobachtungstagen. `compare` und der Report in #49 weisen die Verbesserung als Differenz zwischen dem mittleren Verlust der Baseline und dem des Modells aus:

$$
\mathrm{Improvement} = L_{\text{Baseline}} - L_{\text{Modell}}
$$

Ein positiver Wert bedeutet, dass das Modell einen geringeren mittleren Verlust als die Baseline erzielt und damit besser abschneidet. Ein negativer Wert bedeutet eine Verschlechterung.

## 6. Grüne Prämie (M3)

**Renditedifferenz grüner Bundeswertpapiere zu ihren Zwillingen** (`green_premium.py`, `green_premium`, `check_pairs`, `premium`; Zuordnung `quellen/gruene_zwillinge.toml`; ADR-0010 E4, Ergänzungen vom 03.12. und 15.12.2026; Tests: `tests/analysis/test_green_premium.py`, `tests/data/test_green_twins.py`)

$$
\text{Prämie}_t =
\left(y^{\text{grün}}_t-y^{\text{Zwilling}}_t\right)\cdot 100
$$

**Zweck**

Die Renditedifferenz misst den Renditeabstand zwischen einer grünen Bundesanleihe und ihrer konventionellen Zwillingsanleihe in Basispunkten. Ein negativer Wert bedeutet, dass die grüne Anleihe eine niedrigere Rendite aufweist; dies wird als grüne Prämie bezeichnet.

Der Vergleich erfolgt zwischen Zwillingen desselben Emittenten mit gleichem Kupon und gleicher Fälligkeit. Damit sind Kredit-, Zins- und Laufzeitrisiko möglichst weitgehend vergleichbar. Renditen werden mit Renditen verglichen, nicht Kurse mit Kursen. Dadurch lässt sich die Differenz auch über Paare mit unterschiedlichen Kupons und Laufzeiten hinweg vergleichen. Außerdem entspricht die Renditedifferenz der in der Literatur verwendeten Messgröße. Der gleiche Kupon geht in beide Renditeberechnungen ein und wird so nicht als eigener Unterschied ausgewertet.

**Annahme**

Beide Renditen beruhen auf den Referenzkursen der Bundesbank um die Mittagszeit desselben Handelstags. Damit beziehen sich die Werte auf denselben Bewertungszeitpunkt und dieselbe Datenquelle. Die Zwillingspaare werden anhand von Kupon und Fälligkeit bestimmt. Ihre Zuordnung erfolgt über die ISINs in `quellen/gruene_zwillinge.toml`; Kupon und Fälligkeit werden beim Einlesen geprüft. Fehlende oder widersprüchliche Zuordnungen führen zu einem Fehler, bei dem das Skript abbricht.

**Ein-Jahres-Grenze**

Ein Beobachtungstag wird aus den Kennzahlen ausgeschlossen, wenn er nach dem Datum liegt, das sich aus der Fälligkeit abzüglich eines Kalenderjahres ergibt. Bei genau einem Jahr Restlaufzeit bleibt der Tag eingeschlossen. Die betroffenen Tage werden weiterhin gezählt, im Report ausgewiesen und im Zeitverlauf grau dargestellt; sie gehen lediglich nicht in die Kennzahlen ein.

Bei sehr kurzen Restlaufzeiten reagiert die berechnete Rendite stärker auf Kursänderungen. Zudem können Geldmarkteffekte und die abnehmende Duration den Vergleich beeinflussen. Die Grenze ist vor der Auswertung einheitlich festgelegt, damit sie nicht nachträglich anhand der Ergebnisse gewählt wird.

**Schwäche**

Auch bei gleichem Emittenten, Kupon und gleicher Fälligkeit können sich die Zwillinge in Liquidität und Emissionsvolumen unterscheiden. Unterschiede in der Nachfrage nach sicheren und liquiden Papieren sowie in der Nutzung als Sicherheit können ebenfalls die Renditedifferenz beeinflussen. Die Prämie ist deshalb kein isoliertes Maß für die Zahlungsbereitschaft für grüne Anleihen.

Laufzeit und Beobachtungszeitraum verändern sich teilweise gleichzeitig. Ein beobachteter Zusammenhang zwischen Restlaufzeit und Prämie lässt sich daher nicht eindeutig als Laufzeiteffekt interpretieren. Außerdem enthält die Quelle bekannte Fehler mit vertauschten Werten zwischen grünem Papier und Zwilling. Diese werden in Issue #138 beim Einlesen anhand einer dokumentierten Fehlerliste korrigiert; bis dahin können einzelne Tageswerte und Extremwerte betroffen sein.

## 7. Zinssensitivität (M3)

**Empirische Zinssensitivität einer Bundesanleihe gegenüber der Fünfjahresrate** (`interest_sensitivity.py`, `fit`, `remaining_maturity_years`, `compare_with_duration`; ADR-0010 E3, ADR-0008 E1; Tests: `tests/analysis/test_interest_sensitivity.py`)

$$
r_m = a + b \cdot \Delta y_m + e_m
$$

Dabei bezeichnet $r_m$ die monatliche Log-Rendite der Anleihe und $\Delta y_m$ die Veränderung der Fünfjahresrate in Prozentpunkten. Die Steigung $b$ gibt an, um wie viel sich die monatliche Log-Rendite im Mittel verändert, wenn die Fünfjahresrate um einen Prozentpunkt steigt.

**Zweck**

Die Regression misst die empirische Zinssensitivität der Anleihe. Aus der Steigung folgt die implizite Duration $-100\cdot b$ in Jahren. Ein negativer Wert von $b$ bedeutet, dass steigende Zinsen mit fallenden Anleihekursen einhergehen. Die Analyse dient der Erklärung historischer Renditen, nicht der Prognose.

**Begründung des Vergleichs mit −D/100**

Für einen Nullkupon mit stetiger Verzinsung gilt:

$$
\ln(P)=-T\cdot y
$$

Bei einer kleinen Zinsänderung folgt näherungsweise:

$$
\Delta\ln(P)\approx -T\cdot\Delta y
$$

Für einen Nullkupon entspricht die Duration der Restlaufzeit $T$. Da $T$ im Untersuchungszeitraum sinkt, wird ihr Mittelwert $D$ als Vergleichswert verwendet. Da die Zinsänderung in Prozentpunkten gemessen wird, ergibt sich als theoretischer Vergleichswert $-D/100$. Die empirische Steigung $b$ wird mit diesem Wert verglichen.

**Restlaufzeit**

Die Restlaufzeit wird jeweils zum Monatsende des Vormonats bestimmt. Sie entspricht damit der Restlaufzeit zu Beginn des Monats, für den die Anleiherendite berechnet wird.

**Standardfehler und Inferenz**

HC1-Standardfehler sind der Hauptausweis. Sie berücksichtigen eine mögliche Heteroskedastizität der Residuen, die unter anderem durch die im Zeitverlauf sinkende Restlaufzeit und Duration entstehen kann. Klassische Standardfehler werden ergänzend zum Vergleich ausgewiesen.

Die 95-%-Konfidenzintervalle werden mit dem Normalquantil 1,96 berechnet. Bei 72 Freiheitsgraden beträgt das entsprechende t-Quantil rund 1,99. Newey-West-Standardfehler werden nicht verwendet: Die beobachtete Autokorrelation erster Ordnung ist mit −0,16 bei 74 Monaten gering; der grobe Orientierungsbereich liegt bei ±0,23. Eine zusätzliche Wahl der Lag-Länge würde eine weitere Modellierungsentscheidung erfordern.

**Implementierung und Tests**

Die lineare Regression wird mit NumPy in geschlossener Form berechnet. Dafür ist keine zusätzliche Bibliotheksabhängigkeit erforderlich. Die Formeln werden anhand eines von Hand berechneten Beispiels getestet. Zusätzlich wurde die Implementierung einmalig lokal mit `statsmodels` abgeglichen; `statsmodels` ist keine Projektabhängigkeit.

**Annahme**

Die Rendite der Anleihe reagiert näherungsweise so, als würde sich die Fünfjahresrate parallel zur für die Anleihe relevanten Zinskurve bewegen. Die Regression verwendet damit einen einzelnen Zinsfaktor mit fester Laufzeit als Näherung für die tatsächlichen Kurvenbewegungen.

**Schwächen**

Die Fünfjahresrate bildet die Zinsbewegung einer Anleihe mit im Untersuchungszeitraum etwa zehn bis vier Jahren Restlaufzeit nur näherungsweise ab. Zudem beruht die EZB-Kurve auf AAA-Staatsanleihen des Euroraums und nicht allein auf Bundeswertpapieren. Die Regression schätzt eine einzige Steigung über einen Zeitraum, in dem sich die Restlaufzeit und damit die Duration verändern. Die Stichprobe umfasst 74 Monatsbeobachtungen. Eine zeitlich veränderliche oder durationsgewichtete Zinssensitivität wird in dieser Analyse nicht geschätzt.