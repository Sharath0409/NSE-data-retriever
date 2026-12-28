# Known limitations

- **BSE Bulk Deals & Block Deals (NOT IMPLEMENTED):** Official BSE web pages render Angular SPA shells and probed public API routes return `error_Bse.html` or HTTP 403. Access restrictions are not bypassed.
- **BSE Shareholding Pattern (UNVERIFIED for company-specific access):** Only the recent-only RSS feed (`ShareholdingPattern_Feed.aspx`) is accessible without bypassing restrictions; company filtering is applied client-side against the latest RSS items only.
- **NSE Bulk Deals & Block Deals:** Official `/api/snapshot-capital-market-largedeal` returns the latest trading session only (no server-side symbol or date filtering). Historical bulk/block deal APIs returned HTTP 503.
- **NSE Announcement Type Filter:** NSE `/api/corporate-announcements` ignores the `desc` query parameter, so announcement type filtering is applied client-side after fetching the exchange-filtered symbol + date-range response.
- **NSE Financial Results:** The legacy `/api/corporates-financial-results` endpoint stops around January 2025; the app defaults to `/api/integrated-filing-results` for current filings and keeps the legacy endpoint selectable.
- **BSE Announcements Date Range:** `AnnSubCategoryGetData/w` requires `strPrevDate`/`strToDate` and rejects ranges longer than 365 days with HTTP 400. When dates are omitted, the client defaults to the trailing 365-day window.
- **BSE Board Meetings & Corporate Actions Timestamps:** Those BSE JSON APIs do not return a filing publication timestamp, so the freshness indicator honestly reports `Exchange publication time unavailable` rather than conflating meeting/ex-date with publication time.
- **BSE Financial Results Summary:** `TabResults_PAR/w` provides latest quarterly/FY summary metrics (Revenue, Net Profit, EPS, OPM, NPM) rather than full filing PDF archives.
- **Exchange Availability & Rate Limits:** Live access depends on host egress IP, geographic location, Akamai/WAF rules, TLS verification, and rate limits.
- **Session Memory Cleanup:** Data is held only in isolated in-memory session state and cleared on inactivity expiration. Browser-tab closure does not guarantee immediate server-side memory deletion.
