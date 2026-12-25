# Distribution status — 25 December 2026

Publisher: NWCA. Product: US Inflation, Jobs and Interest Rate Trends API.

| Channel | Status | Access |
| --- | --- | --- |
| Direct REST and MCP | Live; seven indicators, four MCP tools | https://api.nwc-advisory.com/economic-data/ |
| RapidAPI | Public; $0.01 Analytics object; gateway requests verified | https://rapidapi.com/NWCA/api/us-inflation-jobs-and-interest-rate-trends |
| Coinbase x402 discovery | Three resources indexed; three activation purchases settled at 0.01 USDC each | `/agent-payments/economic/summary`, `/indicator`, `/yield-curve` on api.nwc-advisory.com |
| Official MCP Registry | Published version 1.0.0 | `com.nwc-advisory.api/us-economic-trends` |
| Apify | Public; sample zero events, live query one event verified | https://apify.com/nwca/us-economic-trends |
| Postman | Public workspace and five-request collection | https://www.postman.com/martian-water-7091520/nwca-us-inflation-jobs-and-interest-rate-trends/overview |
| GitHub | Public implementation, OpenAPI and tutorial | https://github.com/Tianning-lab/us-economic-trends-mcp |
| Glama | Source server submitted for review; hosted connector import pending | Not yet confirmed searchable |
| APILayer | Provider access remains unavailable | Not published |

## Billing details and limits

The API price is $0.01 per successful analytics request, or 0.01 USDC on Base. Free discovery and fixed examples have no analytics event fee. RapidAPI's mandatory Requests counter has a 500,000/month hard limit with no overage fee; the separate Analytics object costs $0.01 from the first successful analysis. RapidAPI bandwidth costs apply above 10 GB. Apify platform usage costs may apply separately.

Origin responses send `X-RapidAPI-Billing: Analytics=1` for successful analytics and `Analytics=0` otherwise. Local tests cover success, free routes and failures. RapidAPI owner requests are exempt from charges and remain on an older subscription, so normal-buyer custom-counter billing has not been verified. Do not describe that verification as completed.

Owner activation and validation runs are not customer revenue. Publishing in a directory does not automatically make an API available in every ChatGPT or Claude session. A user or agent host must connect the MCP server or an appropriate tool router.

## Validation

- 21 automated API tests passed.
- Live REST discovery, authentication and all four MCP tools passed.
- Hosted MCP with the owner's subscribed RapidAPI key passed.
- All three x402 routes settled real 0.01 USDC activation purchases and appeared in Coinbase discovery.
- Apify cloud build and both sample/live runs succeeded, with zero/one successful-query events respectively.
