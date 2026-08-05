"""Webhook Schemas"""

from typing import Any, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl


class WebhookEventData(BaseModel):
    """Webhook event data"""

    event_type: str = Field(..., description="Event type (e.g., order.created)")
    data: Dict[str, Any] = Field(..., description="Event data payload")


class WebhookPayload(BaseModel):
    """Webhook payload sent to external system"""

    event_id: str
    event_type: str
    timestamp: datetime
    tenant_id: str
    data: Dict[str, Any]


class WebhookConfigRequest(BaseModel):
    """Configure webhook for tenant"""

    webhook_url: HttpUrl = Field(..., description="Webhook receiver URL")
    webhook_secret: str = Field(..., min_length=20, description="Signing secret")


class WebhookTestRequest(BaseModel):
    """Test webhook configuration"""

    webhook_url: HttpUrl
    test_data: Dict[str, Any] = Field(default_factory=dict)


class WebhookEventResponse(BaseModel):
    """Webhook event history"""

    event_id: str
    event_type: str
    status: str  # SUCCESS, FAILED, PERMANENTLY_FAILED
    http_status_code: Optional[int]
    retry_count: int
    created_at: datetime
