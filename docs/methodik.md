# Methodik des climate-risk-trackers

## 1. Datenbasis und Renditeberechnung

**Log-Renditen** (`metrics.py`, `log_returns`, ADR-0010 E1; Tests: `tests/analysis/test_metrics.py`)

Für die grüne Bundesanleihe 0 % 2030 und ihren konventionellen Zwilling werden die Tagesrenditen aus den Bundesbank-Kursen als Log-Renditen berechnet:

$$
r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)
$$

Log-Renditen lassen sich über mehrere Tage addieren, während einfache Renditen miteinander multipliziert werden müssen. Die Vergleichbarkeit über den gesamten Zeitraum ist eingeschränkt, weil die Restlaufzeit von etwa zehn auf unter vier Jahre sinkt und damit auch Duration und Zinssensitivität abnehmen. Alternativ könnten einfache Renditen verwendet werden; bei den kleinen täglichen Kursänderungen unterscheiden sich beide Maße jedoch nur geringfügig.

**Renditen aus Spot-Rates** (`zero_coupon_returns`, ADR-0010, „Ausgewählte Datenreihen“ und „Betrachtete Alternativen“; Tests: `tests/analysis/test_metrics.py`)

Aus der fünfjährigen Bundesbank-Referenzreihe (BBSIS, ab 1997) wird eine synthetische Nullkuponanleihe mit konstanter Restlaufzeit von fünf Jahren konstruiert. Ihre Tagesrendite wird näherungsweise aus dem laufzeitbezogenen Ertrag und der Kursveränderung infolge der Spot-Rate-Änderung berechnet:

$$
r_t \approx \ln(1+y_{t-1})\,\Delta - T\left[\ln(1+y_t) - \ln(1+y_{t-1})\right]
$$

Dabei gelten $T=5$ und $\Delta=1/252$; die Verzinsung erfolgt jährlich und der Roll-down wird vernachlässigt. Die rund 7.400 Beobachtungen machen diese Reihe zur wichtigsten Validierungsgrundlage. Sie ist allerdings kein handelbares Wertpapier, und die Veröffentlichung der Spot-Rate mit zwei Nachkommastellen führt zu groben Tagesrenditen. Alternativ hätte die EZB-Zinskurve verwendet werden können. Sie wurde verworfen, weil ihre Werte später am Tag gemessen werden und die Korrelation mit der Bundesbank-Reihe am selben Tag nur 0,60 beträgt. Zudem basiert sie auf einem anderen Emittentenkorb. Die Bundesbank-Reihe passt dagegen hinsichtlich Emittent und Mittagszeitpunkt zum Anleihepaar (ADR-0010, „Ausgewählte Datenreihen“ und „Betrachtete Alternativen“).

**Monatsendwerte** (`monthly.py`, `month_end_values`, `monthly_log_returns`, `monthly_changes`, ADR-0006; Tests: `tests/analysis/test_monthly.py`)

Ein Monatsendwert ist die letzte Beobachtung eines Monats, sofern sie höchstens sieben Kalendertage vor dessen Ende liegt (`MAX_DAYS_BEFORE_MONTH_END = 7`); sie wird dem Monatsende zugeordnet. Liegt keine Beobachtung innerhalb dieses Zeitfensters, wird kein Monatswert ausgegeben; es wird weder vorwärts aufgefüllt noch interpoliert. Für einen Monat, dessen letzter Kalendertag nach dem Datenstand liegt, wird ebenfalls kein Monatswert ausgegeben. Renditen und Zinsänderungen werden nur zwischen unmittelbar aufeinanderfolgenden Monaten mit vorhandenen Werten berechnet. Die einheitliche Sieben-Tage-Regel führt Bundesbank-Kurse und EZB-Zinskurve trotz unterschiedlicher Beobachtungs- und Handelskalender zusammen, ohne je Datenreihe einen eigenen Kalender zu benötigen (ADR-0006). Als Grenze bildet der Monatsendwert nur eine Momentaufnahme ab; untermonatliche Bewegungen gehen verloren. Zudem können die Bundesbank- und EZB-Werte trotz gleicher Monatszuordnung zu unterschiedlichen Tageszeiten erhoben worden sein.

**Informationsstand** (ADR-0008; Test: `tests/analysis/test_backtest.py`, `test_changing_returns_from_t_keeps_forecasts_up_to_t`)

