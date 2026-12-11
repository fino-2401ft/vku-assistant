"""Create the DynamoDB chat-history table (DynamoDB Local or AWS).

python -m scripts.create_tables
"""

from botocore.exceptions import ClientError

from app.config import get_settings
from app.history.repository import dynamodb_resource


def create_messages_table(resource=None, name: str | None = None):
    resource = resource or dynamodb_resource()
    name = name or get_settings().dynamodb_table
    try:
        table = resource.create_table(
            TableName=name,
            KeySchema=[
                {"AttributeName": "userId", "KeyType": "HASH"},
                {"AttributeName": "messageId", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "userId", "AttributeType": "S"},
                {"AttributeName": "messageId", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        print(f"Created table {name}")
        return table
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ResourceInUseException":
            print(f"Table {name} already exists")
            return resource.Table(name)
        raise


if __name__ == "__main__":
    create_messages_table()
