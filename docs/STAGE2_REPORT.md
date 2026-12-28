# Stage 2 — Production Readiness & Data Reliability Report

Date: 2026-12-28
Repository: Sharath0409/NSE-data-retriever

## 1. Initial baseline

- The Stage 1 baseline remained intact: the worktree had no staged or unstaged changes at the start of Stage 2 verification.
- Host baseline before Stage 2 changes: **38 passed, 6 live tests skipped** on Python 3.14.2.
- Stage 2 live suite baseline probe had **5 pass, 1 fail**: BSE Annual Reports was empty and the test incorrectly required at least one item.
- Stage 2 implementation kept the existing NSE/BSE live retrieval paths and did not add caching, databases, broker integrations, credentials, or persistent stock-data storage.

## 2. Data-quality findings

| Category | Finding |
|---|---|
| NSE company/securities master | Live GAIL, RELIANCE, INFY and SBIN identities matched official master rows and ISINs. |
| NSE corporate actions | Live GAIL records were identified correctly; date normalization now produces ISO dates. |
| NSE announcements | Live GAIL response contained 1765 records. Announcement dates and official document URL handling are normalized; document links are restricted to official exchange domains. |
| NSE financial results | Live GAIL response contained 111 records; consolidated/standalone basis and reporting dates are preserved. Missing values remain missing rather than zero. |
| NSE board meetings | Live GAIL response contained 20 records; meeting dates are normalized. |
| NSE shareholding | Live GAIL response contained one 31-MAR-2025 report. Reporting period and beneficial-owner date are normalized. |
| NSE annual reports | Live GAIL response contained 17 records. Missing financial-year endpoints are not fabricated. |
| NSE bulk/block deals | Live payload was valid JSON and returned no records in the current window. The normalizer now returns an empty frame instead of manufacturing a synthetic deal record. |
| NSE company information | Live GAIL metadata and ISIN were verified. |
| BSE corporate actions | Live JSON API returned records; no filing publication timestamp is exposed by the implemented response. |
| BSE announcements | Live JSON API returned records within the maximum 365-day request window. |
| BSE financial results | Live JSON summary API returned records. |
| BSE board meetings | Live JSON API returned records; no filing publication timestamp is exposed by the implemented response. |
| BSE shareholding | Live RSS feed returned 17 recent records; company-specific history remains unverified. |
| BSE annual reports | Live JSON API returned no items in the test window. This is treated as “no records returned,” not source failure. |
| BSE bhavcopy | Existing official direct CSV/ZIP handling remains. Live test configuration in this session did not provide a direct historical bhavcopy success. |

Duplicate rows are removed by `validate_dataframe`; missing values are preserved as null/empty, not converted to zero. Corporate-action, filing-publication, board-meeting, shareholding and annual-report periods use source fields explicitly rather than guessing.

## 3. Source-reliability findings

Implemented improvements:

- HTTPS-only allowlist enforcement.
- Per-request connect/read timeout.
- 403 is not retried.
- 429 uses bounded retries and a capped `Retry-After` delay.
- 500/502/503/504/408 use bounded exponential retries.
- Timeout retries are bounded and back off.
- Redirects are not followed automatically; each redirect destination is allowlist-validated and chains are limited to five.
- Responses are downloaded in bounded 64 KiB chunks with a 25 MB default limit.
- Interrupted downloads and size overruns report explicit retrieval errors.
- NSE `_get_json` distinguishes HTML and invalid JSON from valid JSON.
- BSE bhavcopy distinguishes empty, HTML, invalid ZIP and invalid CSV bodies.
- Source registry records HTTP status, successful retrieval time, verification state and failure reason.

Known source status:

- BSE bulk deals: HTTP 403/unavailable.
- BSE block deals: HTTP 403/unavailable.
- BSE shareholding: recent-only RSS; company-specific historical retrieval unverified.
- NSE latest-session bulk/block filtering remains limited by the exchange payload.
- A live NSE no-record window is distinct from retrieval failure.

## 4. Performance measurements

No HTTP, Streamlit or persistent cache was introduced.

### Live Stage 2 measurements

| Operation | Result |
|---|---:|
| NSE equity master | 148.3 ms, 2676 rows |
| NSE GAIL corporate actions | 2075.3 ms, 20 records |
| NSE GAIL announcements | 1935.2 ms, 1765 records |
| NSE GAIL financial results | 1889.1 ms, 111 records |
| NSE GAIL board meetings | 2125.7 ms, 20 records |
| NSE GAIL shareholding | 1916.4 ms, 1 record |
| NSE GAIL annual reports | 2110.7 ms, 17 records |
| NSE GAIL company information | 6522.2 ms, 19 fields |
| NSE block deals | 1075.4 ms |
| BSE corporate actions | 166.5 ms, 46 records |
| BSE announcements | 1118.5 ms, 11095 records |
| BSE financial results | 809.6 ms, 7 records |
| BSE board meetings | 959.6 ms, 5 records |
| BSE shareholding | 975.8 ms, 17 records |
| BSE annual reports | 1137.0 ms, 0 records |

Tracing peak memory during the combined live sample was 19,772,726 bytes. Large tables are height-limited to 600 px and document links are represented as Streamlit link columns.

A repeatable before/after benchmark suite was not present in the Stage 1 baseline, so before/after deltas for app startup and every category are not claimed. This remains an outstanding performance-reporting blocker.

## 5. Company-search verification

Live and master-search verification passed:

| Search | Verified company | NSE symbol | ISIN |
|---|---|---|---|
| GAIL | GAIL (India) Limited | GAIL | INE129A01019 |
| RELIANCE | Reliance Industries Limited | RELIANCE | INE002A01018 |
| INFY | Infosys Limited | INFY | INE009A01021 |
| SBIN | State Bank of India | SBIN | INE062A01020 |

Search now prioritizes exact symbol/ISIN matches before partial matches and reports ambiguous or unresolved results. Ambiguous and invalid input behavior is covered in unit tests; live master rows are not silently substituted.

## 6. UI improvements

- Added parameter-signature stale-result clearing for exchange, symbol and period changes.
- Retrieve / Refresh always initiates a fresh official exchange request.
- Added visible freshness text instead of relying on truncated metric cards.
- Empty, success and retrieval-error states are explicitly separated.
- Large result tables have bounded height.
- Document URLs use Streamlit `LinkColumn`.
- Company search distinguishes exact match, no match and multiple matches.
- Desktop and mobile headless Chromium sessions loaded successfully.
- Browser navigation reached every sidebar section and live GAIL corporate actions were retrieved in Chromium.

## 7. Security audit

Pass:

- HTTP is rejected; HTTPS is required.
- Initial, redirected and document URLs are allowlisted.
- Redirect chains are bounded and cross-domain redirects are rejected.
- Private and arbitrary hosts are not server-side requested.
- Response size is bounded.
- HTML and invalid JSON are reported instead of rendered or parsed as data.
- No database or stock-data files.
- Session data remains in memory and expires.
- Docker runs as a dedicated non-root user.
- `.vscode` is excluded from Docker build context.
- `pip check` reported no broken requirements.

The PyMuPDF 1.26.7 deprecation warning for `typing.ByteString`/`collections.abc.ByteString` remains a Python 3.17 warning. It was not upgraded because it is unnecessary for the requested runtime support.

## 8. Production-readiness findings

- Python 3.14.2 host suite: 38 passed, 6 live tests skipped.
- Python 3.14.4 Docker suite: 44 passed.
- Python 3.15.3 Docker suite: 44 passed.
- Docker 3.15.3 build and startup passed.
- Docker health endpoint returned `ok`.
- Docker container reported Python 3.15.3.
- Container BSE outbound HTTP returned HTTP 200.
- Container NSE outbound was attempted; the curl session reported an HTTP/2 stream interruption, while application live NSE Python requests passed on the host and in the 3.14.4/3.15.3 suites.
- Docker shutdown was graceful.
- Docker is non-root and includes a health check.
- No public deployment or GitHub push occurred.

## 9. Files changed

The implementation changed 22 source, test or configuration files:

- app.py
- .dockerignore
- Dockerfile
- README.md
- config/settings.py
- config/source_registry.py
- exchanges/nse_client.py
- modules/announcements.py
- modules/annual_reports.py
- modules/board_meetings.py
- modules/bulk_block_deals.py
- modules/company_information.py
- modules/corporate_actions.py
- modules/financial_results.py
- modules/shareholding.py
- retrieval/http_client.py
- services/company_search.py
- services/data_normalizer.py
- services/data_validator.py
- tests/test_data_validation.py
- tests/test_disclosure_modules.py
- tests/test_live_connectivity.py
- docs/STAGE2_REPORT.md

Existing staged work was not reset, overwritten, unstaged or discarded.

## 10. Dependency changes

- No `requirements.txt` version changes.
- No dependency was added to the application.
- Playwright and browser libraries were used only in temporary browser-verification tooling outside the repository.

## 11. Test results

| Environment | Result |
|---|---|
| Host Python 3.14.2 unit/parser suite | 38 passed, 6 skipped |
| Python 3.14.4 Docker unit/live suite | 44 passed |
| Python 3.15.3 Docker unit/live suite | 44 passed |
| Live NSE/BSE suite on Docker 3.14.4 | Included in 44 passed |
| Live NSE/BSE suite on Docker 3.15.3 | Included in 44 passed |
| Docker build Python 3.15.3 | Passed |
| Docker build Python 3.14.4 | Passed |
| Health check | Passed |
| Headless Chromium desktop/mobile | Passed |
| Chromium category navigation | 10 category sections visited |

## 12. Known limitations

- BSE bulk deals remain HTTP 403/unavailable.
- BSE block deals remain HTTP 403/unavailable.
- BSE shareholding is recent RSS only; company-specific history is unverified.
- BSE announcements cannot provide unrestricted history through one API request: the announcement API accepts a maximum 365-day window and history beyond that must be addressed only through additional bounded requests or separate sources.
- BSE corporate actions and board meetings do not expose a reliable filing publication timestamp in the implemented JSON API responses; the application leaves publication_timestamp empty.
- NSE latest-session bulk/block response filtering remains limited.
- BSE Annual Reports live feed can return valid XML with no items.
- BSE company master is not implemented.
- Repeatable Stage 1-to-Stage 2 before/after performance baselines remain unavailable.
- Live browser verification covered the GAIL live flow and category navigation, not a complete live retrieval workflow for every category.
- Opt-in live pytest coverage includes multiple controlled NSE/BSE companies and several market-wide categories, but browser automation is not a repository test suite and complete per-category browser verification remains outstanding.

## 13. Outstanding blockers

- Browser verification of every category live retrieval could not be completed for this report.
- Exact host Python 3.14.4 was unavailable; exact 3.14.4 was verified in Docker.
- A repeatable initial-load and per-category before/after benchmark from Stage 1 was unavailable.
- Public deployment and GitHub push are intentionally not performed.

## Final classification

**PARTIAL — Some mandatory requirements remain unverified or blocked.**
