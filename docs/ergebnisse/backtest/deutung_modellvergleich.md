# Deutung des Modellvergleichs

Stichtag: 30.11.2026  
Grundlage: Backtest-Report vom 16.12.2026, nach Korrektur vertauschter Werte im Blatt vom 13.07.2026 (#138). Die folgenden Aussagen beziehen sich ausschließlich auf diesen Datenstand. Bei einer Aktualisierung der Daten ist die Deutung erneut zu prüfen.

## Bund 5 Jahre (konstruiert): Modellvalidierung

EWMA und GARCH verbessern die Baseline über die volle Historie bei beiden Verlustfunktionen. Die QLIKE-Verbesserung beträgt 0,0928 für EWMA und 0,0969 für GARCH; beim MSE sind es 0,0007 beziehungsweise 0,0008. Auf dem kürzeren Zeitraum des Anleihepaars bleibt die Rangfolge gleich: GARCH vor EWMA vor Baseline. Die Verbesserung fällt dort mit 0,0706 für EWMA und 0,0818 für GARCH bei QLIKE etwas geringer aus.

QLIKE und MSE ergeben in beiden Zeiträumen dieselbe Rangfolge. Das ist in dieser endlichen Stichprobe nicht selbstverständlich: QLIKE reagiert asymmetrisch auf Über- und Unterschätzungen der Varianz, während MSE große Abweichungen unabhängig von ihrer Richtung quadratisch bestraft. Dass beide hier zum gleichen Ergebnis kommen, spricht für eine konsistente Rangfolge in diesen Daten. Ein statistischer Signifikanztest der Verlustdifferenzen liegt allerdings nicht vor.

Auch beim VaR-Backtest verändert sich das Bild gegenüber der Baseline. Bei 95 % wird die Unabhängigkeit der Überschreitungen über die volle Historie für EWMA und GARCH nicht mehr abgelehnt (p = 0,560 beziehungsweise p = 0,620); bei der Baseline war sie deutlich abgelehnt (p < 0,001). Bei 99 % wird die Unabhängigkeit für beide Modelle ebenfalls nicht abgelehnt. EWMA scheitert dort aber weiterhin an Kupiec und Conditional Coverage. GARCH wird bei 99 % in keiner der drei Testdimensionen abgelehnt, allerdings liegen die p-Werte für Kupiec und Conditional Coverage mit 0,069 und 0,067 knapp oberhalb der 5-%-Grenze.

Auf dem Zeitraum des Anleihepaars werden bei 95 % sowohl die Quote als auch die Unabhängigkeit für EWMA und GARCH nicht abgelehnt. Bei 99 % gilt das für beide Modelle ebenfalls. Die Ergebnisse sind jedoch wegen der geringeren Teststärke vorsichtig zu lesen.

Beim Normal-VaR auf 99 % zeigt sich, dass eine dynamischere Volatilitätsprognose die Ergebnisse verbessern kann: Für die Bund-Referenz über die volle Historie wird GARCH nicht mehr abgelehnt, während die Baseline und EWMA bei Kupiec durchfallen. Das ist aber kein einheitlicher Effekt über alle Reihen und Zeiträume.

Bei 95 % zeigt sich ein Gegenbild: GARCH weist nur 269 statt der erwarteten 347,1 Überschreitungen auf. Kupiec lehnt mit einer Teststatistik von 19,96 (p < 0,001) ab, ebenso Conditional Coverage. EWMA ist damit das einzige Modell, das bei der Bund-Referenz auf dem 95-%-Niveau alle drei Tests besteht. GARCH ist hier zu konservativ.

Die ES-Tabelle zeigt eine weitere Grenze: Bei allen drei Modellen liegt die mittlere ES-Prognose unter dem mittleren Verlust an den Überschreitungstagen. Über die volle Historie beträgt der mittlere Verlust bei GARCH beispielsweise 0,66 % gegenüber einer mittleren ES-Prognose von 0,58 % auf 99-%-Niveau. Dass die Unterdeckung auch bei EWMA und GARCH auftritt, passt dazu, dass nicht nur die Schätzung von $\sigma$, sondern auch die angenommene Normalverteilung eine Rolle spielt. Die Tabelle ist allerdings ein beschreibender Vergleich und kein Nachweis, dass allein die Verteilungsannahme verantwortlich ist.

## Grüne Bundesanleihe und Zwilling: Anwendung

Beim Anleihepaar ist die Rangfolge anders als bei der Bund-Referenz: EWMA erzielt bei QLIKE und MSE jeweils die größte Verbesserung, GARCH liegt dahinter, aber ebenfalls vor der Baseline. Die lange Validierungsreihe stützt daher die grundsätzliche Verbesserung gegenüber der Baseline, nicht aber eine einheitliche Rangfolge zwischen EWMA und GARCH.

Auch auf dem Zeitraum des Anleihepaars liegt GARCH bei der Bund-Referenz vor EWMA: Die QLIKE-Verbesserung beträgt 0,0818 gegenüber 0,0706. Bei 95 % treten dort 46 statt der erwarteten 54,4 Überschreitungen auf; die Quote wird nicht abgelehnt. Die abweichende Rangfolge und die 30 Überschreitungen beim Anleihepaar lassen sich daher nicht allein durch den kürzeren Zeitraum erklären. Sie passen zu den besonderen GARCH-Schätzungen beim Anleihepaar, die häufig nahe an den Randbedingungen liegen.

Grüne Bundesanleihe und Zwilling zeigen sehr ähnliche Ergebnisse. Die QLIKE-Verbesserungen unterscheiden sich nur geringfügig: 0,0969 gegenüber 0,0952 bei EWMA und 0,0841 gegenüber 0,0840 bei GARCH. Auch die MSE-Werte und die VaR-Backtests liegen nahe beieinander. Das passt zur Erwartung aus M2, dass sich die Risikoeigenschaften des eng vergleichbaren Anleihepaars in den betrachteten Kennzahlen ähnlich zeigen. Ein statistischer Test der Unterschiede zwischen den beiden Reihen liegt nicht vor.

Die GARCH-Schätzungen beim Anleihepaar weisen eine hohe Persistenz auf. $\alpha+\beta$ liegt bei der grünen Anleihe zwischen 0,994 und 1,000, beim Zwilling zwischen 0,995 und 1,000. In 15 beziehungsweise 16 von 52 Schätzungen liegt eine Randlösung vor. Eine Randlösung wird definiert durch $\alpha<0{,}001$ oder $\alpha+\beta>0{,}999$. Bei der grünen Anleihe wurden 15 Randlösungen erfasst, davon eine nicht konvergierte Schätzung; 14 Randlösungen wurden tatsächlich verwendet. Beim Zwilling waren es 16 Randlösungen. Liegt $\alpha+\beta$ nahe eins, verhält sich GARCH ähnlich wie ein EWMA mit $\lambda\approx\beta$. Das passt dazu, dass GARCH bei QLIKE nur wenig hinter EWMA liegt. Aus der Zahl der Randlösungen allein lässt sich allerdings nicht ableiten, welcher Randfall jeweils vorliegt.

Bei 95 % ist GARCH beim Anleihepaar auffällig konservativ: Die grüne Anleihe weist nur 31, der Zwilling nur 30 statt der erwarteten 54,4 Überschreitungen auf; Kupiec lehnt jeweils ab. EWMA liegt mit 47 Überschreitungen bei der grünen Anleihe und 49 beim Zwilling nahe an der Erwartung. Die Baseline weist bei beiden Reihen ebenfalls 30 Überschreitungen auf. Das GARCH-Ergebnis passt zur hohen Persistenz der Schätzungen, durch die die prognostizierte Volatilität nach einem Schock länger erhöht bleiben kann.

Bei 99 % wird der GARCH-VaR für die grüne Anleihe in keiner Testdimension abgelehnt (Kupiec p = 0,737; Unabhängigkeit p = 0,118; Conditional Coverage p = 0,279). Auch beim Zwilling wird keine Testdimension abgelehnt. Das ist kein Beleg für eine gute Kalibrierung: Bei einer um die Hälfte erhöhten Überschreitungsrate beträgt die Teststärke für das Anleihepaar nur 0,37 beziehungsweise 0,38.

Bei EWMA und 99 % kippt eine einzelne Zeile: Für die grüne Anleihe wird Kupiec mit 18 Überschreitungen knapp abgelehnt (p = 0,047), für den Zwilling mit 16 Überschreitungen nicht (p = 0,148). Zwei Überschreitungen Unterschied entscheiden hier über die Testentscheidung. Angesichts der begrenzten Teststärke ist daraus kein belastbarer grundsätzlicher Unterschied zwischen den beiden Anleihen abzuleiten.

## Übergreifende Einordnung

Die QLIKE-Verbesserungen liegen je nach Reihe und Zeitraum zwischen 0,0706 und 0,0969. Ohne Signifikanztest lässt sich daraus nicht ableiten, dass die Verbesserung statistisch gesichert oder allgemein groß ist. Die Ergebnisse zeigen zunächst eine deskriptive Verbesserung auf den gemeinsamen Prognosetagen. Ein Diebold-Mariano-Test der Verlustdifferenzen bleibt ein offener Punkt nach v0.1 (ADR-0009).

Die unterschiedliche Mittelwertannahme kann einen Teil der Abweichung zwischen Baseline und EWMA beziehungsweise GARCH erklären. Beim Anleihepaar beträgt der Unterschied der Varianzschätzungen jedoch höchstens 2,5 %, bei der Bund-Referenz höchstens 4,2 % (ADR-0009). Das spricht gegen einen großen Effekt allein durch diese Annahme; wie viel sie zu den Verlustverbesserungen beiträgt, lässt sich aus dem Report nicht isolieren.

Die Ergebnisse unterscheiden zwei Probleme aus M2: Eine zeitlich wechselnde Volatilität und gehäufte Überschreitungen können durch eine dynamischere Schätzung von $\sigma$ besser erfasst werden. Das zeigt sich insbesondere an den Unabhängigkeitstests. Dicke Verteilungsränder werden dadurch nicht automatisch abgebildet. Die weiterhin zu niedrigen ES-Prognosen passen dazu, dass die Normalverteilungsannahme die Verluste im Randbereich unterschätzt. Ein besseres Volatilitätsmodell ersetzt daher keine geeignete Verteilungsannahme.