Für Prognosen am Tag $t$ werden ausschließlich Informationen bis zum vorherigen Handelstag $t-1$ verwendet, um Look-ahead-Bias zu vermeiden. Die Reproduzierbarkeit der Bundesbank-Hauptreihen stützt sich auf eine committete Adressliste, Prüfsummen und einen gemeinsamen Datenstichtag. Lokale Snapshots existieren nur für die EZB-Reihen; spätere Änderungen historischer Bundesbank-Werte werden damit nicht erkannt. Eine Verwendung von Informationen desselben Handelstags wäre zwar zeitnäher, könnte aber Daten einbeziehen, die zum Prognosezeitpunkt noch nicht verfügbar waren.

## 2. Beschreibende Risikokennzahlen

**Volatilität und maximaler Drawdown** (`metrics.py`, ADR-0009 E6; Tests: `tests/analysis/test_metrics.py`)

Die Volatilität misst die Schwankungsintensität der Tagesrenditen und wird mit $\sqrt{252}$ annualisiert. Diese Hochrechnung setzt insbesondere unkorrelierte Tagesrenditen und ein hinreichend stabiles Varianzniveau voraus. Alternativ könnte die Volatilität ohne Annualisierung oder mit einem anderen Annualisierungsfaktor ausgewiesen werden; für den Vergleich wird hier ein einheitlicher Jahresmaßstab verwendet. Der maximale Drawdown misst den größten Rückgang des kumulierten Anlagewerts gegenüber einem vorherigen Höchststand und ergänzt damit die Volatilität um die Betrachtung tatsächlicher Verlustphasen. Als Alternative könnten weitere pfadabhängige Verlustmaße herangezogen werden; der maximale Drawdown bildet gezielt den stärksten Rückgang vom vorherigen Höchststand ab. Seine Schwäche ist, dass er ein einzelner pfadabhängiger Extremwert ist und stark vom gewählten Beobachtungszeitraum abhängt.

## 3. Risikoprognose

**Walk-forward mit rollierendem 250-Tage-Fenster** (`backtest.py`, ADR-0008 E1 und ADR-0009 E7; Test: `tests/analysis/test_backtest.py`, `test_changing_returns_from_t_keeps_forecasts_up_to_t`)

Die Prognosen werden täglich auf Basis der jeweils letzten 250 Handelstage berechnet, wobei ausschließlich Informationen bis $t-1$ einfließen. Das Fenster entspricht ungefähr einem Handelsjahr und die historische Volatilität daraus bildet die Baseline. Ein kürzeres Fenster reagiert schneller auf Marktveränderungen, ist aber anfälliger für Einzelbeobachtungen; ein längeres Fenster liefert stabilere Schätzungen, kann Regimewechsel jedoch verzögert erfassen. Der Test prüft, dass Änderungen der Renditen ab dem Prognosetag frühere Prognosen nicht verändern.

**Historischer VaR und Expected Shortfall** (`risk.py`, ADR-0009 E1/E5; Tests: `tests/analysis/test_risk.py`)

Der historische Value at Risk ist das empirische Verlustquantil: Der Verlust wird mit Wahrscheinlichkeit $\alpha$ nicht überschritten. Bei $n$ Beobachtungen wird die Position mit $k=\lceil n\alpha\rceil$ und `inverted_cdf` ohne Interpolation bestimmt. Bei 250 Beobachtungen und 99 % Konfidenzniveau entspricht dies dem drittgrößten Verlust. Als parametrische Alternative könnte der VaR aus einer angenommenen Verteilung berechnet werden; die historische Simulation vermeidet diese zusätzliche Verteilungsannahme. Der Expected Shortfall ergänzt den VaR um den durchschnittlichen Verlust jenseits dieser Schwelle. Beide Kennzahlen setzen voraus, dass die zukünftige Verlustverteilung derjenigen des historischen Fensters ähnelt; insbesondere der 99-%-VaR reagiert empfindlich auf einzelne Extrembeobachtungen.

**Normal-VaR und Normal-ES mit Mittelwert null** (`risk.py`, ADR-0009, Ergänzung G3; Tests: `tests/analysis/test_risk.py`)

Alternativ werden VaR und ES unter Annahme normalverteilter Tagesrenditen mit einem Mittelwert von null berechnet:

