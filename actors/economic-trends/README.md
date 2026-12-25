# US Inflation, Jobs and Interest Rate Trends

NWCA calculates US inflation, hiring, unemployment and Treasury yield trends, historical medians and plain-English summaries. Use this Actor to give economic context to research workflows, dashboards and AI agents.

## Price

**$0.01 per successful live analytics query.** One run returns one analysis envelope and triggers one successful-query event. The summary can include all seven indicators for the same single-query price. The fixed sample has no data event charge. Failed queries do not trigger the event. Check the platform's displayed pricing before running.

## Start

Run the default `sample` mode to inspect a fixed dated inflation example. For refreshed analysis choose `live`, then one of:

- `summary`: all indicators, or category `inflation`, `jobs`, `interest_rates`.
- `indicator`: a selected measure and window.
- `yield-curve`: 10-year minus 2-year Treasury spread analysis.

Example live hiring input:

```json
{"mode":"live","operation":"indicator","indicator":"payroll_employment","window":12}
```

Example live yields input:

```json
{"mode":"live","operation":"yield-curve","window":63}
```

## Output

The dataset contains one JSON envelope with mode, operation and result. The result includes current measures, trends, median, mean, minimum, maximum, percentile rank, a plain-English explanation, calculation windows, dates, units, source attribution, freshness and missing-data warnings. It does not return raw historical arrays. Export JSON to preserve nested analyses.

## Read the calculations correctly

Monthly windows: 6, 12 (default) or 24 calendar months. Trend compares the latest three-month mean with the preceding three-month mean. Daily windows: 42, 63 (default), 126 or 252 published observations. Trend compares the latest 21 observations with the preceding 21.

Inflation uses annual changes in seasonally adjusted indexes and may differ from unadjusted headline rates. Hiring means monthly jobs added or lost. Changes in percentage rates use percentage points. Medians use available values; incomplete windows are flagged. The latest missing value remains null.

Sources are the US Bureau of Labor Statistics and US Treasury, retrieved directly. Each measure has its own observation date. Latest revised values are not historical as-of vintages. Short rolling windows are not all-time baselines. These are descriptive analytics, not forecasts. An inverted curve is not a recession probability.

For support, use this Actor's Issues tab. Publisher: NWCA.
