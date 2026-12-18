from decimal import Decimal
from enum import Enum

from pydantic import BaseModel

from app.agents.checkout_intelligence import (
    CheckoutIntelligenceAgent,
    OfferInformation,
)
from app.engines.availability import PlatformComparisonResult
from app.engines.offer_engine import OfferEvaluationResult
from app.engines.pricing_engine import calculate_checkout_pricing
from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import Offer, OfferType
from app.schemas.platform import PlatformName
from app.schemas.pricing import (
    CheckoutPricing,
    FeeComponent,
    VerificationStatus,
)


ZERO = Decimal("0")


class OptimizationStatus(str, Enum):
    VERIFIED_LOWEST_COST = "verified_lowest_cost"
    ESTIMATED_LOWEST_COST = "estimated_lowest_cost"
    INCOMPLETE_PRICING_INFORMATION = "incomplete_pricing_information"
    NO_ELIGIBLE_PLATFORM = "no_eligible_platform"
    TIED_LOWEST_COST = "tied_lowest_cost"


class FeeBreakdown(BaseModel):
    delivery_fee: FeeComponent
    handling_fee: FeeComponent
    platform_fee: FeeComponent
    surge_fee: FeeComponent
    small_cart_fee: FeeComponent
    packaging_fee: FeeComponent
    other_charges: FeeComponent


class PlatformCheckoutComparison(BaseModel):
    platform: PlatformName
    product_subtotal: Decimal
    fee_breakdown: FeeBreakdown
    offer_breakdown: OfferEvaluationResult
    final_total: Decimal | None
    pricing_status: VerificationStatus
    savings_vs_other_platforms: dict[PlatformName, Decimal]


class RejectedPlatform(BaseModel):
    platform: PlatformName
    reasons: list[str]


class CheckoutOptimizationResult(BaseModel):
    status: OptimizationStatus
    winning_platform: PlatformName | None
    pricing_verification_status: VerificationStatus
    eligible_platform_comparisons: list[PlatformCheckoutComparison]
    rejected_platforms: list[RejectedPlatform]


def _offer_information(offer: Offer) -> OfferInformation:
    return OfferInformation(
        offer_id=offer.offer_id,
        offer_type=offer.offer_type,
        title=offer.title,
        coupon_code=offer.coupon_code,
        discount_amount=offer.discount_amount,
        discount_percentage=offer.discount_percentage,
        minimum_order_value=offer.minimum_order_value,
        maximum_discount=offer.maximum_discount,
        payment_methods=offer.payment_methods,
        eligible_memberships=offer.eligible_memberships,
        can_stack=offer.can_stack,
        expires_at=offer.expires_at,
        excluded_offer_ids=offer.excluded_offer_ids,
        status=offer.status,
        terms=offer.terms,
    )


def _rejection_reasons(
    platform_result: PlatformComparisonResult,
) -> list[str]:
    availability = platform_result.availability
    reasons: list[str] = []

    if not availability.is_serviceable:
        reasons.append("Platform does not serve the requested location")

    for item in availability.items:
        if item.status.value == "matched":
            continue
        reasons.append(
            f"{item.requested_product.product_name}: "
            f"{item.status.value}"
        )

    if not reasons:
        reasons.append("Complete basket availability could not be confirmed")

    return reasons


def _discount_breakdown(
    offer_breakdown: OfferEvaluationResult,
    discovered_offers: list[Offer],
) -> tuple[Decimal, Decimal, Decimal]:
    offer_by_id = {
        offer.offer_id: offer for offer in discovered_offers
    }
    coupon_discount = ZERO
    payment_discount = ZERO
    membership_discount = ZERO

    for offer_id in offer_breakdown.applied_offer_ids:
        offer = offer_by_id[offer_id]
        evaluation = next(
            item
            for item in offer_breakdown.evaluations
            if item.offer_id == offer_id
        )
        discount = evaluation.calculated_discount

        if offer.offer_type == OfferType.COUPON:
            coupon_discount += discount
        elif offer.offer_type in {
            OfferType.BANK,
            OfferType.UPI,
        }:
            payment_discount += discount
        elif offer.offer_type == OfferType.MEMBERSHIP:
            membership_discount += discount
        else:
            coupon_discount += discount

    return (
        coupon_discount,
        payment_discount,
        membership_discount,
    )


def _fee_breakdown(pricing: CheckoutPricing) -> FeeBreakdown:
    return FeeBreakdown(
        delivery_fee=pricing.delivery_fee,
        handling_fee=pricing.handling_fee,
        platform_fee=pricing.platform_fee,
        surge_fee=pricing.surge_fee,
        small_cart_fee=pricing.small_cart_fee,
        packaging_fee=pricing.packaging_fee,
        other_charges=pricing.other_charges,
    )


