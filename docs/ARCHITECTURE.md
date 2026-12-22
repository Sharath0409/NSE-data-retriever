# Architecture

The application separates source configuration, HTTP retrieval, exchange
adapters, parsing, services, UI, and tests.

- `app.py`: Streamlit navigation and session orchestration
- `config/`: application settings and the official source registry
- `exchanges/`: NSE and BSE adapters
- `retrieval/`: HTTP, HTML, CSV, XML, and PDF helpers
- `modules/`: category-specific parsing modules
- `services/`: normalization, validation, search, health, and session lifecycle
- `ui/`: reserved UI module area for future category-specific views
- `tests/`: unit and opt-in live tests

Data is loaded on user action, processed in memory, rendered to the browser,
and retained only in isolated Streamlit session state until inactivity cleanup.

