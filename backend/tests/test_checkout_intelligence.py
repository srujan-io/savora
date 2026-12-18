from decimal import Decimal

from app.agents.checkout_intelligence import (
    CheckoutIntelligenceAgent,
    OfferInformation,
)
from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import OfferStatus
from app.schemas.platform import PlatformCart, PlatformName
from app.schemas.pricing import CheckoutPricing, FeeComponent
from app.schemas.product import RequestedProduct, Unit


def make_request(
    *,
    payment_method: str = "card",
    memberships: list[str] | None = None,
    coupon: str | None = None,
) -> ShoppingCartRequest:
    return ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Milk",
                quantity=Decimal("1"),
                unit=Unit.LITRE,
            )
        ],
        preferred_payment_method=payment_method,
        user_memberships=memberships or [],
        applied_coupon=coupon,
    )


def make_cart() -> PlatformCart:
    zero = FeeComponent()
    return PlatformCart(
        platform=PlatformName.BLINKIT,
        products=[],
        availability="available",
        pricing=CheckoutPricing(
            product_subtotal=Decimal("100"),
            delivery_fee=zero,
            handling_fee=zero,
            platform_fee=zero,
            surge_fee=zero,
            small_cart_fee=zero,
            packaging_fee=zero,
            other_charges=zero,
        ),
        is_serviceable=True,
    )


def make_information(
    offer_id: str,
    *,
    offer_type: str = "coupon",
    fixed: Decimal | None = None,
    percentage: Decimal | None = None,
    status: OfferStatus = OfferStatus.ELIGIBLE,
    payment_methods: list[str] | None = None,
    memberships: list[str] | None = None,
) -> OfferInformation:
    return OfferInformation(
        offer_id=offer_id,
        offer_type=offer_type,
        title=offer_id,
        discount_amount=fixed,
        discount_percentage=percentage,
        payment_methods=payment_methods or [],
        eligible_memberships=memberships or [],
        status=status,
    )


def test_deterministic_mock_coupon():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(coupon="SAVE10"),
        [
            OfferInformation(
                offer_id="coupon",
                offer_type="coupon",
                title="Save 10",
                coupon_code="SAVE10",
                discount_amount=Decimal("10"),
                status=OfferStatus.ELIGIBLE,
            )
        ],
    )

    assert len(result.discovered_offers) == 1
    assert result.best_valid_discount_combination.total_discount == Decimal(
        "10"
    )


def test_payment_method_and_membership_conditions():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(
            payment_method="upi",
            memberships=["premium"],
            coupon="SAVE10",
        ),
        [
            make_information(
                "bank",
                offer_type="bank",
                fixed=Decimal("10"),
                payment_methods=["card"],
            ),
            make_information(
                "membership",
                offer_type="membership",
                fixed=Decimal("5"),
                memberships=["premium"],
            ),
        ],
    )

    assert result.best_valid_discount_combination.total_discount == Decimal(
        "5"
    )
    assert len(result.ineligible_offers) == 1


def test_unknown_offer_is_explicit():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(),
        [
            make_information(
                "unknown",
                status=OfferStatus.UNKNOWN,
            )
        ],
    )

    assert len(result.unknown_offers) == 1
    assert result.unknown_offers[0].eligibility_status == (
        OfferStatus.UNKNOWN
    )


def test_stacking_rules_are_respected():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(coupon="SAVE10"),
        [
            OfferInformation(
                offer_id="small",
                offer_type="coupon",
                title="Small",
                coupon_code="SAVE10",
                discount_amount=Decimal("10"),
                can_stack=False,
                status=OfferStatus.ELIGIBLE,
            ),
            OfferInformation(
                offer_id="large",
                offer_type="coupon",
                title="Large",
                coupon_code="SAVE10",
                discount_amount=Decimal("20"),
                can_stack=True,
                status=OfferStatus.ELIGIBLE,
            ),
        ],
    )

    assert result.best_valid_discount_combination.applied_offer_ids == [
        "large"
    ]
    assert result.best_valid_discount_combination.total_discount == Decimal(
        "20"
    )


def test_missing_information_is_not_fabricated():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(),
        [
            OfferInformation(
                offer_id="uncertain",
                offer_type="coupon",
                title="Uncertain",
                status=OfferStatus.DISCOVERED,
            )
        ],
    )

    assert result.discovered_offers[0].discount_amount is None
    assert result.discovered_offers[0].discount_percentage is None
    assert result.discovered_offers[0].status == OfferStatus.DISCOVERED


def test_platform_promotion_is_supported():
    result = CheckoutIntelligenceAgent().analyze(
        make_cart(),
        make_request(),
        [
            make_information(
                "promotion",
                offer_type="platform_promotion",
                fixed=Decimal("7"),
            )
        ],
    )

    assert result.discovered_offers[0].offer_type.value == (
        "platform_promotion"
    )
    assert result.best_valid_discount_combination.total_discount == Decimal(
        "7"
    )
