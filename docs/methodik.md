# Methodik

Je Methode ein kurzer Absatz in eigenen Worten: wozu sie dient, welche Annahme sie trifft und wo ihre bekannte Schwäche liegt. Die Details und die Abwägungen stehen in den ADRs, die Prüfung gegen von Hand gerechnete Werte in den Tests. Jeder Pull Request, der eine Methode einführt oder ändert, ergänzt hier den Absatz (Checkbox in der PR-Vorlage).

## Log-Renditen und Rendite der Nullkuponanleihe

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0010](adr/0010-oeffentliche-datenquellen.md) (E1, E2; Ergänzung vom 01.12.2026 zur Verzinsungskonvention); `src/climate_risk_tracker/analysis/metrics.py` (`log_returns`, `zero_coupon_returns`); `tests/analysis/test_metrics.py`

## Volatilität und maximaler Drawdown

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0001](adr/0001-projektziel-und-scope.md), [ADR-0009](adr/0009-backtesting-methodik.md) (E6); `src/climate_risk_tracker/analysis/metrics.py` (`volatility`, `rolling_volatility`, `max_drawdown`); `tests/analysis/test_metrics.py`

## Walk-forward mit Daten bis t−1

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0008](adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md) (E1), [ADR-0009](adr/0009-backtesting-methodik.md) (E7); `src/climate_risk_tracker/analysis/backtest.py` (`walk_forward`, `HistoricalVolatility`); `tests/analysis/test_backtest.py` (u. a. `test_changing_returns_from_t_keeps_forecasts_up_to_t`)

## Historischer VaR und Expected Shortfall

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0009](adr/0009-backtesting-methodik.md) (E1, E5, E6); `src/climate_risk_tracker/analysis/risk.py` (`historical_var`, `historical_es`); `tests/analysis/test_risk.py`

## Normal-VaR und -ES mit Mittelwert null

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0009](adr/0009-backtesting-methodik.md) (E1, E5; Ergänzung vom 03.12.2026, G3); `src/climate_risk_tracker/analysis/risk.py` (`normal_var`, `normal_es`); `tests/analysis/test_risk.py`

## Kupiec, Christoffersen-Unabhängigkeit und Conditional Coverage

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0009](adr/0009-backtesting-methodik.md) (E2; Ergänzungen vom 01.12. und 03.12.2026 zur Teststärke); `src/climate_risk_tracker/analysis/var_backtest.py` (`exceedances`, `kupiec`, `christoffersen`, `var_backtest`); `tests/analysis/test_var_backtest.py`

## Basel-Ampel

<!-- Absatz: Zweck, Annahme, bekannte Schwäche (3–6 Sätze) -->

Verweise: [ADR-0009](adr/0009-backtesting-methodik.md) (E2); `src/climate_risk_tracker/analysis/var_backtest.py` (`traffic_light`); `tests/analysis/test_var_backtest.py`
