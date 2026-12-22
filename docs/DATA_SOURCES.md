# Official data sources

## Verified source URLs

- NSE equity securities master:
  `https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv`
- NSE daily bhavcopy template:
  `https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv`
- NSE connectivity: `https://www.nseindia.com/`
- BSE daily bhavcopy template:
  `https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_YYYYMMDD_F_0000.CSV`

## NSE corporate and regulatory disclosures

Verified official JSON endpoints:

- Corporate actions: `https://www.nseindia.com/api/corporates-corporateActions?index=equities&symbol=<SYMBOL>`
- Announcements: `https://www.nseindia.com/api/corporate-announcements?index=equities&symbol=<SYMBOL>`
- Financial results: `https://www.nseindia.com/api/corporates-financial-results?index=equities&symbol=<SYMBOL>&period=<PERIOD>`
- Board meetings: `https://www.nseindia.com/api/corporate-board-meetings?index=equities&symbol=<SYMBOL>`
- Shareholding patterns: `https://www.nseindia.com/api/shareholding-patterns-sdd?index=equities&symbol=<SYMBOL>`
- Annual reports: `https://www.nseindia.com/api/annual-reports?index=equities&symbol=<SYMBOL>`
- Company metadata: `https://www.nseindia.com/api/equity-metainfo?symbol=<SYMBOL>`
- Company directory: `https://www.nseindia.com/api/company-directory?index=equities&symbol=<SYMBOL>`
- Block deals: `https://www.nseindia.com/api/NextApi/apiClient/egrApi?functionName=getEGRBlockDealData`

These URLs were discovered from NSE pages and exchange-owned JavaScript. Live
HTTPS requests returned JSON with validated GAIL identity fields.

## BSE corporate and regulatory disclosures

Verified official RSS/XML feeds:

- Corporate actions: `https://www.bseindia.com/data/XML/CorpActionFeed.aspx`
- Announcements: `https://www.bseindia.com/data/xml/announcements.aspx`
- Financial results: `https://www.bseindia.com/data/XML/FinancialResultsFeed.aspx`
- Board meetings: `https://www.bseindia.com/data/XML/BoardMeetingsFeed.aspx`
- Shareholding patterns: `https://www.bseindia.com/Data/XML/ShareholdingPattern_Feed.aspx`
- Annual reports: `https://www.bseindia.com/Data/XML/AnnualReportFeed.aspx`
- BSE connectivity: `https://www.bseindia.com/`

NSE/BSE category pages may require normal browser interactions or use dynamic
interfaces not suitable for reliable credential-free official-data extraction.
These categories are marked unavailable rather than replaced with unofficial
third-party data.
