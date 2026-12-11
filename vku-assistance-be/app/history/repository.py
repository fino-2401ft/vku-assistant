"""Chat history in DynamoDB.

One conversation per user:
    table  vku-assistant-messages
    PK     userId     (Cognito sub)
    SK     messageId  (ULID -> sorted by time)

Every key is built from the userId taken from the JWT, so a user can never
read or modify another user's messages. History is never deleted.
"""

from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from ulid import ULID

from app.config import get_settings
from app.history.models import HistoryPage, Message, Source


class MessageNotFound(Exception):
    pass


class HistoryRepository:
    def __init__(self, table):
        self.table = table

    # ---- write ----
    def add_message(
        self,
        user_id: str,
        role: str,
        content: str,
        sources: list[dict] | None = None,
        latency_ms: int | None = None,
        truncated: bool = False,
    ) -> Message:
        item = {
            "userId": user_id,
            "messageId": str(ULID()),
            "role": role,
            "content": content,
            "createdAt": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        if sources:
            item["sources"] = sources
        if latency_ms is not None:
            item["latencyMs"] = latency_ms
        if truncated:
            item["truncated"] = True
        self.table.put_item(Item=item)
        return _to_message(item)

    def set_feedback(self, user_id: str, message_id: str, value: str) -> None:
        try:
            self.table.update_item(
                Key={"userId": user_id, "messageId": message_id},
                UpdateExpression="SET feedback = :v",
                ConditionExpression="attribute_exists(messageId) AND #r = :assistant",
                ExpressionAttributeNames={"#r": "role"},
                ExpressionAttributeValues={":v": value, ":assistant": "assistant"},
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise MessageNotFound(message_id) from exc
            raise

    # ---- read ----
    def list_messages(
        self, user_id: str, limit: int = 30, cursor: str | None = None
    ) -> HistoryPage:
        """Newest first. `cursor` = messageId of the oldest message already shown."""
        kwargs = {
            "KeyConditionExpression": Key("userId").eq(user_id),
            "ScanIndexForward": False,
            "Limit": limit,
        }
        if cursor:
            kwargs["ExclusiveStartKey"] = {"userId": user_id, "messageId": cursor}
        resp = self.table.query(**kwargs)
        last = resp.get("LastEvaluatedKey")
        return HistoryPage(
            messages=[_to_message(i) for i in resp.get("Items", [])],
            nextCursor=last["messageId"] if last else None,
        )

    def recent_messages(self, user_id: str, n: int) -> list[Message]:
        """Last n messages in chronological order (context for the LLM)."""
        if n <= 0:
            return []
        return list(reversed(self.list_messages(user_id, limit=n).messages))

    def ping(self) -> bool:
        self.table.load()
        return True


def _to_message(item: dict) -> Message:
    latency = item.get("latencyMs")
    return Message(
        messageId=item["messageId"],
        role=item["role"],
        content=item["content"],
        createdAt=item["createdAt"],
        sources=[Source(**s) for s in item.get("sources", [])],
        latencyMs=int(latency) if isinstance(latency, (int, Decimal)) else None,
        truncated=bool(item.get("truncated", False)),
        feedback=item.get("feedback"),
    )


def dynamodb_resource():
    s = get_settings()
    kwargs = {"region_name": s.aws_region}
    if s.dynamodb_endpoint:
        # DynamoDB Local accepts any credentials.
        kwargs.update(
            endpoint_url=s.dynamodb_endpoint,
            aws_access_key_id="local",
            aws_secret_access_key="local",
        )
    return boto3.resource("dynamodb", **kwargs)


@lru_cache
def get_history_repo() -> HistoryRepository:
    return HistoryRepository(dynamodb_resource().Table(get_settings().dynamodb_table))
