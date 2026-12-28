# Official Source Discovery & Live Verification Report

Verification date: `2026-12-22` (UTC live run `2026-12-22T14:46:00Z`–`2026-12-22T14:47:04Z` plus targeted BSE Announcements 365-day follow-up).

Overall project classification: **PARTIAL** (BSE Bulk Deals and BSE Block Deals are NOT IMPLEMENTED due to HTTP 403 / error-page restrictions; BSE Shareholding Pattern is UNVERIFIED for company-specific historical access because only a recent-only RSS feed is accessible without bypassing restrictions).

## Verification matrix

| Category | Exchange | Official source | Fresh HTTP request verified | Company filtering verified | Data parsing verified | Status |
|---|---|---|---:|---:|---:|---|
| Corporate actions | NSE | `/api/corporates-corporateActions` | Yes (HTTP 200) | Yes (server-side `symbol`, `from_date`, `to_date`) | Yes | VERIFIED |
| Corporate actions | BSE | `api.bseindia.com/.../DefaultData/w` | Yes (HTTP 200) | Yes (server-side `scripcode`, `Fdate`, `TDate`) | Yes | VERIFIED |
| Company announcements | NSE | `/api/corporate-announcements` | Yes (HTTP 200) | Yes (server-side `symbol`, `from_date`, `to_date`; type client-side) | Yes | VERIFIED |
| Company announcements | BSE | `api.bseindia.com/.../AnnSubCategoryGetData/w` | Yes (HTTP 200) | Yes (server-side `strScrip`, `strPrevDate`/`strToDate` max 365d) | Yes | VERIFIED |
| Financial results | NSE | `/api/integrated-filing-results` (+ legacy `/api/corporates-financial-results`) | Yes (HTTP 200) | Yes (server-side `symbol`) | Yes | VERIFIED |
| Financial results | BSE | `api.bseindia.com/.../TabResults_PAR/w` | Yes (HTTP 200) | Yes (server-side `scripcode`) | Yes | VERIFIED (summary table) |
| Board meetings | NSE | `/api/corporate-board-meetings` | Yes (HTTP 200) | Yes (server-side `symbol`, `from_date`, `to_date`) | Yes | VERIFIED |
| Board meetings | BSE | `api.bseindia.com/.../BoardMeeting/w` | Yes (HTTP 200) | Yes (server-side `scripcode`) | Yes | VERIFIED |
| Shareholding patterns | NSE | `/api/corporate-share-holdings-master` | Yes (HTTP 200) | Yes (server-side `symbol`) | Yes | VERIFIED |
| Shareholding patterns | BSE | `/Data/XML/ShareholdingPattern_Feed.aspx` (RSS) | Yes (HTTP 200) | No (recent-only RSS feed; client-side filter only) | Yes | UNVERIFIED (no company-specific API) |
| Annual reports | NSE | `/api/annual-reports` | Yes (HTTP 200) | Yes (server-side `symbol`) | Yes | VERIFIED |
| Annual reports | BSE | `api.bseindia.com/.../AnnualReport_New/w` | Yes (HTTP 200) | Yes (server-side `scripcode`) | Yes | VERIFIED |
| Bulk deals | NSE | `/api/snapshot-capital-market-largedeal` | Yes (HTTP 200) | No (latest-session snapshot; client-side symbol filter) | Yes | VERIFIED (latest session only) |
| Bulk deals | BSE | `bulk_deals.aspx` / API probes | No (SPA shell / error page / HTTP 403) | No | No | NOT IMPLEMENTED |
| Block deals | NSE | `/api/snapshot-capital-market-largedeal` | Yes (HTTP 200) | No (latest-session snapshot; client-side symbol filter) | Yes | VERIFIED (latest session only) |
| Block deals | BSE | `block_deals.aspx` / API probes | No (SPA shell / error page / HTTP 403) | No | No | NOT IMPLEMENTED |
| Company information | NSE | `/api/equity-metainfo` + `/api/company-directory` | Yes (HTTP 200) | Yes (server-side `symbol`) | Yes | VERIFIED |
| Company information | BSE | `api.bseindia.com/.../ComHeadernew/w` + `getScripHeaderData/w` + `ListofScripData/w` | Yes (HTTP 200) | Yes (server-side `scripcode`) | Yes | VERIFIED |
| Securities master | NSE | `nsearchives.nseindia.com/content/equities/EQUITY_L.csv` | Yes (HTTP 200) | No (full CSV; client-side filter) | Yes | VERIFIED |
| Securities master | BSE | `api.bseindia.com/.../ListofScripData/w` | Yes (HTTP 200) | Partial (server-side `Scripcode`; name/symbol/ISIN client-side) | Yes | VERIFIED |
| Bhavcopy | NSE | `nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv` | Yes (HTTP 200) | Date file (client-side symbol filter) | Yes | VERIFIED |
| Bhavcopy | BSE | `www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_YYYYMMDD_F_0000.CSV` | Yes (HTTP 200) | Date file (client-side filter) | Yes | VERIFIED |

