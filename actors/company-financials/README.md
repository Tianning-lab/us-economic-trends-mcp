# Company Revenue, Profit and Cash Flow Trends

NWCA calculates annual company revenue growth, profitability, cash flow and historical medians from public SEC filings. Each input includes fiscal dates, a filing reference and source evidence.

## Price and first run

$0.01 per successful live analysis. One successful run triggers one `successful-query` event, including a comparison of up to three companies. The fixed sample and failed requests have no analytics event fee. Apify platform usage may apply.

Start with default **sample** mode to inspect a dated Apple example. Switch to **live** for refreshed calculations.

```json
{"mode":"live","operation":"analysis","symbol":"AAPL","years":5}
```

```json
{"mode":"live","operation":"compare","symbols":"AAPL,MSFT","years":5}
```

## Coverage

Apple (AAPL), Microsoft (MSFT), Amazon (AMZN), Alphabet (GOOGL), Meta (META), NVIDIA (NVDA), Walmart (WMT), Costco (COST). Annual 10-K/10-K/A US-GAAP USD figures only, refreshed daily. No stock price feed, quarterly results or forecasts.

Source SEC data is freely available through EDGAR. NWCA charges for calculated analytics and API delivery, and is independent of the SEC.

## Output

One dataset envelope contains a dated summary, growth and margin measures, historical medians and ranges, reported-input evidence, filing URLs, revision flags, completeness warnings and a versioned calculation identifier. Download JSON to preserve nested evidence.

Revenue growth uses comparable periods in the same filing and taxonomy concept. Ratios use matching fiscal periods and filing accessions. Conflicting or missing facts remain null.

Free cash flow is operating cash flow minus reported PP&E purchases, which may differ from management's adjusted measure. Some companies use unsupported tags, so free cash flow or liabilities may be unavailable. Liabilities/assets includes non-debt obligations. Different reporting dates and industries limit cross-company comparisons.

An optional `filed_before` date filters the currently retrieved SEC snapshot; this is not a complete historical point-in-time database. Different values across filings may represent revisions or reclassifications, not necessarily formal restatements. These are descriptive financial analyses, not investment recommendations.

For support use this Actor's Issues tab. Publisher: NWCA.
