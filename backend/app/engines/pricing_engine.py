from decimal import Decimal

from app.schemas.pricing import (
    CheckoutPricing,
    FeeComponent,
    VerificationStatus,
)


ZERO = Decimal("0")


def calculate_checkout_pricing(
    product_subtotal: Decimal,
    delivery_fee: FeeComponent,
    handling_fee: FeeComponent,
    platform_fee: FeeComponent,
    surge_fee: FeeComponent,
    small_cart_fee: FeeComponent,
    packaging_fee: FeeComponent,
    other_charges: FeeComponent,
    coupon_discount: Decimal = ZERO,
    payment_discount: Decimal = ZERO,
    membership_discount: Decimal = ZERO,
    *,
    coupon_eligible: bool = True,
    payment_eligible: bool = True,
    membership_eligible: bool = True,
) -> CheckoutPricing:
    fee_components = (
        delivery_fee,
        handling_fee,
        platform_fee,
        surge_fee,
        small_cart_fee,
        packaging_fee,
        other_charges,
    )

    has_unknown_fee = any(
        component.status == VerificationStatus.UNKNOWN
        or component.amount is None
        for component in fee_components
    )

    if has_unknown_fee:
        total_status = VerificationStatus.UNKNOWN
        final_total = None
    else:
        known_fees = sum(
            (
                component.amount
                for component in fee_components
                if component.amount is not None
            ),
            ZERO,
        )
        applied_coupon = coupon_discount if coupon_eligible else ZERO
        applied_payment = payment_discount if payment_eligible else ZERO
        applied_membership = (
            membership_discount if membership_eligible else ZERO
        )
        discounts = (
            applied_coupon + applied_payment + applied_membership
        )

        final_total = max(
            ZERO,
            product_subtotal + known_fees - discounts,
        )
        total_status = (
            VerificationStatus.ESTIMATED
            if any(
                component.status == VerificationStatus.ESTIMATED
                for component in fee_components
            )
            else VerificationStatus.VERIFIED
        )

    return CheckoutPricing(
        product_subtotal=product_subtotal,
        delivery_fee=delivery_fee,
        handling_fee=handling_fee,
        platform_fee=platform_fee,
        surge_fee=surge_fee,
        small_cart_fee=small_cart_fee,
        packaging_fee=packaging_fee,
        other_charges=other_charges,
        coupon_discount=coupon_discount if coupon_eligible else ZERO,
        payment_discount=payment_discount if payment_eligible else ZERO,
        membership_discount=(
            membership_discount if membership_eligible else ZERO
        ),
        final_total=final_total,
        total_status=total_status,
    )


calculate_pricing = calculate_checkout_pricing