$$
\mathrm{VaR}_\alpha = z_\alpha\,\sigma
$$

$$
\mathrm{ES}_\alpha = \sigma\,\frac{\varphi(z_\alpha)}{1-\alpha}
$$

Der Mittelwert wird auf null gesetzt, weil der durchschnittliche Tagesertrag gegenüber den täglichen Schwankungen gering ist. Diese Annahme vereinfacht die Berechnung und entspricht der Mittelwertannahme der EWMA-Varianzprognose. Die historische Volatilitäts-Baseline zieht dagegen den Mittelwert des Schätzfensters ab. Als Alternative könnte der Mittelwert explizit geschätzt werden; angesichts seiner geringen Größenordnung wird darauf verzichtet. Die Normalverteilungsannahme bildet zudem mögliche schwere Verteilungsschwänze nur unzureichend ab.

**EWMA – Exponentially Weighted Moving Average** (`volatility_models.py`, `EWMAVolatility`, `EWMA_DECAY`, ADR-0009 E7 und Betrachtete Alternativen; Tests: `tests/analysis/test_volatility_models.py`, `tests/analysis/test_backtest.py`)

EWMA prognostiziert die bedingte Varianz, indem jüngere Renditebeobachtungen stärker gewichtet werden als ältere. Die Gewichte nehmen exponentiell ab und werden durch den Glättungsparameter $\lambda$ bestimmt. Die Begrenzung auf 250 Beobachtungen entspricht dem rollierenden Schätzfenster der Baseline.

Die Varianzprognose für Zeitpunkt $t$ basiert auf den letzten 250 Renditebeobachtungen:

$$
\hat h_t = \sum_{i=1}^{250} w_i\, r_{t-i}^2
$$

Die Gewichte werden durch den Glättungsparameter $\lambda$ bestimmt und auf eins normiert:

$$
w_i = \frac{(1-\lambda)\,\lambda^{i-1}}{1-\lambda^{250}}
$$

EWMA verwendet einen bedingten Mittelwert von null. Als Alternative könnte wie bei der historischen Volatilitäts-Baseline der Mittelwert des Schätzfensters abgezogen werden. Die Unterschiede zwischen EWMA und der gleich gewichteten Baseline sind in ADR-0009 dokumentiert.

Für die Modellkonfiguration wird $\lambda=0{,}94$ verwendet. Das Gewicht einer Beobachtung halbiert sich damit nach rund 11 Handelstagen:

$$
t_{1/2} = \frac{\ln(0{,}5)}{\ln(0{,}94)} \approx 11{,}2
$$

Ein niedrigerer Lambda-Wert führt zu einer schnelleren Reaktion auf neue Renditebewegungen, ein höherer Wert zu einer stärkeren Glättung. Das Restgewicht der Beobachtungen außerhalb des 250-Tage-Fensters beträgt bei $\lambda=0{,}94$ zusammen nur etwa 2·10⁻⁷.

EWMA reagiert auf Volatilitätsschocks, besitzt jedoch keinen eigenständigen langfristigen Varianzparameter. In der GARCH-Darstellung entspricht dies dem Grenzfall $\omega=0$ und $\alpha+\beta=1$. Damit unterscheidet sich EWMA von GARCH, dessen Varianzprognose bei einer Persistenz unter eins zu einem langfristigen Niveau zurückkehrt.

Als Alternative zu $\lambda=0{,}94$ können andere Glättungsparameter untersucht werden. Eine Sensitivitätsanalyse ist nach v0.1 vorgesehen (ADR-0009, offene Punkte). Die Auswahl des Lambda-Wertes darf ausschließlich anhand von Daten vor dem Auswertungszeitraum erfolgen, um eine Optimierung auf den Bewertungsdaten zu vermeiden.

**GARCH(1,1) – Generalized Autoregressive Conditional Heteroskedasticity** (`volatility_models.py`, `GARCHVolatility`, `estimate_garch`, ADR-0009, Ergänzung vom 03.12.2026, G1–G7; Tests: `tests/analysis/test_volatility_models.py`, `tests/analysis/test_backtest.py`)

GARCH(1,1) prognostiziert die bedingte Varianz anhand vergangener Renditeschocks und der vorherigen Varianzschätzung:

$$
h_t = \omega + \alpha\,r_{t-1}^{2} + \beta\,h_{t-1}
$$

