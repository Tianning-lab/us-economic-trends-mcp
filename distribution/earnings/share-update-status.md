# Percentage-led earnings API update — 2026-12-25

Product: **Share of Companies With Growing Earnings API**, publisher NWCA, methodology 1.1.0.

Primary metric: growing companies / comparable companies × 100. Changes use percentage points. Counts remain supporting audit fields. Empty denominators return null. Matched-company shares help distinguish changes in company composition.

Verified live: REST latest and 40-quarter history; MCP service metadata; website and sample; Apify existing Actor rebuilt successfully with a free sample run; official MCP Registry version 1.1.0; GitHub source. Price remains $0.01 or 0.01 USDC per successful query.

Postman: existing collection description, workspace summary and README updated. Display titles still use the earlier company-count name. Existing URLs and collection IDs preserved.

RapidAPI: draft short and long descriptions updated and saved. Still private; endpoint provisioning and monetization/publication remain incomplete. Do not describe this API as purchasable on RapidAPI yet.

Coinbase/x402: three live routes updated and each verified with one settled 0.01 USDC call (0.03 USDC total). Discovery search still returned old descriptions at the last check; metadata refresh is not confirmed. No repeat purchases are needed just to poll discovery.

Glama: no matching imported connector found at the last check. Official MCP Registry publication is confirmed; Glama import is pending.

Validation: 41 tests passed. Live latest sample: 2026Q3, 57.83% with higher quarterly earnings year over year, +0.91 percentage points versus the preceding quarter's share. Counts: 2,929 / 5,065. These are latest-revised SEC observations, not historical point-in-time vintages.
