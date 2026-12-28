# NSE-data-retriever
This repo contains the sample program that retrieves NSE or BSE information for a company
# NSE/BSE Public Market Data Explorer

A modular Streamlit application for viewing publicly available NSE and BSE market
information. The application uses no broker accounts, API keys, database, or
permanent stock-data archive.

## Features

- NSE/BSE dashboard and source registry
- In-memory NSE equity securities master search
- NSE and BSE daily bhavcopy retrieval from official archives
- Corporate actions, announcements, results, board meetings, shareholding,
  annual reports, deals, and company information displayed as explicit
  limitations until a verified official adapter is available
- Session isolation and inactivity cleanup
- Allowlisted HTTPS-only outbound retrieval
- Unit and opt-in live integration tests

## Local setup

Python 3.14.4 or 3.15.3 is supported. A virtual environment is optional for Docker deployments.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`.

## Docker

```bash
docker build -t nse-bse-market-data .
docker run --rm -p 8501:8501 nse-bse-market-data
```

The container health check uses Streamlit's `/_stcore/health` endpoint.

## Testing

```bash
pytest -m "not integration"
pytest
RUN_LIVE_EXCHANGE_TESTS=1 pytest -m integration
```

Live tests are opt-in and never use mocked responses to claim connectivity.

## Deployment

Use a Docker-compatible platform with outbound HTTPS access. Allocate at least
512 MB RAM and 0.5 CPU initially, with more memory if PDF processing is added.
Expose port 8501 behind an HTTPS reverse proxy or platform TLS termination.
Set `SESSION_TIMEOUT_SECONDS`, `EXCHANGE_CONNECTION_TIMEOUT`,
`EXCHANGE_READ_TIMEOUT`, `MAX_RESPONSE_BYTES`, and `EXCHANGE_USER_AGENT` if needed.

No secrets are required. Cloud egress IP restrictions and exchange availability
must be verified again after deployment.

## Data handling

No Streamlit exchange-data cache decorators are used. Retrieved pandas data
exists only in session memory and can be cleared after inactivity. Browser
closure does not immediately guarantee server-memory erasure. No SQLite,
PostgreSQL, Redis, JSON, CSV, PDF archive, or downloaded-document storage is
used by the application.