Dabei beschreibt $\alpha$ den Einfluss des letzten Renditeschocks und $\beta$ das Fortwirken der vorherigen Varianz. Ihre Summe $\alpha+\beta$ bezeichnet die Persistenz: Je näher sie an eins liegt, desto langsamer klingt ein Volatilitätsschock ab. Anders als EWMA besitzt GARCH bei $\alpha+\beta<1$ ein langfristiges Varianzniveau, zu dem die Prognose zurückkehrt.

$$
\bar h = \frac{\omega}{1-\alpha-\beta}
$$

Die Parameter werden durch Maximum-Likelihood-Schätzung mit der Python-Bibliothek arch bestimmt. Verwendet werden ein bedingter Mittelwert von null und normalverteilte Innovationen. Die erste Schätzung erfolgt nach 500 Renditebeobachtungen, um eine hinreichende Grundlage für die Parameterschätzung bei kleiner Stichprobe zu schaffen (Hwang und Valls Pereira, 2006); anschließend wächst das Schätzfenster. Eine Neuschätzung erfolgt jeweils am ersten Handelstag eines Monats, dazwischen wird die Varianz täglich fortgeschrieben. Bei nicht konvergierten Schätzungen werden die zuletzt konvergierten Parameter weiterverwendet. Alle Schätzungen verwenden ausschließlich Informationen bis zum Vortag des Prognosetages (ADR-0008).

Die geschätzte Persistenz liegt insbesondere beim Anleihepaar teilweise sehr nahe an eins. Eine hohe Persistenz ist jedoch vorsichtig zu interpretieren, da Verschiebungen des Varianzniveaus im GARCH-Modell eine scheinbar hohe Persistenz erzeugen können (Lamoureux und Lastrapes, 1990). Die konkreten Schätzanzahlen, Randlösungen und Parameterbereiche sind im Backtest-Report dokumentiert.

Eine Grenze des Modells ist die angenommene Normalverteilung der Innovationen, die schwere Verteilungsschwänze nur unzureichend abbilden kann. Als Alternative ist eine Student-t-Verteilung vorgesehen (ADR-0009, offene Punkte). Eine weitere mögliche Erweiterung ist ein Risikofaktor-Ansatz, der die Zinsänderungsvolatilität mit der aktuellen Duration verbindet und damit die veränderliche Zinssensitivität der Anleihen berücksichtigt.

## 4. Validierung der Prognosen

**Kupiec-, Christoffersen- und Conditional-Coverage-Test** (`var_backtest.py`, ADR-0009 E2; Tests: `tests/analysis/test_var_backtest.py`)

Der Kupiec-Test prüft, ob die beobachtete Überschreitungsquote der erwarteten Quote entspricht. Der Christoffersen-Test untersucht, ob Überschreitungen zeitlich unabhängig auftreten. Der Conditional-Coverage-Test verbindet beide Anforderungen. Damit kann eine Überschreitungsquote der erwarteten Quote entsprechen, während die zeitliche Unabhängigkeit trotzdem verletzt ist. Eine Grenze ist die geringe Teststärke bei wenigen erwarteten Überschreitungen: Beim Anleihepaar liegt sie für das 99-%-Niveau nur bei rund 0,37. Der Test kann eine unzureichende VaR-Kalibrierung unter diesen Bedingungen daher häufig nicht erkennen.

**Basel-Ampel** (`var_backtest.py`, Funktion `traffic_light`, ADR-0009; Backtest-Report)

Die Basel-Ampel ordnet die Überschreitungen der letzten 250 Handelstage bei einem 99-%-VaR ein: grün bei höchstens vier, gelb bei fünf bis neun und rot ab zehn Überschreitungen. Die Grenzen orientieren sich an der aufsichtlichen Backtesting-Ampel des Basler Ausschusses (1996). Im Projekt dient sie ausschließlich als beschreibender Kontext, da sie weder die zeitliche Unabhängigkeit noch die statistische Güte der Risikoprognose umfassend prüft. Sie ersetzt daher keinen formalen Backtest.

**Bewertungsfunktionen für Varianzprognosen** (`losses.py`, `qlike`, `mse`, `compare`, ADR-0009 E4; Tests: `tests/analysis/test_losses.py`)

