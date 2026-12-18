from decimal import Decimal

from app.engines.availability import (
    BasketAvailability,
    PlatformComparisonResult,
)
from app.engines.optimizer import (
    OptimizationStatus,
    optimize_checkout,
)
from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import Offer, OfferStatus, OfferType
from app.schemas.platform import PlatformCart, PlatformName
from app.schemas.pricing import (
    CheckoutPricing,
    FeeComponent,
    VerificationStatus,
)
from app.schemas.product import PlatformProduct, RequestedProduct, Unit


def make_request() -> ShoppingCartRequest:
    return ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Milk",
                quantity=Decimal("1"),
                unit=Unit.LITRE,
            )
        ],
    )


def make_cart(
    platform: PlatformName,
    *,
    subtotal: Decimal = Decimal("100"),
    delivery: Decimal | None = Decimal("10"),
    delivery_status: VerificationStatus = VerificationStatus.VERIFIED,
    offers: list[Offer] | None = None,
) -> PlatformCart:
    product = PlatformProduct(
        platform_product_id=f"{platform.value}_milk",
        platform=platform.value,
        product_name="Milk",
        pack_size=Decimal("1"),
        unit=Unit.LITRE,
        price=subtotal,
        line_total=subtotal,
        is_available=True,
        available_packs=1,
    )
    zero = FeeComponent(
        amount=Decimal("0"),
        status=VerificationStatus.VERIFIED,
    )
    pricing = CheckoutPricing(
        product_subtotal=subtotal,
        delivery_fee=FeeComponent(
            amount=delivery,
            status=delivery_status,
        ),
        handling_fee=zero,
        platform_fee=zero,
        surge_fee=zero,
        small_cart_fee=zero,
        packaging_fee=zero,
        other_charges=zero,
    )
    return PlatformCart(
        platform=platform,
        products=[product],
        availability="available",
        pricing=pricing,
        offers=offers or [],
        is_serviceable=True,
    )


def make_result(
    platform: PlatformName,
    *,
    subtotal: Decimal = Decimal("100"),
    delivery: Decimal | None = Decimal("10"),
    delivery_status: VerificationStatus = VerificationStatus.VERIFIED,
    eligible: bool = True,
    offers: list[Offer] | None = None,
) -> PlatformComparisonResult:
    cart = make_cart(
        platform,
        subtotal=subtotal,
        delivery=delivery,
        delivery_status=delivery_status,
        offers=offers,
    )
    return PlatformComparisonResult(
        cart=cart,
        availability=BasketAvailability(
            platform=platform,
            is_serviceable=True,
            items=[],
            is_eligible=eligible,
        ),
    )


def test_verified_lowest_checkout_cost():
    result = optimize_checkout(
        make_request(),
        [
            make_result(PlatformName.BLINKIT, subtotal=Decimal("100")),
            make_result(PlatformName.ZEPTO, subtotal=Decimal("90")),
        ],
    )

    assert result.status == OptimizationStatus.VERIFIED_LOWEST_COST
    assert result.winning_platform == PlatformName.ZEPTO
    assert result.eligible_platform_comparisons[0].platform == (
        PlatformName.ZEPTO
    )


def test_estimated_lowest_checkout_cost():
    result = optimize_checkout(
        make_request(),
        [
            make_result(
                PlatformName.BLINKIT,
                delivery_status=VerificationStatus.ESTIMATED,
            )
        ],
    )

    assert result.status == OptimizationStatus.ESTIMATED_LOWEST_COST
    assert result.winning_platform == PlatformName.BLINKIT


def test_tie_has_no_winner():
    result = optimize_checkout(
        make_request(),
        [
            make_result(PlatformName.BLINKIT),
            make_result(PlatformName.ZEPTO),
        ],
    )

    assert result.status == OptimizationStatus.TIED_LOWEST_COST
    assert result.winning_platform is None


def test_incomplete_basket_is_rejected():
    result = optimize_checkout(
        make_request(),
        [
            make_result(PlatformName.BLINKIT, eligible=False),
            make_result(PlatformName.ZEPTO),
        ],
    )

    assert result.winning_platform == PlatformName.ZEPTO
    assert result.rejected_platforms[0].platform == PlatformName.BLINKIT


def test_unknown_fee_prevents_definitive_winner():
    result = optimize_checkout(
        make_request(),
        [
            make_result(
                PlatformName.BLINKIT,
                delivery=None,
                delivery_status=VerificationStatus.UNKNOWN,
            ),
            make_result(PlatformName.ZEPTO),
        ],
    )

    assert result.status == (
        OptimizationStatus.INCOMPLETE_PRICING_INFORMATION
    )
    assert result.winning_platform is None


def test_unavailable_offers_do_not_create_discount():
    result = optimize_checkout(
        make_request(),
        [make_result(PlatformName.BLINKIT)],
    )

    comparison = result.eligible_platform_comparisons[0]
    assert comparison.offer_breakdown.total_discount == Decimal("0")
    assert comparison.final_total == Decimal("110")


def test_eligible_offer_reduces_checkout_cost():
    offer = Offer(
        offer_id="coupon",
        platform="blinkit",
        title="Coupon",
        offer_type=OfferType.COUPON,
        coupon_code="SAVE10",
        discount_amount=Decimal("10"),
        status=OfferStatus.VERIFIED,
    )
    request = make_request()
    request.applied_coupon = "SAVE10"

    result = optimize_checkout(
        request,
        [make_result(PlatformName.BLINKIT, offers=[offer])],
    )

    comparison = result.eligible_platform_comparisons[0]
    assert comparison.offer_breakdown.total_discount == Decimal("10")
    assert comparison.final_total == Decimal("100")


def test_no_eligible_platform():
    result = optimize_checkout(
        make_request(),
        [make_result(PlatformName.BLINKIT, eligible=False)],
    )

    assert result.status == OptimizationStatus.NO_ELIGIBLE_PLATFORM
    assert result.winning_platform is None
