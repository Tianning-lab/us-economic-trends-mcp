# US Inflation, Jobs and Interest Rate Trends API

Publisher: NWCA. Publication paused while the analytics product replaces the initial observation-serving design.

The product answers economic questions with calculated statistics and explanations. Public REST and MCP interfaces do not return raw historical arrays. Internal observations remain available to the calculation engine.

## Public operations

| REST route under /economic-data | MCP tool | Purpose |
| --- | --- | --- |
| /indicators | list_economic_indicators | Free coverage, source and unit metadata |
| /sample | none | Free fixed analytics example |
| /summary | summarize_us_economic_trends | Category or all-indicator analysis |
| /indicators/{indicator}/analysis | analyze_us_economic_indicator | Selected window, trend and historical comparison |
| /yield-curve | analyze_us_treasury_yield_curve | Spread analysis and inversion frequency |

The earlier /latest, /series/{indicator}/observations and /yield-spread routes are removed from the public interface. No public listing or customer migration has been confirmed for this new product.

## Measures

- Inflation: percent change in the seasonally adjusted price index from the same calendar month a year earlier. Core inflation excludes food and energy. These calculations may differ from unadjusted headline inflation.
- Hiring: current payroll employment minus the exact prior calendar month, converted from thousands to jobs. Median refers to monthly jobs added or lost, not the total employment stock.
- Unemployment and Treasury yields: published percentage rates. Differences between rates use percentage points.
- Yield curve: 10-year minus 2-year Treasury par yield, joined on the same date. No forward filling. Negative spread means these maturities are inverted.

## Comparisons

Monthly windows: 6, 12 (default), or 24 calendar months ending at the latest source month. Daily windows: 42, 63 (default), 126 or 252 published observations, retaining null observations. Daily windows are not calendar-day windows.

Each response includes the current measure, median, arithmetic mean, minimum, maximum, distance from median and percentile rank. Percentile rank is 100 times (count strictly below current plus half the count equal to current), divided by valid count. The reference window includes the current measure. Statistics use available values; counts and incomplete-window warnings are explicit.

Trend compares two non-overlapping block averages: latest three months versus preceding three months, or latest 21 daily observations versus preceding 21 observations. Both blocks must be complete. Positive/negative change, rounded to six decimals, gives rising/falling; zero gives unchanged. These labels are descriptive, not significance tests, assessments of economic health or forecasts.

Yield-curve output also counts inverted observations and their share among valid spread observations. It is not a recession forecast.

## Quality and boundaries

Dates, source links, revision basis, freshness and calculation formulas accompany responses. Exact calendar lags prevent filling missing monthly values with older values. A missing latest derived value remains null. An unavailable indicator does not prevent other indicators from appearing in a summary.

History is a limited rolling source cache, not a long-run economic baseline. The refresh fetches the current year and preceding two years; 24-month annual-inflation windows can therefore be incomplete early in a year. Completeness is reported. Do not market these statistics as all-time, long-run or point-in-time backtest results.

The public MVP uses seven directly retrieved BLS and Treasury series. Other archived indicators require separate analytical definitions and source eligibility review before inclusion. Transforming a series does not itself remove source conditions.