QLIKE dient als Hauptkriterium für den Vergleich der Varianzprognosen, der mittlere quadratische Fehler (MSE) als ergänzendes Kriterium. Beide vergleichen die prognostizierte bedingte Varianz mit dem Quadrat der beobachteten Rendite als Proxy für die nicht direkt beobachtbare Varianz (Patton, 2011). QLIKE bestraft eine Unterschätzung stärker als eine Überschätzung und ist deshalb für Risikomodelle geeignet. Der MSE gewichtet Abweichungen symmetrisch und bestraft große Fehler quadratisch.

Nach Patton (2011) liefern beide Funktionen bei einem bedingt erwartungstreuen Proxy im Erwartungswert dieselbe Modellrangfolge wie die wahre bedingte Varianz. Bei einem bedingten Mittelwert von null gilt $E(r_t^2 \mid F_{t-1}) = \sigma_t^2$. In endlichen Stichproben kann die Rangfolge wegen des verrauschten Proxys dennoch abweichen. Ein Diebold-Mariano-Test zur statistischen Prüfung der Verlustdifferenzen wird nicht durchgeführt.

Für den Modellvergleich wird der mittlere Verlust $L$ über die gemeinsamen Prognosetage der jeweils verglichenen Modelle berechnet. Damit beruhen beide Verlustwerte auf denselben Beobachtungstagen. `compare` und der Report in #49 weisen die Verbesserung als Differenz zwischen dem mittleren Verlust der Baseline und dem des Modells aus:

$$
\mathrm{Improvement} = L_{\text{Baseline}} - L_{\text{Modell}}
$$

Ein positiver Wert bedeutet, dass das Modell einen geringeren mittleren Verlust als die Baseline erzielt und damit besser abschneidet. Ein negativer Wert bedeutet eine Verschlechterung.

**Gemeinsame Prognosetage im Modellvergleich** (`model_comparison.py`, `common_days`, `comparison_tables`, ADR-0009, Ergänzung vom 15.12.2026; Tests: `tests/analysis/test_model_comparison.py`)

Für faire Modellvergleiche werden nur Handelstage berücksichtigt, für die bei allen verglichenen Modellen Prognosen vorliegen. Der gemeinsame Zeitraum beginnt mit GARCH am 501. und ohne GARCH am 251. Handelstag der Datenreihe. Dies gilt für QLIKE und MSE sowie für den VaR- und ES-Backtest des jeweiligen Modells. Die ursprünglichen Baseline-Ergebnisse ab dem 251. Handelstag bleiben daneben bestehen; deshalb können Kennzahlen in den beiden Reportteilen voneinander abweichen. Modellübergreifend werden nur Normal-VaR und -ES verglichen, da diese lediglich die Volatilitätsprognose benötigen. Die historische Simulation bleibt im ursprünglichen M2-Backtest. Die kürzere Vergleichsperiode reduziert allerdings die Teststärke beim Anleihepaar: auf 95 % von 0,96 beziehungsweise 0,97 auf 0,92 beziehungsweise 0,93 und auf 99 % auf rund 0,37 (ADR-0009).

## 5. Grüne Prämie

**Renditedifferenz grüner Bundeswertpapiere zu ihren Zwillingen** (`green_premium.py`, `green_premium`, `check_pairs`, `premium`; Zuordnung `quellen/gruene_zwillinge.toml`; ADR-0010 E4, Ergänzungen vom 03.12., 15.12. und 16.12.2026; Tests: `tests/analysis/test_green_premium.py`, `tests/data/test_green_twins.py`)

$$
\text{Prämie}_t =
\left(y^{\text{grün}}_t-y^{\text{Zwilling}}_t\right)\cdot 100
$$

