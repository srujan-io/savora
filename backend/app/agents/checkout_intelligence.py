from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.engines.offer_engine import (
    OfferEvaluation,
    OfferEvaluationResult,
    evaluate_offers,
)
from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import Offer, OfferStatus, OfferType
from app.schemas.platform import PlatformCart


class OfferInformation(BaseModel):
    """Raw or mock offer information supplied by a platform adapter."""

    offer_id: str
    offer_type: OfferType
    title: str
    description: str | None = None
    terms: str | None = None
    coupon_code: str | None = None
    discount_amount: Decimal | None = None
    discount_percentage: Decimal | None = None
    minimum_order_value: Decimal = Decimal("0")
    maximum_discount: Decimal | None = None
    payment_methods: list[str] = Field(default_factory=list)
    eligible_memberships: list[str] = Field(default_factory=list)
    can_stack: bool = False
    expires_at: datetime | None = None
    excluded_offer_ids: list[str] = Field(default_factory=list)
    status: OfferStatus = OfferStatus.DISCOVERED


class OfferInterpretationProvider(ABC):
    """Converts discovered offer information into the common Offer schema."""

    @abstractmethod
    def interpret(
        self,
        information: OfferInformation,
        platform: str,
    ) -> Offer:
        pass


class DeterministicMockOfferProvider(OfferInterpretationProvider):
    """Passes through explicitly supplied mock offer fields without inference."""

    def interpret(
        self,
        information: OfferInformation,
        platform: str,
    ) -> Offer:
        return Offer(
            offer_id=information.offer_id,
            platform=platform,
            title=information.title,
            offer_type=information.offer_type,
            coupon_code=information.coupon_code,
            discount_amount=information.discount_amount,
            discount_percentage=information.discount_percentage,
            minimum_order_value=information.minimum_order_value,
            maximum_discount=information.maximum_discount,
            payment_methods=information.payment_methods,
            eligible_memberships=information.eligible_memberships,
            can_stack=information.can_stack,
            expires_at=information.expires_at,
            excluded_offer_ids=information.excluded_offer_ids,
            status=information.status,
            terms=information.terms,
        )


class CheckoutIntelligenceResult(BaseModel):
    discovered_offers: list[Offer]
    eligible_offers: list[OfferEvaluation]
    ineligible_offers: list[OfferEvaluation]
    unknown_offers: list[OfferEvaluation]
    best_valid_discount_combination: OfferEvaluationResult


class CheckoutIntelligenceAgent:
    """Discovers offers, then delegates validation and discount selection."""

    def __init__(
        self,
        provider: OfferInterpretationProvider | None = None,
    ):
        self.provider = (
            provider or DeterministicMockOfferProvider()
        )

    def analyze(
        self,
        platform_cart: PlatformCart,
        request: ShoppingCartRequest,
        available_offer_information: list[OfferInformation],
    ) -> CheckoutIntelligenceResult:
        discovered = [
            self.provider.interpret(information, platform_cart.platform.value)
            for information in available_offer_information
        ]

        evaluation = evaluate_offers(
            request,
            discovered,
            platform_cart.pricing.product_subtotal,
        )

        eligible = [
            item
            for item in evaluation.evaluations
            if item.eligibility_status
            in {OfferStatus.ELIGIBLE, OfferStatus.VERIFIED}
        ]
        ineligible = [
            item
            for item in evaluation.evaluations
            if item.eligibility_status
            in {
                OfferStatus.INELIGIBLE,
                OfferStatus.EXPIRED,
                OfferStatus.DISCOVERED,
            }
        ]
        unknown = [
            item
            for item in evaluation.evaluations
            if item.eligibility_status == OfferStatus.UNKNOWN
        ]

        return CheckoutIntelligenceResult(
            discovered_offers=discovered,
            eligible_offers=eligible,
            ineligible_offers=ineligible,
            unknown_offers=unknown,
            best_valid_discount_combination=evaluation,
        )