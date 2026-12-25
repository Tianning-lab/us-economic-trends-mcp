# Share of Companies With Growing Earnings API

Publisher: **NWCA**. Measure the **percentage** of comparable companies reporting higher quarterly net income and track its change across **40 quarters**. $0.01 per successful request; a complete ten-year history is one request. Original SEC sources are free; NWCA charges for calculations and delivery.

`earnings growth share (%) = 100 × growing companies / comparable companies`

The headline field is `increasing_share_percent`. Changes appear as `change_in_increasing_share_pp_vs_previous_quarter` and `change_in_increasing_share_pp_vs_year_ago`, in **percentage points**, calculated before rounding. Moving from 55% to 58% is +3 percentage points. Each eligible CIK has equal weight; this is not weighted by market capitalization.

Missing comparisons are excluded from the denominator. An empty denominator returns `null`, not 0%. Supporting counts remain available for audit and compatibility. Existing URLs and tool IDs are retained in version 1.1.

## What does “increasing earnings” mean?

The default compares a company's quarterly net income with the **same quarter a year earlier**. Set `comparison=quarter_over_quarter` to compare with the immediately preceding quarter instead. A strict increase counts, including a loss becoming smaller. Positive earnings and loss narrowing are reported separately. This is not EPS growth or an analyst-estimate surprise measure.

The headline count includes each eligible SEC CIK once. The service scans the entire nightly SEC companyfacts bulk archive, without filtering to today's ticker list. That helps retain historical reporters; it does not guarantee every company or filing is represented. Custom tags, missing comparison periods, ambiguous periods/currencies and unsupported reporting formats are excluded and counted as unavailable where observable.

Net income attributable to the parent is preferred (`us-gaap:NetIncomeLoss`, then `ifrs-full:ProfitLossAttributableToOwnersOfParent`); consolidated profit/loss is a fallback. Both quarters must use the same concept and currency. Companies need not share a currency because this API counts companies rather than adding their earnings together.

## Period and revision handling

- Standalone reported quarters must span 70–110 days. Six/nine-month cumulative figures are never mistaken for quarterly earnings.
- Fourth quarters can be derived from annual minus matching fiscal-start nine-month figures. Their provenance is retained. Separate filings can reflect different revision bases; use `include_derived=false` to exclude these comparisons.
- Fiscal ends map to the closest calendar quarter-end within 45 days. Thus a label is an alignment bucket, not a claim that all companies ended their fiscal period on the same day.
- Comparisons require compatible period lengths and dates. Latest retrieved filings are used. **This is not a point-in-time investment backtesting dataset.** Historical results can change after amendments or later filings.
- The most recent completed calendar-aligned quarter is the default, even while some companies have yet to report. Always inspect the denominator and missing-data counts.

## Reporting coverage and matched-company comparisons

Every quarter leads with the growth percentage and includes percentage-point changes, increasing/decreasing/unchanged counts, comparable reporters, unavailable-comparison reasons and derived-quarter counts. The matched cohort reports current and previous shares with an identical group of companies and their percentage-point change. This helps distinguish changes in earnings from changes in group composition; percentages alone do not remove composition bias.

The supporting count decomposition also explains:

`supporting count change = change among shared eligible reporters + growing entrants − growing exits`

This distinguishes changes in earnings from changes in reporting coverage. Membership is based on comparable reporters in two adjacent output quarters, not a fixed ten-year survivor cohort.

## Try and integrate

Free coverage: https://api.nwc-advisory.com/earnings-growth/coverage

Free fixed example: https://api.nwc-advisory.com/earnings-growth/sample

Interactive REST docs: https://api.nwc-advisory.com/earnings-growth/docs

Remote MCP: https://api.nwc-advisory.com/earnings-growth/mcp

```bash
curl https://api.nwc-advisory.com/earnings-growth/sample
```

Paid operations: `GET /latest`, `GET /history`, `GET /contributors`. All accept `comparison=year_over_year|quarter_over_quarter` and `include_derived=true|false`. Latest and contributors accept `quarter=YYYYQn`. Contributors returns filing references and classifications, not raw earnings histories; `limit=1..100`, `offset>=0`.

Use the subscribed marketplace channel, or an existing provider-issued credential. Public documentation does not grant free access to paid calculations. The Coinbase/x402 routes use 0.01 USDC on Base per successful query. Postman, GitHub and MCP directories are discovery/integration channels, not additional payment processors.

## Reproduce

Download the free [SEC companyfacts archive](https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip) with an identifying User-Agent, then run:

```bash
python -m earnings_api.build --archive companyfacts.zip --output data/earnings/snapshot.json
pytest tests/test_earnings_count.py
```

Every response identifies the source hash, retrieval timestamp and methodology version. Daily refresh is atomic; a failed download leaves the previous snapshot available with its timestamp and stale flag.


## Revenue, margin and loss recovery

Three additional percentage measures now available through `/performance/latest`, `/performance/history`, and three dedicated MCP tools. See [definitions and integration guide](https://github.com/Tianning-lab/us-economic-trends-mcp/blob/main/earnings_api/PERFORMANCE.md). Price remains $0.01 per successful query.
