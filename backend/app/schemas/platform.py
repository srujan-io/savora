
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

from app.schemas.product import PlatformProduct
from app.schemas.pricing import CheckoutPricing
from app.schemas.offers import Offer


class PlatformName(str, Enum):
    BLINKIT = "blinkit"
    INSTAMART = "instamart"
    ZEPTO = "zepto"
    AMAZON_NOW = "amazon_now"
    BBNOW = "bbnow"


class AvailabilityStatus(str, Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


class PlatformCart(BaseModel):
    platform: PlatformName

    products: list[PlatformProduct]
    unavailable_items: list[str] = Field(default_factory=list)

    availability: AvailabilityStatus
    pricing: CheckoutPricing

    offers: list[Offer] = Field(default_factory=list)

    estimated_delivery_minutes: int | None = None

    price_checked_at: datetime | None = None
    inventory_checked_at: datetime | None = None

    is_serviceable: bool = False
