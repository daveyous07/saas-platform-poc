"""
Webhook Retry Worker
Implements exponential backoff retry logic for failed webhooks

Retry Strategy:
- Attempt 1: Immediate
- Attempt 2: 1 minute delay
- Attempt 3: 5 minutes delay
- Attempt 4: 30 minutes delay
- Attempt 5: 2 hours delay
- Give up after 5 attempts
"""

import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta

import boto3

from src.app.config import get_settings

logger = logging.getLogger(__name__)

RETRY_DELAYS = [
    0,      # Attempt 1: Immediate
    60,     # Attempt 2: 1 minute
    300,    # Attempt 3: 5 minutes
    1800,   # Attempt 4: 30 minutes
    7200,   # Attempt 5: 2 hours
]

MAX_RETRIES = len(RETRY_DELAYS) - 1


class WebhookRetryWorker:
    """Retries failed webhooks with exponential backoff"""

    def __init__(self):
        self.settings = get_settings()
        self.dynamodb = boto3.resource("dynamodb", region_name=self.settings.aws_region)
        self.table = self.dynamodb.Table(self.settings.dynamodb_webhook_events_table)

    def get_failed_webhooks(self, batch_size: int = 50) -> List[Dict[str, Any]]:
        """
        Get webhooks ready for retry

        Uses GSI: status-created_at-index
        Queries for FAILED status with retry_time <= now

        Args:
            batch_size: Max webhooks to process

        Returns:
            List of webhook events
        """
        try:
            now = int(datetime.utcnow().timestamp())

            response = self.table.query(
                IndexName="status-created_at-index",
                KeyConditionExpression="status = :status",
                FilterExpression="retry_time <= :now",
                ExpressionAttributeValues={
                    ":status": "FAILED",
                    ":now": now,
                },
                Limit=batch_size,
            )

            return response.get("Items", [])

        except Exception as e:
            logger.error(f"Failed to query failed webhooks: {e}")
            return []

    def schedule_retry(
        self,
        event_id: str,
        tenant_id: str,
        attempt_number: int,
    ) -> bool:
        """
        Schedule webhook for retry

        Args:
            event_id: Event ID
            tenant_id: Tenant ID
            attempt_number: Current attempt number

        Returns:
            True if scheduled, False if max retries exceeded
        """
        try:
            if attempt_number >= MAX_RETRIES:
                # Mark as permanently failed
                self.table.update_item(
                    Key={
                        "tenant_id": tenant_id,
                        "event_id": event_id,
                    },
                    UpdateExpression="SET #status = :status, updated_at = :now",
                    ExpressionAttributeNames={"#status": "status"},
                    ExpressionAttributeValues={
                        ":status": "PERMANENTLY_FAILED",
                        ":now": datetime.utcnow().isoformat(),
                    },
                )

                logger.warning(
                    f"Webhook {event_id} permanently failed after {MAX_RETRIES} attempts"
                )
                return False

            # Calculate next retry time
            delay_seconds = RETRY_DELAYS[attempt_number]
            next_retry = datetime.utcnow() + timedelta(seconds=delay_seconds)

            # Schedule retry
            self.table.update_item(
                Key={
                    "tenant_id": tenant_id,
                    "event_id": event_id,
                },
                UpdateExpression="SET retry_time = :retry_time, retry_count = :attempt",
                ExpressionAttributeValues={
                    ":retry_time": int(next_retry.timestamp()),
                    ":attempt": attempt_number + 1,
                },
            )

            logger.info(
                f"Webhook {event_id} scheduled for retry at {next_retry} "
                f"(attempt {attempt_number + 1}/{MAX_RETRIES})"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to schedule retry: {e}")
            return False


def get_retry_worker() -> WebhookRetryWorker:
    """Get webhook retry worker"""
    return WebhookRetryWorker()
