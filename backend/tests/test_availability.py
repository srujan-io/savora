from decimal import Decimal

from app.engines.availability import (
    ItemAvailabilityStatus,
    evaluate_basket,
)
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName
from app.schemas.pricing import CheckoutPricing, FeeComponent
from app.schemas.product import PlatformProduct, RequestedProduct, Unit


def make_requested(
    product_name: str = "Amul Taaza Milk",
    quantity: Decimal = Decimal("1"),
) -> RequestedProduct:
    return RequestedProduct(
        product_name=product_name,
        brand="Amul",
        variant="Toned Milk",
        quantity=quantity,
        unit=Unit.LITRE,
    )


def make_product(
    *,
    platform_product_id: str = "blinkit_milk_0",
    available_packs: int | None = 10,
    pack_size: Decimal = Decimal("1"),
    is_available: bool = True,
) -> PlatformProduct:
    return PlatformProduct(
        platform_product_id=platform_product_id,
        platform=PlatformName.BLINKIT.value,
        product_name="Amul Taaza Milk",
        brand="Amul",
        variant="Toned Milk",
        pack_size=pack_size,
        unit=Unit.LITRE,
        packs_required=1,
        price=Decimal("68"),
        line_total=Decimal("68"),
        is_available=is_available,
        available_packs=available_packs,
    )


def make_request(*items: RequestedProduct) -> ShoppingCartRequest:
    return ShoppingCartRequest(
        location="Bengaluru",
        items=list(items),
    )


def make_platform_cart(
    products: list[PlatformProduct],
    *,
    is_serviceable: bool = True,
) -> PlatformCart:
    pricing = CheckoutPricing(
        product_subtotal=Decimal("0"),
        delivery_fee=FeeComponent(),
        handling_fee=FeeComponent(),
        platform_fee=FeeComponent(),
        surge_fee=FeeComponent(),
        small_cart_fee=FeeComponent(),
        packaging_fee=FeeComponent(),
        other_charges=FeeComponent(),
    )
    return PlatformCart(
        platform=PlatformName.BLINKIT,
        products=products,
        availability="available",
        pricing=pricing,
        is_serviceable=is_serviceable,
    )


def test_complete_basket():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart([make_product()]),
    )

    assert result.is_eligible
    assert result.items[0].status == ItemAvailabilityStatus.MATCHED


def test_missing_product():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart([]),
    )

    assert not result.is_eligible
    assert result.items[0].status == ItemAvailabilityStatus.MISSING


def test_insufficient_stock():
    result = evaluate_basket(
        make_request(make_requested(quantity=Decimal("3"))),
        make_platform_cart([make_product(available_packs=2)]),
    )

    assert not result.is_eligible
    assert (
        result.items[0].status
        == ItemAvailabilityStatus.INSUFFICIENT_STOCK
    )


def test_unknown_stock():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart([make_product(available_packs=None)]),
    )

    assert not result.is_eligible
    assert result.items[0].status == ItemAvailabilityStatus.UNKNOWN_STOCK


def test_zero_stock():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart([make_product(available_packs=0)]),
    )

    assert not result.is_eligible
    assert (
        result.items[0].status
        == ItemAvailabilityStatus.INSUFFICIENT_STOCK
    )


def test_unserviceable_platform():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart(
            [make_product()],
            is_serviceable=False,
        ),
    )

    assert not result.is_eligible
    assert result.items[0].status == ItemAvailabilityStatus.MATCHED


def test_multiple_packs_needed_for_one_requested_quantity():
    result = evaluate_basket(
        make_request(make_requested(quantity=Decimal("3"))),
        make_platform_cart([make_product(available_packs=3)]),
    )

    assert result.is_eligible
    assert result.items[0].required_packs == 3


def test_duplicate_requested_lines_aggregate_inventory():
    result = evaluate_basket(
        make_request(
            make_requested(quantity=Decimal("1")),
            make_requested(quantity=Decimal("1")),
        ),
        make_platform_cart([make_product(available_packs=1)]),
    )

    assert not result.is_eligible
    assert len(result.items) == 2
    assert all(
        item.status == ItemAvailabilityStatus.INSUFFICIENT_STOCK
        for item in result.items
    )


def test_ambiguous_matching_listings():
    result = evaluate_basket(
        make_request(make_requested()),
        make_platform_cart(
            [
                make_product(platform_product_id="blinkit_milk_0"),
                make_product(platform_product_id="blinkit_milk_1"),
            ]
        ),
    )

    assert not result.is_eligible
    assert result.items[0].status == ItemAvailabilityStatus.AMBIGUOUS