## Controlled live test evidence (GAIL, Reliance Industries, Infosys, SBI)

Tested `2025-01-01` to `2026-12-22` (BSE Announcements uses max 365-day window `2025-12-23` to `2026-12-22`):

- **NSE**: All 4 companies returned HTTP 200 with verified identity/ISIN across Corporate Actions (GAIL 5, RELIANCE 2, INFY 5, SBIN 2), Company Announcements (276 / 321 / 449 / 389), Financial Results Integrated Filing (19 / 14 / 14 / 14), Board Meetings (19 / 16 / 18 / 26), Shareholding Pattern Master (48 each), Annual Reports (17 each), and Company Information (1 each). Market-wide: Bulk Deals (160, `22-Dec-2026`), Block Deals (6, `22-Dec-2026`), Securities Master (2,657), Bhavcopy `2026-12-22` (3,595).
- **BSE**: All 4 companies returned HTTP 200 with verified security code/ISIN across Corporate Actions (5 / 2 / 5 / 2), Company Announcements 365d (50 per page for GAIL, RELIANCE, INFY, SBIN), Financial Results Summary (6 / 6 / 6 / 5), Board Meetings (10 each), Annual Reports (29 / 30 / 31 / 29), and Company Information (1 each). Market-wide: Securities Master (5,170), Bhavcopy `2026-12-22` (5,102). Shareholding Pattern RSS returned HTTP 200 (0 matches for these 4 companies in the latest 9-item RSS snapshot). Bulk/Block Deals returned HTTP 403 / unavailable transparently.

## Document URL validation

Sample HTTP Range GET checks returned `206 Partial Content` with valid signatures:
- NSE Announcement PDF (`%PDF-1.6`)
- NSE Annual Report PDF (`%PDF-1.6`)
- NSE Integrated Filing iXBRL (`<!DOCTYPE html`)
- NSE Shareholding XBRL (`<?xml version="1"`)
- BSE Announcement PDF (`AttachLive/...pdf`, `%PDF-1.6`)
- BSE Annual Report PDF (`AttachHis/...pdf`, `%PDF-1.6`)

## Access restrictions & notes

- `https://data.nseindia.com/corporate-actions` returned HTTP 403.
- `https://www.nseindia.com/api/quote-equity` returned HTTP 403.
- `https://www.nseindia.com/api/historical/bulk-deals` and `block-deals` returned HTTP 503.
- `https://www.nseindia.com/api/search/autocomplete` returned HTTP 404.
- `https://www.nseindia.com/` homepage returned HTTP 403 with app User-Agent while public API endpoints returned HTTP 200 JSON.
- BSE `api.bseindia.com` requires ordinary homepage session initialization (`GET https://www.bseindia.com/`) plus `Referer`/`Origin` headers; unverified API routes redirect to `error_Bse.html` or return HTTP 403.
- BSE `AnnSubCategoryGetData/w` requires `strPrevDate`/`strToDate` within a 365-day window (returns HTTP 400 otherwise).
- No access controls, CAPTCHAs, or WAF protections were bypassed.
