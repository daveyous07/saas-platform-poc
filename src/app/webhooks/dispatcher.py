"""
Webhook Dispatcher
Sends events to external systems with HMAC signing and retry logic
"""

import json
import hmac
import hashlib
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal

import httpx
import boto3

from src.app.config import get_settings

logger = logging.getLogger(__name__)


class WebhookDispatcher:
    """Sends webhooks with HMAC signing and retry logic"""

    def __init__(self):
        self.settings = get_settings()
        self.dynamodb = boto3.resource("dynamodb", region_name=self.settings.aws_region)
        self.table = self.dynamodb.Table(self.settings.dynamodb_webhook_events_table)

    def sign_payload(self, payload: Dict[str, Any], secret: str) -> str:
        """
        Generate HMAC signature for webhook payload

        Args:
            payload: Event data to sign
            secret: Signing secret

        Returns:
            HMAC-SHA256 signature
        """
        # Serialize consistently (sorted keys for deterministic output)
        payload_json = json.dumps(payload, sort_keys=True, default=str)

        # Create HMAC-SHA256
        signature = hmac.new(
            secret.encode(),
            payload_json.encode(),
            hashlib.sha256
        ).hexdigest()

        return f"sha256={signature}"

    async def dispatch_event(
        self,
        tenant_id: str,
        event_type: str,
        event_data: Dict[str, Any],
        webhook_url: str,
        webhook_secret: str,
    ) -> str:
        """
        Send webhook event to external system

        Args:
            tenant_id: Tenant identifier
            event_type: Type of event (e.g., "order.created")
            event_data: Event payload
            webhook_url: Destination URL
            webhook_secret: Signing secret

        Returns:
            Event ID
        """
        event_id = f"evt-{datetime.utcnow().isoformat()}"

        try:
            logger.info(f"Dispatching webhook {event_id} to {webhook_url}")

            # Build payload
            payload = {
                "event_id": event_id,
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat(),
                "tenant_id": tenant_id,
                "data": event_data,
            }

            # Sign payload
            signature = self.sign_payload(payload, webhook_secret)

            # Send webhook
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    headers={
                        "X-Signature": signature,
                        "X-Event-Type": event_type,
                        "Content-Type": "application/json",
                    },
                )

            # Store event result
            self._store_event(
                event_id=event_id,
                tenant_id=tenant_id,
                event_type=event_type,
                status="SUCCESS" if response.status_code == 200 else "FAILED",
                http_status=response.status_code,
            )

            logger.info(f"Webhook {event_id} dispatched: {response.status_code}")
            return event_id

        except Exception as e:
            logger.error(f"Webhook dispatch failed: {e}")
            self._store_event(
                event_id=event_id,
                tenant_id=tenant_id,
                event_type=event_type,
                status="FAILED",
                error=str(e),
            )
            raise

    def _store_event(
        self,
        event_id: str,
        tenant_id: str,
        event_type: str,
        status: str,
        http_status: Optional[int] = None,
        error: Optional[str] = None,
    ):
        """Store webhook event in DynamoDB"""
        try:
            retry_time = datetime.utcnow() + timedelta(hours=1)

            item = {
                "event_id": event_id,
                "tenant_id": tenant_id,
                "event_type": event_type,
                "status": status,
                "http_status_code": http_status or 0,
                "error_message": error or "",
                "retry_count": 0,
                "created_at": datetime.utcnow().isoformat(),
                "ttl": int((datetime.utcnow() + timedelta(days=90)).timestamp()),
            }

            if status == "FAILED":
                item["retry_time"] = int(retry_time.timestamp())

            self.table.put_item(Item=item)

        except Exception as e:
            logger.error(f"Failed to store webhook event: {e}")


# Singleton
_dispatcher: Optional[WebhookDispatcher] = None


def get_webhook_dispatcher() -> WebhookDispatcher:
    """Get webhook dispatcher"""
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = WebhookDispatcher()
    return _dispatcher