Die grüne Prämie misst den Renditeabstand zwischen einer grünen Bundesanleihe und ihrer konventionellen Zwillingsanleihe in Basispunkten; ein negativer Wert bedeutet eine niedrigere Rendite der grünen Anleihe. Verglichen werden Zwillinge desselben Emittenten mit gleichem Kupon und gleicher Fälligkeit. Die Renditedifferenz wird einem Kursvergleich vorgezogen, da Renditen auch bei unterschiedlichen Kupons und Laufzeiten vergleichbar sind und der Literaturmessgröße entsprechen. Die Zuordnung erfolgt über die ISINs in `quellen/gruene_zwillinge.toml`; Kupon und Fälligkeit werden beim Einlesen geprüft. Fehlende oder widersprüchliche Zuordnungen führen zum Abbruch. Beobachtungstage nach dem Datum Fälligkeit minus ein Kalenderjahr werden ausgeschlossen, um Verzerrungen bei kurzen Restlaufzeiten zu begrenzen. Ohne diese Grenze könnte die Vergleichbarkeit bei kurzen Restlaufzeiten abnehmen. Trotz gleicher Emittenten, Kupons und Fälligkeiten können sich die Zwillinge in Liquidität, Emissionsvolumen und Nachfrage unterscheiden; die Prämie misst daher nicht isoliert die Zahlungsbereitschaft für grüne Anleihen. Da Laufzeit und Beobachtungszeitraum gleichzeitig variieren können, lässt sich ein Zusammenhang zwischen Restlaufzeit und Prämie nicht eindeutig als Laufzeiteffekt deuten. Bekannte vertauschte Werte werden über `VALUE_SWAPS` in `bundesbank_kurse.py` korrigiert. Dies betrifft ausschließlich das Tabellenblatt vom 13.07.2026 mit fünf Paaren (Issue #138; ADR-0010, Ergänzung vom 16.12.2026).

## 6. Zinssensitivität

**Empirische Zinssensitivität einer Bundesanleihe gegenüber der Fünfjahresrate** (`interest_sensitivity.py`, `fit`, `remaining_maturity_years`, `compare_with_duration`; ADR-0010 E3, ADR-0008 E1; Tests: `tests/analysis/test_interest_sensitivity.py`)

$$
r_m = a + b \cdot \Delta y_m + e_m
$$

Dabei bezeichnet $r_m$ die monatliche Log-Rendite der Anleihe und $\Delta y_m$ die Veränderung der Fünfjahresrate in Prozentpunkten. Die Steigung $b$ beschreibt die empirische Zinssensitivität; daraus ergibt sich die implizite Duration $-100\cdot b$. Als theoretischer Vergleichswert dient $-D/100$, wobei $D$ die mittlere Restlaufzeit im Untersuchungszeitraum bezeichnet. Der Vergleich ordnet die empirische Steigung gegenüber der Zinssensitivität eines Nullkupons ein. Die Regression erklärt historische Renditen und dient nicht ihrer Prognose.

Die Regression verwendet die Fünfjahresrate als einzelnen Zinsfaktor und nimmt an, dass sie sich näherungsweise parallel zur relevanten Zinskurve bewegt. HC1-Standardfehler berücksichtigen mögliche Heteroskedastizität; klassische Standardfehler werden ergänzend ausgewiesen. Die Konfidenzintervalle verwenden das Normalquantil 1,96. Auf Newey-West-Standardfehler wird wegen der geringen beobachteten Autokorrelation erster Ordnung verzichtet.

Die Fünfjahresrate bildet die Zinsbewegung einer Anleihe mit im Untersuchungszeitraum etwa zehn bis vier Jahren Restlaufzeit nur näherungsweise ab. Zudem beruht die EZB-Kurve auf AAA-Staatsanleihen des Euroraums und nicht allein auf Bundeswertpapieren. Die Regression schätzt eine einzige Steigung über 74 Monatsbeobachtungen, obwohl sich die Restlaufzeit und damit die Duration verändern. Eine zeitlich veränderliche oder durationsgewichtete Zinssensitivität wird nicht geschätzt.

## Quellen

- Basler Ausschuss für Bankenaufsicht (1996): *Supervisory framework for the use of “backtesting” in conjunction with the internal models approach to market risk capital requirements*. [bis.org/publ/bcbs22.htm](https://www.bis.org/publ/bcbs22.htm)
- Hwang, S., Valls Pereira, P. L. (2006): Small sample properties of GARCH estimates and persistence. *European Journal of Finance* 12(6–7), 473–494. [https://doi.org/10.1080/13518470500039436](https://doi.org/10.1080/13518470500039436)
- Lamoureux, C. G., Lastrapes, W. D. (1990): Persistence in variance, structural change, and the GARCH model. *Journal of Business & Economic Statistics* 8(2), 225–234.
- Patton, A. J. (2011): Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics* 160(1), 246–256. [https://doi.org/10.1016/j.jeconom.2010.03.034](https://doi.org/10.1016/j.jeconom.2010.03.034).