def optimize_checkout(
    request: ShoppingCartRequest,
    platform_results: list[PlatformComparisonResult],
) -> CheckoutOptimizationResult:
    eligible_results: list[PlatformComparisonResult] = []
    rejected_platforms: list[RejectedPlatform] = []

    for platform_result in platform_results:
        if platform_result.availability.is_eligible:
            eligible_results.append(platform_result)
        else:
            rejected_platforms.append(
                RejectedPlatform(
                    platform=platform_result.cart.platform,
                    reasons=_rejection_reasons(platform_result),
                )
            )

    if not eligible_results:
        return CheckoutOptimizationResult(
            status=OptimizationStatus.NO_ELIGIBLE_PLATFORM,
            winning_platform=None,
            pricing_verification_status=VerificationStatus.UNKNOWN,
            eligible_platform_comparisons=[],
            rejected_platforms=rejected_platforms,
        )

    agent = CheckoutIntelligenceAgent()
    comparisons: list[PlatformCheckoutComparison] = []

    for platform_result in eligible_results:
        cart = platform_result.cart
        intelligence = agent.analyze(
            cart,
            request,
            [
                _offer_information(offer)
                for offer in cart.offers
            ],
        )
        offer_breakdown = (
            intelligence.best_valid_discount_combination
        )
        (
            coupon_discount,
            payment_discount,
            membership_discount,
        ) = _discount_breakdown(
            offer_breakdown,
            intelligence.discovered_offers,
        )
        pricing = calculate_checkout_pricing(
            cart.pricing.product_subtotal,
            cart.pricing.delivery_fee,
            cart.pricing.handling_fee,
            cart.pricing.platform_fee,
            cart.pricing.surge_fee,
            cart.pricing.small_cart_fee,
            cart.pricing.packaging_fee,
            cart.pricing.other_charges,
            coupon_discount,
            payment_discount,
            membership_discount,
        )
        comparisons.append(
            PlatformCheckoutComparison(
                platform=cart.platform,
                product_subtotal=pricing.product_subtotal,
                fee_breakdown=_fee_breakdown(pricing),
                offer_breakdown=offer_breakdown,
                final_total=pricing.final_total,
                pricing_status=pricing.total_status,
                savings_vs_other_platforms={},
            )
        )

    complete_comparisons = [
        comparison
        for comparison in comparisons
        if comparison.final_total is not None
    ]
    complete_comparisons.sort(
        key=lambda comparison: (
            comparison.final_total,
            comparison.platform.value,
        )
    )

    if len(complete_comparisons) != len(comparisons):
        return CheckoutOptimizationResult(
            status=OptimizationStatus.INCOMPLETE_PRICING_INFORMATION,
            winning_platform=None,
            pricing_verification_status=VerificationStatus.UNKNOWN,
            eligible_platform_comparisons=comparisons,
            rejected_platforms=rejected_platforms,
        )

    totals = {
        comparison.platform: comparison.final_total
        for comparison in complete_comparisons
    }
    for comparison in complete_comparisons:
        comparison.savings_vs_other_platforms = {
            platform: other_total - comparison.final_total
            for platform, other_total in totals.items()
            if platform != comparison.platform
        }

    lowest_total = min(
        comparison.final_total
        for comparison in complete_comparisons
    )
    lowest = [
        comparison
        for comparison in complete_comparisons
        if comparison.final_total == lowest_total
    ]

    if len(lowest) > 1:
        status = OptimizationStatus.TIED_LOWEST_COST
        winning_platform = None
    else:
        winning_platform = lowest[0].platform
        status = (
            OptimizationStatus.VERIFIED_LOWEST_COST
            if all(
                comparison.pricing_status
                == VerificationStatus.VERIFIED
                for comparison in complete_comparisons
            )
            else OptimizationStatus.ESTIMATED_LOWEST_COST
        )

    pricing_status = (
        VerificationStatus.VERIFIED
        if all(
            comparison.pricing_status
            == VerificationStatus.VERIFIED
            for comparison in complete_comparisons
        )
        else VerificationStatus.ESTIMATED
    )

    return CheckoutOptimizationResult(
        status=status,
        winning_platform=winning_platform,
        pricing_verification_status=pricing_status,
        eligible_platform_comparisons=complete_comparisons,
        rejected_platforms=rejected_platforms,
    )


class CheckoutCostOptimizer:
    def optimize(
        self,
        request: ShoppingCartRequest,
        platform_results: list[PlatformComparisonResult],
    ) -> CheckoutOptimizationResult:
        return optimize_checkout(request, platform_results)