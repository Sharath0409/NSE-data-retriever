# Known limitations

The following categories are not fully implemented until a reliable official
credential-free retrieval adapter is verified:

- BSE bhavcopy: live verification succeeded for the direct official CSV URL on
  several trading dates. The legacy `EQDDMMYY_CSV.ZIP` URL now returns HTML.
- BSE bulk deals: the public API endpoint was reached but returned HTTP 403
  in the current environment and is not implemented.
- BSE block deals: the public API endpoint was reached but returned HTTP 403
  in the current environment and is not implemented.
- BSE company master: no stable public company-master file was verified.
- NSE announcements and financial-results feeds can return large result sets;
  applications should keep requests symbol-specific and controlled.

Live exchange access depends on host network, geographic location, rate limits,
certificate validation, and exchange protection mechanisms. The application
does not bypass protections or perform browser fingerprint evasion.
