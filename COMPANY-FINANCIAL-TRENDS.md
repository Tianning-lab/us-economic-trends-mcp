# Company Revenue, Profit and Cash Flow Trends API

Publisher: **NWCA**. Price: **$0.01 per successful analysis**; comparison of up to three supported companies is one analysis. Original SEC filing data is free. NWCA supplies calculations, historical comparisons and API delivery.

Launch coverage: AAPL, MSFT, AMZN, GOOGL, META, NVDA, WMT and COST. Annual filings only, refreshed daily. Coverage is deliberately explicit; missing metrics remain null. Some companies do not report the standard PP&E purchase or total-liability tags used by this release.

## Access

- Website: https://api.nwc-advisory.com/company-financials/
- Free coverage: https://api.nwc-advisory.com/company-financials/coverage
- Free fixed example: https://api.nwc-advisory.com/company-financials/sample
- OpenAPI: https://api.nwc-advisory.com/company-financials/openapi.json
- Documentation: https://api.nwc-advisory.com/company-financials/docs
- Streamable HTTP MCP: https://api.nwc-advisory.com/company-financials/mcp

`GET /analysis?symbol=AAPL&years=5` returns revenue growth, net/operating profit margins, operating cash flow, free cash flow, liabilities/assets, historical medians, ranges and trend direction.

`GET /compare?symbols=AAPL,MSFT&years=5` compares two or three companies and flags fiscal-period mismatches. This does not rank securities or imply that the companies are industry peers.

Paid origin routes require a configured provider Bearer credential or gateway authentication. Public marketplace availability is documented separately; a live origin does not itself mean a marketplace subscription is active.

Paid access is live on [Apify](https://apify.com/nwca/company-financial-trends). Choose `mode: live` for a refreshed analysis; sample mode has no analytics event fee.

Coinbase x402 endpoints are `https://api.nwc-advisory.com/agent-payments/company/analysis?symbol=AAPL` and `https://api.nwc-advisory.com/agent-payments/company/compare?symbols=AAPL,MSFT`. Each costs 0.01 USDC on Base. An x402-aware client reads the payment requirements from the HTTP 402 response. Both activation payments were verified; they are publisher tests, not customer revenue.

The official MCP Registry entry is `com.nwc-advisory.api/company-financial-trends`. Direct MCP analytics require configured paid credentials; Apify users can access the Actor through Apify's MCP integration. A public directory listing does not grant free paid-tool access.

## What differentiates the calculations

1. **Filing-matched arithmetic:** ratios use facts from the same filing and fiscal period. Annual revenue growth uses the current and prior annual figures from the same filing and taxonomy concept.
2. **Evidence:** each input includes its reported value, units, period, filing date, accession and SEC filing link.
3. **Revision visibility:** different reported values across filings are flagged, without incorrectly calling every change a formal restatement.
4. **Reproducibility:** receipts identify source snapshot, parameter values and methodology version. Original source responses are archived privately by content hash.
5. **Explicit missingness:** unsupported tags, conflicting facts, unmatched periods and invalid denominators produce nulls, not estimates.

These are initial product advantages. The longer-term defensibility comes from maintaining validated mappings, regression cases and source snapshots as reporting changes, rather than claiming ownership of public SEC facts.

## Calculation rules

- US-GAAP USD facts from 10-K and 10-K/A only; annual duration 330–380 days. No automatic quarterly annualization.
- Preferred revenue concepts are selected per fiscal period. Ratios require matching accession and exact period; conflicting facts are unavailable.
- Growth requires a prior fiscal period ending 330–380 days earlier, duration within eight days, identical revenue concept and a positive prior denominator. 52/53-week differences are not normalized.
- Free cash flow = operating cash flow minus standard-tag purchases of property, plant and equipment. It excludes management adjustments and may be unavailable where a company uses other concepts.
- Liabilities/assets includes non-debt obligations and must not be labeled debt/assets.
- Medians and ranges use available supported fiscal periods, not industry peers. Direction is an arithmetic increase/decrease, not statistical significance or investment advice. Cross-year trends may reflect reporting revisions.
- `filed_before=YYYY-MM-DD` excludes later filings from the currently retrieved SEC company-facts snapshot. It does not reconstruct acceptance timestamps, withdrawn filings, or a complete historical point-in-time database.
- Raw source downloads, stock quotes, price-based valuation multiples and forecasts are not exposed.

## MCP example

Ask: “Compare Apple's annual revenue growth and free-cash-flow margin with Microsoft's. Include fiscal period ends, filing references and missing-data warnings.”

Tools: `list_company_financial_coverage` (free), `analyze_company_financial_trends`, `compare_company_financial_trends`.

## Local operation

Use the repository's Python environment and requirements. Run `python -m company_api.refresh`, then `uvicorn company_api.app:app --host 127.0.0.1 --port 8197`. Configure `COMPANY_DATA_DIR` and private `COMPANY_CHANNEL_CONFIG`. Without channel credentials paid routes fail closed. Stdio MCP: `python -m company_api.mcp_server`.

Source documentation: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
