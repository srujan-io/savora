
from datetime import datetime
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field


class OfferType(str, Enum):
    COUPON = "coupon"
    BANK = "bank"
    UPI = "upi"
    MEMBERSHIP = "membership"
    PLATFORM_PROMOTION = "platform_promotion"


class OfferStatus(str, Enum):
    DISCOVERED = "discovered"
    ELIGIBLE = "eligible"
    INELIGIBLE = "ineligible"
    VERIFIED = "verified"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


class Offer(BaseModel):
    offer_id: str
    platform: str
    title: str
    offer_type: OfferType

    coupon_code: str | None = None
    discount_amount: Decimal | None = Field(default=None, ge=0)
    discount_percentage: Decimal | None = Field(default=None, ge=0, le=100)

    minimum_order_value: Decimal = Field(default=Decimal("0"), ge=0)
    maximum_discount: Decimal | None = Field(default=None, ge=0)

    payment_methods: list[str] = Field(default_factory=list)
    eligible_memberships: list[str] = Field(default_factory=list)

    can_stack: bool = False
    expires_at: datetime | None = None
    excluded_offer_ids: list[str] = Field(default_factory=list)
    status: OfferStatus = OfferStatus.UNKNOWN
    terms: str | None = None
