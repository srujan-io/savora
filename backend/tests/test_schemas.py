
from decimal import Decimal

from app.schemas.product import RequestedProduct, Unit
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName, AvailabilityStatus
from app.schemas.pricing import CheckoutPricing, FeeComponent, VerificationStatus


def test_shopping_cart():
    cart = ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Amul Taaza Milk",
                brand="Amul",
                quantity=Decimal("1"),
                unit=Unit.LITRE
            )
        ]
    )

    assert len(cart.items) == 1
    assert cart.items[0].brand == "Amul"


def test_unknown_fee_is_not_zero():
    fee = FeeComponent()

    assert fee.amount is None
    assert fee.status == VerificationStatus.UNKNOWN


def test_platform_cart():
    pricing = CheckoutPricing(
        product_subtotal=Decimal("100"),
        delivery_fee=FeeComponent(
            amount=Decimal("20"),
            status=VerificationStatus.ESTIMATED
        ),
        handling_fee=FeeComponent(
            amount=Decimal("5"),
            status=VerificationStatus.ESTIMATED
        ),
        platform_fee=FeeComponent(),
        surge_fee=FeeComponent(),
        small_cart_fee=FeeComponent(),
        packaging_fee=FeeComponent(),
        other_charges=FeeComponent()
    )

    assert pricing.product_subtotal == Decimal("100")

    cart = PlatformCart(
        platform=PlatformName.BLINKIT,
        products=[],
        availability=AvailabilityStatus.AVAILABLE,
        pricing=pricing,
        is_serviceable=True
    )

    assert cart.platform == PlatformName.BLINKIT
