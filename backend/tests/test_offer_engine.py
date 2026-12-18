from datetime import datetime, timezone
from decimal import Decimal

from app.engines.offer_engine import evaluate_offers
from app.schemas.cart import ShoppingCartRequest
from app.schemas.offers import Offer, OfferStatus, OfferType
from app.schemas.product import RequestedProduct, Unit


NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)


def make_request(
    *,
    payment_method: str | None = "card",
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


def make_offer(
    offer_id: str,
    *,
    offer_type: OfferType = OfferType.COUPON,
    status: OfferStatus = OfferStatus.ELIGIBLE,
    fixed: Decimal | None = None,
    percentage: Decimal | None = None,
    maximum: Decimal | None = None,
    minimum: Decimal = Decimal("0"),
    payment_methods: list[str] | None = None,
    memberships: list[str] | None = None,
    coupon_code: str | None = "SAVE10",
    can_stack: bool = True,
    expires_at: datetime | None = None,
    excluded_offer_ids: list[str] | None = None,
) -> Offer:
    return Offer(
        offer_id=offer_id,
        platform="blinkit",
        title=offer_id,
        offer_type=offer_type,
        coupon_code=coupon_code,
        discount_amount=fixed,
        discount_percentage=percentage,
        maximum_discount=maximum,
        minimum_order_value=minimum,
        payment_methods=payment_methods or [],
        eligible_memberships=memberships or [],
        can_stack=can_stack,
        expires_at=expires_at,
        excluded_offer_ids=excluded_offer_ids or [],
        status=status,
    )


def test_valid_fixed_coupon():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [make_offer("fixed", fixed=Decimal("15"))],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("15")
    assert result.applied_offer_ids == ["fixed"]


def test_valid_percentage_coupon():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [make_offer("percent", percentage=Decimal("10"))],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("10")


def test_maximum_discount_cap():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [
            make_offer(
                "capped",
                percentage=Decimal("20"),
                maximum=Decimal("15"),
            )
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("15")


def test_minimum_order_requirement():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [make_offer("minimum", fixed=Decimal("10"), minimum=Decimal("101"))],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].eligibility_status == OfferStatus.INELIGIBLE


def test_wrong_payment_method():
    result = evaluate_offers(
        make_request(payment_method="card", coupon="SAVE10"),
        [
            make_offer(
                "upi",
                offer_type=OfferType.UPI,
                fixed=Decimal("10"),
                payment_methods=["upi"],
            )
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].rejection_reason == (
        "Payment method is not eligible"
    )


def test_missing_membership():
    result = evaluate_offers(
        make_request(memberships=["basic"], coupon="SAVE10"),
        [
            make_offer(
                "membership",
                offer_type=OfferType.MEMBERSHIP,
                fixed=Decimal("10"),
                memberships=["premium"],
                coupon_code=None,
            )
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].rejection_reason == (
        "Required membership is missing"
    )


def test_expired_coupon():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [
            make_offer(
                "expired",
                fixed=Decimal("10"),
                expires_at=datetime(2026, 12, 17, tzinfo=timezone.utc),
            )
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].eligibility_status == OfferStatus.EXPIRED


def test_non_stackable_offers():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [
            make_offer("small", fixed=Decimal("10"), can_stack=False),
            make_offer("large", fixed=Decimal("20"), can_stack=True),
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.applied_offer_ids == ["large"]
    assert result.total_discount == Decimal("20")


def test_unknown_offer_terms():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [make_offer("unknown", status=OfferStatus.UNKNOWN)],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].eligibility_status == OfferStatus.UNKNOWN


def test_multiple_eligible_offers():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [
            make_offer("fixed", fixed=Decimal("10")),
            make_offer("percent", percentage=Decimal("5")),
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.applied_offer_ids == ["fixed", "percent"]
    assert result.total_discount == Decimal("15")


def test_offer_exclusions():
    result = evaluate_offers(
        make_request(coupon="SAVE10"),
        [
            make_offer(
                "primary",
                fixed=Decimal("10"),
                excluded_offer_ids=["secondary"],
            ),
            make_offer("secondary", fixed=Decimal("20")),
        ],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.applied_offer_ids == ["primary"]
    assert result.total_discount == Decimal("10")
    assert result.evaluations[1].eligibility_status == OfferStatus.INELIGIBLE


def test_coupon_code_must_match():
    result = evaluate_offers(
        make_request(coupon="OTHER"),
        [make_offer("coupon", fixed=Decimal("10"))],
        Decimal("100"),
        evaluation_time=NOW,
    )

    assert result.total_discount == Decimal("0")
    assert result.evaluations[0].rejection_reason == (
        "Applied coupon code does not match"
    )
