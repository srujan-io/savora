from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import Offer, OfferStatus, OfferType
from app.schemas.pricing import VerificationStatus


ZERO = Decimal("0")
HUNDRED = Decimal("100")


class OfferEvaluation(BaseModel):
    offer_id: str
    eligibility_status: OfferStatus
    calculated_discount: Decimal
    rejection_reason: str | None = None
    applicable_conditions: list[str]
    verification_status: VerificationStatus


class OfferEvaluationResult(BaseModel):
    evaluations: list[OfferEvaluation]
    applied_offer_ids: list[str]
    total_discount: Decimal


def _normalized_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _verification_status(
    offer_status: OfferStatus,
) -> VerificationStatus:
    if offer_status == OfferStatus.VERIFIED:
        return VerificationStatus.VERIFIED
    if offer_status == OfferStatus.ELIGIBLE:
        return VerificationStatus.ESTIMATED
    return VerificationStatus.UNKNOWN


def evaluate_offer(
    offer: Offer,
    request: ShoppingCartRequest,
    product_subtotal: Decimal,
    *,
    evaluation_time: datetime | None = None,
) -> OfferEvaluation:
    conditions: list[str] = []

    if offer.status == OfferStatus.EXPIRED:
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.EXPIRED,
            calculated_discount=ZERO,
            rejection_reason="Offer has expired",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.VERIFIED,
        )

    if offer.status == OfferStatus.UNKNOWN:
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.UNKNOWN,
            calculated_discount=ZERO,
            rejection_reason="Offer terms have not been verified",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.UNKNOWN,
        )

    if offer.status == OfferStatus.DISCOVERED:
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.DISCOVERED,
            calculated_discount=ZERO,
            rejection_reason="Offer eligibility has not been established",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.UNKNOWN,
        )

    if offer.status == OfferStatus.INELIGIBLE:
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.INELIGIBLE,
            calculated_discount=ZERO,
            rejection_reason="Offer is marked ineligible",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.VERIFIED,
        )

    current_time = evaluation_time or datetime.now(timezone.utc)
    if offer.expires_at is not None:
        conditions.append("Expiration time")
        if _normalized_time(offer.expires_at) <= _normalized_time(
            current_time
        ):
            return OfferEvaluation(
                offer_id=offer.offer_id,
                eligibility_status=OfferStatus.EXPIRED,
                calculated_discount=ZERO,
                rejection_reason="Offer has expired",
                applicable_conditions=conditions,
                verification_status=VerificationStatus.VERIFIED,
            )

    if product_subtotal < offer.minimum_order_value:
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.INELIGIBLE,
            calculated_discount=ZERO,
            rejection_reason=(
                "Product subtotal is below the minimum order value"
            ),
            applicable_conditions=[
                f"Minimum order value: {offer.minimum_order_value}"
            ],
            verification_status=_verification_status(offer.status),
        )
    conditions.append(
        f"Minimum order value: {offer.minimum_order_value}"
    )

    if offer.payment_methods:
        conditions.append(
            f"Eligible payment methods: {', '.join(offer.payment_methods)}"
        )
        if (
            request.preferred_payment_method is None
            or request.preferred_payment_method.lower()
            not in {
                method.lower() for method in offer.payment_methods
            }
        ):
            return OfferEvaluation(
                offer_id=offer.offer_id,
                eligibility_status=OfferStatus.INELIGIBLE,
                calculated_discount=ZERO,
                rejection_reason="Payment method is not eligible",
                applicable_conditions=conditions,
                verification_status=_verification_status(offer.status),
            )

    if offer.eligible_memberships:
        conditions.append(
            "Eligible memberships: "
            + ", ".join(offer.eligible_memberships)
        )
        user_memberships = {
            membership.lower()
            for membership in request.user_memberships
        }
        if not any(
            membership.lower() in user_memberships
            for membership in offer.eligible_memberships
        ):
            return OfferEvaluation(
                offer_id=offer.offer_id,
                eligibility_status=OfferStatus.INELIGIBLE,
                calculated_discount=ZERO,
                rejection_reason="Required membership is missing",
                applicable_conditions=conditions,
                verification_status=_verification_status(offer.status),
            )

    if offer.offer_type == OfferType.COUPON:
        conditions.append("Coupon code")
        if (
            request.applied_coupon is None
            or request.applied_coupon.lower()
            != (offer.coupon_code or "").lower()
        ):
            return OfferEvaluation(
                offer_id=offer.offer_id,
                eligibility_status=OfferStatus.INELIGIBLE,
                calculated_discount=ZERO,
                rejection_reason="Applied coupon code does not match",
                applicable_conditions=conditions,
                verification_status=_verification_status(offer.status),
            )

    if (
        offer.discount_amount is None
        and offer.discount_percentage is None
    ):
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.UNKNOWN,
            calculated_discount=ZERO,
            rejection_reason="Discount terms are not available",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.UNKNOWN,
        )

    if (
        offer.discount_amount is not None
        and offer.discount_percentage is not None
    ):
        return OfferEvaluation(
            offer_id=offer.offer_id,
            eligibility_status=OfferStatus.UNKNOWN,
            calculated_discount=ZERO,
            rejection_reason="Discount terms are ambiguous",
            applicable_conditions=conditions,
            verification_status=VerificationStatus.UNKNOWN,
        )

    if offer.discount_amount is not None:
        discount = offer.discount_amount
    else:
        percentage = offer.discount_percentage
        assert percentage is not None
        discount = product_subtotal * percentage / HUNDRED

    if offer.maximum_discount is not None:
        discount = min(discount, offer.maximum_discount)

    discount = min(discount, product_subtotal)

    return OfferEvaluation(
        offer_id=offer.offer_id,
        eligibility_status=offer.status,
        calculated_discount=discount,
        applicable_conditions=conditions,
        verification_status=_verification_status(offer.status),
    )


