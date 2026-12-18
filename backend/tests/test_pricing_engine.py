from decimal import Decimal

from app.engines.pricing_engine import calculate_checkout_pricing
from app.schemas.pricing import (
    FeeComponent,
    VerificationStatus,
)


def fee(
    amount: Decimal | None,
    status: VerificationStatus,
) -> FeeComponent:
    return FeeComponent(amount=amount, status=status)


def calculate(
    *,
    delivery: FeeComponent | None = None,
    handling: FeeComponent | None = None,
    platform: FeeComponent | None = None,
    surge: FeeComponent | None = None,
    small_cart: FeeComponent | None = None,
    packaging: FeeComponent | None = None,
    other: FeeComponent | None = None,
    coupon_discount: Decimal = Decimal("0"),
    payment_discount: Decimal = Decimal("0"),
    membership_discount: Decimal = Decimal("0"),
    coupon_eligible: bool = True,
    payment_eligible: bool = True,
    membership_eligible: bool = True,
):
    verified_zero = fee(Decimal("0"), VerificationStatus.VERIFIED)
    return calculate_checkout_pricing(
        Decimal("100"),
        delivery or verified_zero,
        handling or verified_zero,
        platform or verified_zero,
        surge or verified_zero,
        small_cart or verified_zero,
        packaging or verified_zero,
        other or verified_zero,
        coupon_discount,
        payment_discount,
        membership_discount,
        coupon_eligible=coupon_eligible,
        payment_eligible=payment_eligible,
        membership_eligible=membership_eligible,
    )


def test_fully_verified_checkout_total():
    result = calculate(
        delivery=fee(Decimal("10"), VerificationStatus.VERIFIED),
        handling=fee(Decimal("5"), VerificationStatus.VERIFIED),
    )

    assert result.final_total == Decimal("115")
    assert result.total_status == VerificationStatus.VERIFIED


def test_estimated_fees():
    result = calculate(
        delivery=fee(Decimal("10"), VerificationStatus.ESTIMATED),
    )

    assert result.final_total == Decimal("110")
    assert result.total_status == VerificationStatus.ESTIMATED


def test_unknown_fees():
    result = calculate(
        delivery=fee(Decimal("10"), VerificationStatus.VERIFIED),
        platform=fee(None, VerificationStatus.UNKNOWN),
    )

    assert result.final_total is None
    assert result.total_status == VerificationStatus.UNKNOWN
    assert result.platform_fee.status == VerificationStatus.UNKNOWN
    assert result.platform_fee.amount is None


def test_multiple_fee_components():
    result = calculate(
        delivery=fee(Decimal("10"), VerificationStatus.VERIFIED),
        handling=fee(Decimal("5"), VerificationStatus.VERIFIED),
        platform=fee(Decimal("3"), VerificationStatus.VERIFIED),
        surge=fee(Decimal("2"), VerificationStatus.VERIFIED),
        small_cart=fee(Decimal("1"), VerificationStatus.VERIFIED),
        packaging=fee(Decimal("4"), VerificationStatus.VERIFIED),
        other=fee(Decimal("6"), VerificationStatus.VERIFIED),
    )

    assert result.final_total == Decimal("131")


def test_multiple_discounts():
    result = calculate(
        coupon_discount=Decimal("10"),
        payment_discount=Decimal("5"),
        membership_discount=Decimal("3"),
    )

    assert result.final_total == Decimal("82")
    assert result.coupon_discount == Decimal("10")
    assert result.payment_discount == Decimal("5")
    assert result.membership_discount == Decimal("3")


def test_discount_exceeding_subtotal():
    result = calculate(
        coupon_discount=Decimal("150"),
    )

    assert result.final_total == Decimal("0")


def test_decimal_precision():
    result = calculate_checkout_pricing(
        Decimal("0.10"),
        fee(Decimal("0.20"), VerificationStatus.VERIFIED),
        fee(Decimal("0.30"), VerificationStatus.VERIFIED),
        fee(Decimal("0"), VerificationStatus.VERIFIED),
        fee(Decimal("0"), VerificationStatus.VERIFIED),
        fee(Decimal("0"), VerificationStatus.VERIFIED),
        fee(Decimal("0"), VerificationStatus.VERIFIED),
        fee(Decimal("0"), VerificationStatus.VERIFIED),
        Decimal("0.05"),
    )

    assert result.final_total == Decimal("0.55")


def test_zero_value_fees():
    result = calculate()

    assert result.final_total == Decimal("100")
    assert result.total_status == VerificationStatus.VERIFIED


def test_ineligible_discounts_are_not_applied():
    result = calculate(
        coupon_discount=Decimal("10"),
        payment_discount=Decimal("5"),
        membership_discount=Decimal("3"),
        coupon_eligible=False,
        payment_eligible=False,
        membership_eligible=False,
    )

    assert result.final_total == Decimal("100")
    assert result.coupon_discount == Decimal("0")
    assert result.payment_discount == Decimal("0")
    assert result.membership_discount == Decimal("0")
