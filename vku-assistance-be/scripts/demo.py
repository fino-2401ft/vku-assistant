"""Run the API on this machine without Docker, AWS or login. Needs Ollama and a local index.

    python -m scripts.ingest     # once, and again whenever data/ changes
    python -m scripts.demo       # http://127.0.0.1:8000

Chat history lives in memory and is lost when the process stops.
"""

import os

os.environ.update(
    AUTH_DISABLED="true",
    DYNAMODB_ENDPOINT="",
    S3_BUCKET="",
    RATE_LIMIT="60/minute",
    AWS_ACCESS_KEY_ID="demo",
    AWS_SECRET_ACCESS_KEY="demo",
)

import uvicorn  # noqa: E402
from moto import mock_aws  # noqa: E402

from scripts.create_tables import create_messages_table  # noqa: E402

if __name__ == "__main__":
    with mock_aws():
        create_messages_table()
        uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
