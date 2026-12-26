# US Inflation, Jobs and Interest Rate Trends API

**Publisher: NWCA.** Calculated economic trends, medians and plain-English explanations for applications and AI agents.

Also available: [Company Revenue, Profit and Cash Flow Trends](COMPANY-FINANCIAL-TRENDS.md), calculated from free SEC filings with source evidence, revision flags and annual comparisons.

New: [Share of Companies With Growing Earnings](earnings_api/README.md) measures the percentage of comparable SEC reporters with improving earnings and tracks 40 quarters of percentage-point changes, matched-company shares and reporting coverage. [Try the free example](https://api.nwc-advisory.com/earnings-growth/sample) or [use Apify](https://apify.com/nwca/quarterly-earnings-growth-count).

- [Documentation](https://api.nwc-advisory.com/economic-data/docs)
- [Free fixed analytics sample](https://api.nwc-advisory.com/economic-data/sample)
- [Coverage](https://api.nwc-advisory.com/economic-data/indicators)
- [OpenAPI](https://api.nwc-advisory.com/economic-data/openapi.json)
- MCP: `https://api.nwc-advisory.com/economic-data/mcp`

## Run a research-agent workflow

[Download the runnable starter and follow the tutorial](https://api.nwc-advisory.com/tutorials/agent-workflows.html). Start offline with a dated inflation sample, preserve source dates and limitations, then expose the saved evidence to an MCP agent. An optional live payroll-analysis request requires your own RapidAPI key and explicit billing opt-in. The fixed sample is not current payroll data.

## Questions this API answers

- Is US inflation rising or falling compared with the preceding three months?
- How does current monthly hiring compare with its 12-month median?
- Is unemployment above its recent median?
- Are 2-, 10- and 30-year Treasury yields trending upward?
- Is the 2-to-10-year yield curve inverted, and how often was it inverted within the selected window?

Responses include the current calculated measure, median, mean, range, percentile rank, trend, a plain-English explanation, dates, units, source attribution and missing-data warnings. No raw time-series download endpoints are exposed.

## Price

US$0.01 per successful analytics request, or 0.01 USDC on Base through x402. Catalog and the fixed sample have no analytics fee. RapidAPI has a 500,000-request monthly hard cap and a separate bandwidth platform fee above 10 GB. Apify platform usage costs may also apply. Directory inclusion does not imply inclusion in every assistant's default tool search.

## Get access

- [RapidAPI subscription](https://rapidapi.com/NWCA/api/us-inflation-jobs-and-interest-rate-trends/pricing): $0/month plus $0.01 per successful analysis.
- [Apify Actor](https://apify.com/nwca/us-economic-trends): select live mode for refreshed analytics; $0.01 per successful query event.
- [Postman public workspace](https://www.postman.com/martian-water-7091520/nwca-us-inflation-jobs-and-interest-rate-trends/overview): collection and integration examples.
- [Official MCP Registry entry](https://registry.modelcontextprotocol.io/v0.1/servers/com.nwc-advisory.api%2Fus-economic-trends/versions/latest): remote server metadata.
- Coinbase x402 discovery indexes three paid resources: `/agent-payments/economic/summary`, `/agent-payments/economic/indicator`, and `/agent-payments/economic/yield-curve` on `https://api.nwc-advisory.com`. Each costs 0.01 USDC on Base. An x402-aware client obtains the payment requirements from the HTTP 402 response.

## First paid analysis with RapidAPI

Subscribe, then store your key privately in the `RAPIDAPI_KEY` environment variable. In a POSIX shell:

```sh
curl --fail --get \
  'https://us-inflation-jobs-and-interest-rate-trends.p.rapidapi.com/indicators/payroll_employment/analysis' \
  --data-urlencode 'window=12' \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H 'X-RapidAPI-Host: us-inflation-jobs-and-interest-rate-trends.p.rapidapi.com'
```

Keep the response's observation date, units and completeness warnings alongside its summary. This request compares monthly hiring with a 12-month window; it does not forecast employment.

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

## License

The published code is licensed under the [MIT License](LICENSE). This software license does not provide credentials, a subscription, or free access to NWCA hosted APIs. Hosted service pricing and applicable source-data terms remain separate. Third-party dependencies retain their own licenses.
