# Official Source Discovery Report

Retrieval timestamp: 22-Dec-2026.

## Verification matrix

| Category | Exchange | Official source | Live verified | Implemented | Parsing validated |
|---|---|---|---:|---:|---:|
| Equity master | NSE | NSE equity archive CSV | Yes | Yes | Yes |
| Bhavcopy | NSE | NSE archive CSV | Yes | Yes | Yes |
| Bhavcopy | BSE | BSE direct CSV | Yes | Yes | Yes |
| Corporate actions | NSE | `/api/corporates-corporateActions` | Yes | Yes | Yes |
| Announcements | NSE | `/api/corporate-announcements` | Yes | Yes | Yes |
| Financial results | NSE | `/api/corporates-financial-results` | Yes | Yes | Yes |
| Board meetings | NSE | `/api/corporate-board-meetings` | Yes | Yes | Yes |
| Shareholding pattern | NSE | `/api/shareholding-patterns-sdd` | Yes | Yes | Yes |
| Annual reports | NSE | `/api/annual-reports` | Yes | Yes | Yes |
| Company information | NSE | `/api/equity-metainfo` and `/api/company-directory` | Yes | Yes | Yes |
| Block deals | NSE | `/api/NextApi/apiClient/egrApi` | Yes | Yes | Yes |
| Corporate actions | BSE | Corporate Action RSS/XML feed | Yes | Yes | Yes |
| Announcements | BSE | Corporate Announcements RSS/XML feed | Yes | Yes | Yes |
| Financial results | BSE | Financial Results RSS/XML feed | Yes | Yes | Yes |
| Board meetings | BSE | Board Meetings RSS/XML feed | Yes | Yes | Yes |
| Shareholding pattern | BSE | Shareholding Pattern RSS/XML feed | Yes | Yes | Yes |
| Annual reports | BSE | Annual Reports RSS/XML feed | Yes | Yes | Yes |
| Bulk deals | BSE | Public API path discovered, HTTP 403 | No | No | No |
| Block deals | BSE | Public API path discovered, HTTP 403 | No | No | No |
| Company master | BSE | No stable source verified | No | No | No |

## Live GAIL validation

NSE live response counts:

- Equity metadata: 1 company record
- Corporate actions: 20 records
- Announcements: 1,764 records
- Board meetings: 20 records
- Shareholding: 1 record
- Financial results: 111 records
- Annual reports: available
- Block deals: valid JSON response, 0 records outside the active window
- Corporate-action identity: GAIL (India) Limited, ISIN `INE129A01019`

BSE live feed counts:

- Corporate actions: 37 items
- Announcements: 9,422 items
- Financial results: 8 items
- Board meetings: 6 items
- Shareholding patterns: 9 items
- Annual reports: 4 items

The GAIL BSE corporate-action identity matched security code `532155`.

## Automated retrieval assessment

NSE and BSE RSS/JSON sources returned ordinary HTTPS 200 responses and JSON/XML
content in live tests. No CAPTCHA or access-control bypass was used. Dynamic
NSE endpoints were identified from official exchange-owned JavaScript. BSE API
paths for bulk/block deals were publicly visible but HTTP 403 restricted in the
verification environment.

## Restrictions

- NSE archive and API availability can vary by region and network.
- NSE announcements and financial-result lists can be large.
- BSE feeds are recent-feed views and do not represent a complete historical
  database.
- BSE API endpoints remain subject to HTTP 403 restrictions.
- Detailed PDF formats vary and are not downloaded or archived.
