from decimal import Decimal

from app.adapters.mock_data import create_mock_cart
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformName
from app.schemas.product import RequestedProduct, Unit


def make_request(quantity: Decimal = Decimal("1")) -> ShoppingCartRequest:
    return ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Amul Taaza Milk",
                brand="Amul",
                variant="Toned Milk",
                quantity=quantity,
                unit=Unit.LITRE,
            )
        ],
    )


def get_milk_inventory(
    platform: PlatformName,
    quantity: Decimal = Decimal("1"),
) -> int | None:
    cart = create_mock_cart(platform, make_request(quantity))
    return cart.products[0].available_packs


def test_mock_inventory_varies_by_platform():
    assert get_milk_inventory(PlatformName.BLINKIT) == 10
    assert get_milk_inventory(PlatformName.INSTAMART) == 1
    assert get_milk_inventory(PlatformName.ZEPTO) == 0
    assert get_milk_inventory(PlatformName.AMAZON_NOW) is None
    assert get_milk_inventory(PlatformName.BBNOW) == 12


def test_mock_inventory_out_of_stock():
    assert get_milk_inventory(PlatformName.ZEPTO) == 0


def test_mock_inventory_insufficient_stock():
    assert get_milk_inventory(
        PlatformName.INSTAMART,
        quantity=Decimal("2"),
    ) == 1


def test_mock_inventory_sufficient_stock():
    assert get_milk_inventory(
        PlatformName.BLINKIT,
        quantity=Decimal("2"),
    ) == 10


def test_mock_inventory_unknown():
    assert get_milk_inventory(PlatformName.AMAZON_NOW) is None
