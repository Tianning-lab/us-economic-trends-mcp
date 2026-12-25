# US Inflation, Jobs and Interest Rate Trends API

**Publisher: NWCA.** Calculated economic trends, medians and plain-English explanations for applications and AI agents.

- [Documentation](https://api.nwc-advisory.com/economic-data/docs)
- [Free fixed analytics sample](https://api.nwc-advisory.com/economic-data/sample)
- [Coverage](https://api.nwc-advisory.com/economic-data/indicators)
- [OpenAPI](https://api.nwc-advisory.com/economic-data/openapi.json)
- MCP: `https://api.nwc-advisory.com/economic-data/mcp`

## Questions this API answers

- Is US inflation rising or falling compared with the preceding three months?
- How does current monthly hiring compare with its 12-month median?
- Is unemployment above its recent median?
- Are 2-, 10- and 30-year Treasury yields trending upward?
- Is the 2-to-10-year yield curve inverted, and how often was it inverted within the selected window?

Responses include the current calculated measure, median, mean, range, percentile rank, trend, a plain-English explanation, dates, units, source attribution and missing-data warnings. No raw time-series download endpoints are exposed.

## Price

US$0.01 per successful analytics request, or 0.01 USDC on the agent-payment channel when available. Catalog and the fixed sample are free. Publication and billing activation depend on each platform; a listing does not imply inclusion in every assistant's default tool search.

## Try the free example

```sh
curl https://api.nwc-advisory.com/economic-data/sample
```

The sample is a fixed dated example, not a live paid response. Check coverage and freshness before using a calculation.

## REST operations

Base URL: `https://api.nwc-advisory.com/economic-data`

| Route | Purpose |
| --- | --- |
| GET /indicators | Free indicator catalog and coverage |
| GET /sample | Free fixed analytics example |
| GET /summary?category=inflation | Calculated trends and medians for a category; omit category for all seven indicators |
| GET /indicators/payroll_employment/analysis?window=12 | Monthly hiring analysis |
| GET /yield-curve?window=63 | Treasury spread trend and inversion analysis |

Paid origin requests require a configured channel credential. RapidAPI buyers call their marketplace hostname using their own `X-RapidAPI-Key`; a marketplace key is not an origin Bearer token.

## MCP tools

Connect a Streamable HTTP MCP client to the endpoint above. With an active RapidAPI subscription, set the `X-RapidAPI-Key` header to your own key. Paid router users use the router's connection and billing. Never put keys into prompts or public configuration files.

1. `list_economic_indicators`: free discovery.
2. `summarize_us_economic_trends`: all indicators or inflation, jobs, interest_rates.
3. `analyze_us_economic_indicator`: one indicator and a selected window.
4. `analyze_us_treasury_yield_curve`: spread, inversion frequency, median and trend.

Example agent instruction: "Compare monthly US hiring with its 12-month median. State the observation month, units, recent trend and any missing-data warning. Do not infer a forecast."

## Methodology

Monthly windows are 6, 12 (default) or 24 calendar months. Monthly trends compare the latest three-month mean with the preceding three-month mean. Daily windows are 42, 63 (default), 126 or 252 source observations. Daily trends compare the latest 21-observation mean with the preceding 21.

Inflation measures annual changes in seasonally adjusted BLS indexes, so it can differ from unadjusted headline inflation. Hiring measures monthly jobs added or lost, not the employment stock. Rate differences use percentage points. Missing periods are never silently filled. Medians and ranges use available values and report the sample count. Short rolling history is not an all-time economic baseline.

Sources are the US Bureau of Labor Statistics and US Treasury, retrieved directly. Calculations use latest retrieved revisions, not historical as-of vintages. Trend directions are descriptive; they do not establish statistical significance or predict future conditions. Inversion is not a recession probability. See [calculation details](ANALYTICS-DESIGN.md).

## Run locally

```sh
python -m venv .venv
# Activate the environment using your shell's activation command.
pip install -r requirements.txt
python -m economic_api.refresh
python -m economic_api.mcp_server
```

For subscribed stdio use, configure `RAPIDAPI_KEY` and `RAPIDAPI_HOST` in your private environment. HTTP service: `uvicorn economic_api.app:app --host 127.0.0.1 --port 8196`. Local channel configuration is supplied by `ECON_CHANNEL_CONFIG`; without it paid origin calls fail closed. Source snapshots, credentials and operational scripts are excluded from this repository.

Run tests with `python -m pytest -q`. Import [the Postman collection](distribution/postman_collection.json) to inspect the free examples and configured marketplace requests.
