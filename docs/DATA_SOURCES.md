# Official data sources

## NSE official public resources

- Securities master: `https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv`
- Daily bhavcopy: `https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv`
- Corporate actions: `https://www.nseindia.com/api/corporates-corporateActions?index=equities&symbol=<SYMBOL>&from_date=<DD-MM-YYYY>&to_date=<DD-MM-YYYY>`
- Company announcements: `https://www.nseindia.com/api/corporate-announcements?index=equities&symbol=<SYMBOL>&from_date=<DD-MM-YYYY>&to_date=<DD-MM-YYYY>`
- Financial results (current): `https://www.nseindia.com/api/integrated-filing-results?index=equities&symbol=<SYMBOL>&type=Integrated%20Filing-%20Financials`
- Financial results (legacy): `https://www.nseindia.com/api/corporates-financial-results?index=equities&symbol=<SYMBOL>&period=<PERIOD>`
- Board meetings: `https://www.nseindia.com/api/corporate-board-meetings?index=equities&symbol=<SYMBOL>&from_date=<DD-MM-YYYY>&to_date=<DD-MM-YYYY>`
- Event calendar: `https://www.nseindia.com/api/event-calendar?index=equities&symbol=<SYMBOL>`
- Shareholding patterns: `https://www.nseindia.com/api/corporate-share-holdings-master?index=equities&symbol=<SYMBOL>`
- Annual reports: `https://www.nseindia.com/api/annual-reports?index=equities&symbol=<SYMBOL>`
- Company information: `https://www.nseindia.com/api/equity-metainfo?symbol=<SYMBOL>` and `https://www.nseindia.com/api/company-directory?index=equities&symbol=<SYMBOL>`
- Bulk & Block deals (latest session snapshot): `https://www.nseindia.com/api/snapshot-capital-market-largedeal` (CSV mirrors: `https://nsearchives.nseindia.com/content/equities/bulk.csv`, `https://nsearchives.nseindia.com/content/equities/block.csv`)

## BSE official public resources

Public `api.bseindia.com` JSON endpoints require an ordinary session initialized via `GET https://www.bseindia.com/` with `Referer` and `Origin` set to `https://www.bseindia.com`.

- Securities master: `https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w?Group=&Scripcode=<CODE>&industry=&segment=Equity&status=Active`
- Daily bhavcopy: `https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_YYYYMMDD_F_0000.CSV`
- Corporate actions: `https://api.bseindia.com/BseIndiaAPI/api/DefaultData/w?Fdate=<YYYYMMDD>&Purposecode=&TDate=<YYYYMMDD>&ddlcategorys=E&ddlindustrys=&scripcode=<CODE>&segment=0&strSearch=S`
- Company announcements (max 365-day window): `https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w?pageno=1&strCat=-1&strPrevDate=<YYYYMMDD>&strScrip=<CODE>&strSearch=P&strToDate=<YYYYMMDD>&strType=C`
- Financial results (summary table): `https://api.bseindia.com/BseIndiaAPI/api/TabResults_PAR/w?scripcode=<CODE>&tabtype=RESULTS`
- Board meetings: `https://api.bseindia.com/BseIndiaAPI/api/BoardMeeting/w?scripcode=<CODE>`
- Annual reports: `https://api.bseindia.com/BseIndiaAPI/api/AnnualReport_New/w?scripcode=<CODE>`
- Company information: `https://api.bseindia.com/BseIndiaAPI/api/ComHeadernew/w`, `https://api.bseindia.com/BseIndiaAPI/api/getScripHeaderData/w`, `https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w`
- Shareholding pattern (recent-only RSS): `https://www.bseindia.com/Data/XML/ShareholdingPattern_Feed.aspx`
- Bulk deals / Block deals: **Not implemented** (public routes return SPA shell, `error_Bse.html`, or HTTP 403).
