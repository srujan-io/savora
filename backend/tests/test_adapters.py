
import asyncio
from decimal import Decimal

from app.adapters.registry import get_platform_adapters
from app.schemas.cart import ShoppingCartRequest
from app.schemas.product import RequestedProduct, Unit
from app.schemas.platform import AvailabilityStatus


def test_all_platform_adapters():
    request = ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Amul Taaza Milk",
                brand="Amul",
                quantity=Decimal("1"),
                unit=Unit.LITRE,
            ),
            RequestedProduct(
                product_name="Aashirvaad Atta",
                quantity=Decimal("1"),
                unit=Unit.KILOGRAM,
            ),
        ],
    )

    adapters = get_platform_adapters()

    assert len(adapters) == 5

    for adapter in adapters:
        result = asyncio.run(adapter.fetch_cart(request))

        assert result.platform == adapter.platform
        assert result.availability == AvailabilityStatus.AVAILABLE
        assert len(result.products) == 2
        assert result.pricing.product_subtotal > 0
