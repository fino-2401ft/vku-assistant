import os

import boto3
import pytest
from moto import mock_aws

# Test settings (must be set before app.config is imported anywhere).
os.environ.update(
    {
        "AUTH_DISABLED": "true",
        "AWS_REGION": "us-east-1",
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "DYNAMODB_ENDPOINT": "",
        "DYNAMODB_TABLE": "test-messages",
        "WARM_UP_MODELS": "false",
    }
)


@pytest.fixture
def table():
    from scripts.create_tables import create_messages_table

    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        yield create_messages_table(resource, "test-messages")


@pytest.fixture
def repo(table):
    from app.history.repository import HistoryRepository

    return HistoryRepository(table)