def evaluate_offers(
    request: ShoppingCartRequest,
    offers: list[Offer],
    product_subtotal: Decimal,
    *,
    evaluation_time: datetime | None = None,
) -> OfferEvaluationResult:
    evaluations: list[OfferEvaluation] = []
    offer_by_id: dict[str, Offer] = {}
    seen_offer_ids: set[str] = set()

    for offer in offers:
        if offer.offer_id in seen_offer_ids:
            continue
        seen_offer_ids.add(offer.offer_id)
        offer_by_id[offer.offer_id] = offer
        evaluations.append(
            evaluate_offer(
                offer,
                request,
                product_subtotal,
                evaluation_time=evaluation_time,
            )
        )

    eligible = [
        evaluation
        for evaluation in evaluations
        if evaluation.eligibility_status
        in {OfferStatus.ELIGIBLE, OfferStatus.VERIFIED}
    ]

    excluded_ids = {
        excluded_id
        for evaluation in eligible
        for excluded_id in offer_by_id[
            evaluation.offer_id
        ].excluded_offer_ids
    }

    for evaluation in eligible:
        if evaluation.offer_id in excluded_ids:
            evaluation.eligibility_status = OfferStatus.INELIGIBLE
            evaluation.calculated_discount = ZERO
            evaluation.rejection_reason = "Offer was excluded by another offer"

    eligible = [
        evaluation
        for evaluation in eligible
        if evaluation.eligibility_status
        in {OfferStatus.ELIGIBLE, OfferStatus.VERIFIED}
    ]

    if eligible and not all(
        offer_by_id[evaluation.offer_id].can_stack
        for evaluation in eligible
    ):
        eligible = [
            max(
                eligible,
                key=lambda evaluation: (
                    evaluation.calculated_discount,
                    -evaluations.index(evaluation),
                ),
            )
        ]

    applied_offer_ids = [
        evaluation.offer_id for evaluation in eligible
    ]
    total_discount = sum(
        (
            evaluation.calculated_discount
            for evaluation in eligible
        ),
        ZERO,
    )

    return OfferEvaluationResult(
        evaluations=evaluations,
        applied_offer_ids=applied_offer_ids,
        total_discount=min(total_discount, product_subtotal),
    )