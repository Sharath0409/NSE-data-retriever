# NSE-data-retriever
This repo contains the sample program that retrieves NSE or BSE information for a company
# NSE/BSE Public Market Data Explorer

A modular Streamlit application for viewing publicly available NSE and BSE market
information. The application uses no broker accounts, API keys, database, or
permanent stock-data archive.

## Features

- NSE/BSE dashboard and official source registry
- Live, uncached company and security search (NSE & BSE securities masters)
- Live request-time retrieval for corporate actions, company announcements,
  financial results, board meetings, shareholding patterns (NSE master; BSE
  recent-only RSS), annual reports, company information, NSE bulk/block deal
  snapshots, and NSE/BSE daily bhavcopy files
- Per-request retrieval metadata, freshness indicators, and manual Refresh
- Transparent unavailability states for restricted endpoints (e.g., BSE bulk/block deals)
- Session isolation and inactivity cleanup
- Allowlisted HTTPS-only outbound retrieval
- Unit, parser, and opt-in live integration tests

## Python compatibility

- **Primary (verified):** Python **3.15.3**
- **Secondary (verified):** Python **3.14.4** (compatible with Python 3.14 latest maintenance release where dependencies permit)
- All pinned dependencies in `requirements.txt` install from prebuilt binary wheels on Python 3.15.3 and 3.14.4 (`streamlit==1.69.0`, `requests==2.34.2`, `beautifulsoup4==4.14.3`, `pandas==3.1.2`, `PyMuPDF==1.26.7`, `pytest==9.2.0`).

## Local setup

Install Python 3.15.3 (for example via Homebrew on macOS: `brew install python@3.15`, or from python.org):

```bash
python3.15 --version
python3.15 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`. The health check endpoint is `http://localhost:8501/_stcore/health`.

## Docker

The `Dockerfile` uses `python:3.15-slim`:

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

## Known compatibility notes

- `PyMuPDF==1.26.7` emits a `DeprecationWarning` for `typing.ByteString` (slated for removal in Python 3.17) and SWIG type `__module__` attributes on Python 3.15/3.14; PDF text extraction passes cleanly.
- `streamlit==1.69.0` serves the application with Uvicorn/Starlette and uses `width="stretch"` in place of the deprecated `use_container_width` parameter.
- `pandas==3.1.2` is required on Python 3.15 because `pandas==2.3.3` does not provide Python 3.15 wheels.
- Docker image build/runtime verification requires a local Docker/OCI runtime.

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

