# Company financial analytics launch status — 25 December 2026

- Direct REST and three-tool MCP server: live at `https://api.nwc-advisory.com/company-financials/`.
- Source: free SEC company facts; eight supported companies; annual reporting only. Source refresh timer enabled daily.
- Apify: public at `https://apify.com/nwca/company-financial-trends`. Cloud build and sample/live runs succeeded. Sample recorded zero billing events; live recorded one $0.01 event.
- Coinbase x402: `/agent-payments/company/analysis` and `/agent-payments/company/compare`, each 0.01 USDC on Base. Both activation purchases settled successfully; these are publisher tests, not sales.
- Official MCP Registry: `com.nwc-advisory.api/company-financial-trends`, version 1.0.0, published.
- GitHub implementation, methodology, fixed example, OpenAPI and importable Postman collection: published in this repository.
- A separate RapidAPI listing and public Postman workspace have not been published for this new company product. Their import assets are in `distribution/company/`; existing economic/property listings remain separate.
- Glama hosted connector import has not yet been verified. APILayer provider access remains unavailable.

Validation: 31 combined economic/company tests passed; live REST authentication, all three company MCP tools, Apify event counts and two x402 settlements were checked. Some standard financial concepts are unavailable for particular companies; the free coverage endpoint exposes missing metric names before purchase.

The company service uses port 8201 internally. Port 8197 belongs to the existing property MCP service and was left unchanged.
