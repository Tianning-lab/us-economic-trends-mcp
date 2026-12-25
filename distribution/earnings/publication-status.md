# Financial API publication status

Verified 25 December 2026. Publisher: NWCA. Includes earnings growth, revenue growth, operating-margin improvement and narrowing losses.

| Channel | Evidence and current status |
|---|---|
| NWCA REST | Website and financial-performance coverage return HTTP 200; all three metrics present. Paid REST and MCP calls were validated after deployment. |
| Official MCP Registry | Public registry returns version 1.2.0. |
| Apify | Public Actor metadata confirms `isPublic: true` and all new measures in the description. Updated build passed a paid revenue-history run with exactly one $0.01 event. |
| Coinbase x402 | Discovery search returns all five earnings routes, including performance/latest and performance/history. Both new routes previously settled at 0.01 USDC and returned HTTP 200. |
| Glama | Public connector is present. Test Connection passed and reported Healthy; public HTML contains the new performance tools. Expanded description and Finance category saved. NWCA publisher profile, documentation URL, access restrictions and support contact published. |
| Postman | Expanded nine-request collection imported into the existing public workspace and appears among featured collections. Existing legacy collection retained. Anonymous HTTP fetch returns the JavaScript application shell; rendered anonymous verification remains outstanding. |
| RapidAPI | Public visibility enabled. Public listing displays the three new performance endpoints and expanded documentation. BASIC pricing displays zero included Analytics units and $0.01 each; coverage/sample/failures emit zero billing units at the origin. Gateway tests returned 200 for coverage, all three latest metrics and revenue history; invalid metric returned 422. Initial burst hit rate limits; paced retest passed. Owner test account remains on a deprecated free plan, so monetary settlement under the new plan was not verified. New-plan checkout required payment-method confirmation and was left incomplete. Display title and URL still contain the legacy Company Count wording; descriptions explain shares. |
| APILayer | Provider access resolved through https://marketplace.apilayer.com/provider (the main-domain equivalent redirects). Financial API submitted with real response example, logo, documentation and $0.01 pricing URL. API 2495 shows In Review at https://marketplace.apilayer.com/provider/api/2495. Provider profile saved as NWCA - New Way Capital Advisory because the display-name field requires at least five characters. Not yet publicly approved. |
| AppSumo | Original API-path submission was rejected as not standalone. Built a dedicated product site, deployed it to the existing Netlify account and verified public HTTP 200, the working free-sample action and 390px mobile layout. Resubmission at https://nwca-financial-results.netlify.app/ now stops at domain verification: AppSumo explicitly rejects hosting-platform subdomains and asks for an owned domain. Preparing financial-results.nwc-advisory.com; Porkbun DNS login is required. No live AppSumo listing. Existing usage pricing remains unchanged; no lifetime deal has been promised. |

## Public links

- [NWCA documentation](https://api.nwc-advisory.com/earnings-growth/docs)
- [Standalone financial results product site](https://nwca-financial-results.netlify.app/)
- [RapidAPI](https://rapidapi.com/NWCA/api/quarterly-earnings-growth-company-count)
- [RapidAPI pricing](https://rapidapi.com/NWCA/api/quarterly-earnings-growth-company-count/pricing)
- [Apify](https://apify.com/nwca/quarterly-earnings-growth-count)
- [Glama](https://glama.ai/mcp/connectors/com.nwc-advisory.api/quarterly-earnings-growth-count)
- [Expanded Postman collection](https://www.postman.com/martian-water-7091520/nwca-quarterly-earnings-growth-company-count/collection/y832tzl/nwca-share-of-companies-with-growing-earnings)
- [Official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/com.nwc-advisory.api%2Fquarterly-earnings-growth-count/versions/latest)

The imported Postman collection's assigned ID is `53400069-5e9dccd4-000f-4b5c-a2df-662a14d5929a`; the legacy collection remains `53400069-ebe5cfcc-b325-4f39-9ab1-4b237453e5a7`. Importing a file carrying the legacy ID created a new collection rather than replacing it. Do not repeat the import to update this copy without inspecting Postman's replacement behavior.
