# Company Revenue Growth, Operating Margin and Loss Recovery API

Publisher: NWCA. Calculated percentages from the free SEC company-facts bulk archive. **$0.01 per successful analytics request**, or **0.01 USDC on Base** through x402. Coverage is free. Existing earnings-growth endpoints remain available.

## Three measures

| Metric | Headline numerator | Eligible denominator |
|---|---|---|
| `revenue_growth` | Companies with higher quarterly revenue | Comparable revenue reporters with positive prior revenue and nonnegative current revenue |
| `operating_margin_improvement` | Companies with higher operating income / revenue | Comparable operating-income and revenue reporters with positive revenue and identical fiscal dates/currency for the two components |
| `narrowing_losses` | Companies whose net losses narrowed but remain negative | Comparable net-income reporters with a loss in the comparison quarter |

Every eligible SEC CIK receives equal weight. Missing or incomparable reports are excluded. Empty denominators return `null`, never a misleading zero. The three percentages have different denominators and overlap; they cannot be added and do not establish why earnings changed.

Revenue analysis also returns median company revenue growth (%). Margin analysis returns median company operating-margin change (percentage points). Loss analysis separately returns shares recovering to break-even/profit, widening losses and unchanged losses. Those four loss categories partition the previously loss-making cohort.

## REST

Base: `https://api.nwc-advisory.com/earnings-growth`

- Free `GET /performance/coverage`
- Paid `GET /performance/latest?metric=revenue_growth`
- Paid `GET /performance/history?metric=operating_margin_improvement`
- Paid `GET /performance/latest?metric=narrowing_losses`

Both paid endpoints accept `metric`, `comparison=year_over_year|quarter_over_quarter` and `include_derived=true|false`. Latest also accepts `quarter=YYYYQ1` through `YYYYQ4`. History returns the complete 40-quarter window for one metric. Each response includes qualifying percentages, denominators, percentage-point changes and changes among the same companies across adjacent observations.

```bash
curl 'https://api.nwc-advisory.com/earnings-growth/performance/history?metric=revenue_growth&comparison=year_over_year' \
  -H "Authorization: Bearer $NWCA_API_TOKEN"
```

Use a credential issued for an established paid channel. The free coverage endpoint needs no key. Unauthenticated paid requests return 401; invalid authorized requests return 422 without a successful-query fee.

## MCP

Endpoint: `https://api.nwc-advisory.com/earnings-growth/mcp`

- `list_revenue_margin_and_loss_coverage` — free definitions and scope.
- `share_of_companies_with_growing_revenue`
- `share_of_companies_with_improving_operating_margins`
- `share_of_loss_making_companies_with_narrowing_losses`

Each analysis tool supports `history=true` for 40 quarters or a single `quarter`; these options are mutually exclusive. Paid-channel credentials are required.

## x402 and Apify

x402 paid routes: `/agent-payments/earnings/performance/latest` and `/agent-payments/earnings/performance/history`, on the same host. They return payment requirements for 0.01 USDC on Base. Use the requested metric query parameter; never retry an uncertain payment automatically.

Apify integration input:

```json
{"mode":"live","operation":"performance_history","metric":"revenue_growth","comparison":"year_over_year"}
```

Existing Actor: `nwca/quarterly-earnings-growth-count`. Performance operations require the updated Actor build; source support is not proof that a marketplace build has been published. Sample mode returns the existing dated earnings-share example and has no successful-query event fee.

## Data safeguards and limits

Scans every entity in the downloaded SEC archive, not just today's listed companies. Uses supported standard revenue tags (US GAAP and IFRS), `us-gaap:OperatingIncomeLoss` for operating margins, and existing net-income concepts for loss recovery. **Operating-margin coverage is narrower and does not include unsupported IFRS operating-profit tags or specialized bank-revenue reconstruction.** Missing data is not imputed.

Comparisons require matching concepts/currencies, comparable period lengths and appropriate period gaps. Fiscal ends map to the nearest calendar quarter-end within 45 days. Q4 may be annual minus nine-month values; disable derived quarters when appropriate. Cross-filing revision inconsistencies can remain.

Historical values use latest-retrieved filing revisions, not information available at each historical date. Revenue is nominal, not organic or inflation-adjusted. Operating margin is not net margin or proof of cost-cutting. Loss recovery is based on net income, not EPS or analyst expectations. No raw financial series is returned.
