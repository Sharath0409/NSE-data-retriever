# Deployment

## Container build

The container uses `python:3.15-slim` with pinned prebuilt-wheel dependencies.

```bash
docker build -t nse-bse-public-market-explorer .
docker run --rm -p 8501:8501 nse-bse-public-market-explorer
```

## Environment

The application has no required secrets. Optional settings:

- `SESSION_TIMEOUT_SECONDS` (default `1800`)
- `EXCHANGE_CONNECTION_TIMEOUT` (default `10`)
- `EXCHANGE_READ_TIMEOUT` (default `30`)
- `MAX_RESPONSE_BYTES` (default `25000000`)
- `EXCHANGE_USER_AGENT`

## Hosting

Deploy behind HTTPS on a Docker-compatible platform. Permit outbound TCP 443
to `nseindia.com`, `nsearchives.nseindia.com`, `bseindia.com`, and
`api.bseindia.com`. Verify egress access after deployment because exchange
controls may reject shared or cloud IP ranges.

This repository does not include infrastructure deployment or public hosting
credentials.
