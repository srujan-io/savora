
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    ESTIMATED = "estimated"
    UNKNOWN = "unknown"


class FeeComponent(BaseModel):
    amount: Decimal | None = Field(default=None, ge=0)
    status: VerificationStatus = VerificationStatus.UNKNOWN


class CheckoutPricing(BaseModel):
    product_subtotal: Decimal = Field(ge=0)

    delivery_fee: FeeComponent
    handling_fee: FeeComponent
    platform_fee: FeeComponent
    surge_fee: FeeComponent
    small_cart_fee: FeeComponent
    packaging_fee: FeeComponent
    other_charges: FeeComponent

    coupon_discount: Decimal = Field(default=Decimal("0"), ge=0)
    payment_discount: Decimal = Field(default=Decimal("0"), ge=0)
    membership_discount: Decimal = Field(default=Decimal("0"), ge=0)

    final_total: Decimal | None = Field(default=None, ge=0)
    total_status: VerificationStatus = VerificationStatus.UNKNOWN
