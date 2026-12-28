import os


APP_TITLE = "NSE/BSE Public Market Data Explorer"
PYTHON_VERSION = "3.15"
CONNECTION_TIMEOUT = float(os.getenv("EXCHANGE_CONNECTION_TIMEOUT", "10"))
READ_TIMEOUT = float(os.getenv("EXCHANGE_READ_TIMEOUT", "30"))
MAX_RESPONSE_BYTES = int(os.getenv("MAX_RESPONSE_BYTES", "25_000_000"))
SESSION_TIMEOUT_SECONDS = int(os.getenv("SESSION_TIMEOUT_SECONDS", "1800"))
USER_AGENT = os.getenv(
    "EXCHANGE_USER_AGENT",
    "NSE-BSE-Public-Market-Data-Explorer/1.0 (public-data viewer)",
)

