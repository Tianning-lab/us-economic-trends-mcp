# NWCA financial results product site

Standalone static product site for marketplace review and developer onboarding.

- Netlify app: `nwca-financial-results`
- App ID: `229cd6fc-80fb-4f9f-8f75-1e3380d95de2`
- Public preview: https://nwca-financial-results.netlify.app/
- Intended custom domain: `financial-results.nwc-advisory.com`
- DNS provider: Porkbun. Proposed CNAME: `financial-results` -> `nwca-financial-results.netlify.app`.
- AppSumo refuses `netlify.app` addresses at domain verification; complete custom DNS and HTTPS before retrying the existing verification flow.

Deploy only `index.html` and `logo.png` as the site root. The PNG is NWCA's existing public logo, copied unchanged from https://nwc-advisory.com/assets/nwca-mark.png. No secrets or user data are included.

Verified 25 December 2026: anonymous HTTP 200, free-sample button loads the public dated response, no horizontal overflow at a 390px viewport. Sample figures are explicitly fixed and dated. Existing API payment channels remain authoritative; no AppSumo lifetime offer or redemption system has been enabled.
