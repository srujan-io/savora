
from decimal import Decimal

from app.engines.product_matcher import (
    normalize_text,
    matches_product,
    calculate_required_packs,
)

from app.schemas.product import (
    RequestedProduct,
    PlatformProduct,
    Unit,
)


def make_requested(**overrides):
    data = {
        "product_name": "Amul Taaza Milk",
        "brand": "Amul",
        "variant": "Toned Milk",
        "quantity": Decimal("2"),
        "unit": Unit.LITRE,
    }
    data.update(overrides)
    return RequestedProduct(**data)


def make_candidate(**overrides):
    data = {
        "platform_product_id": "blinkit_milk_0",
        "platform": "blinkit",
        "product_name": "Amul Taaza Milk",
        "brand": "Amul",
        "variant": "Toned Milk",
        "pack_size": Decimal("1"),
        "unit": Unit.LITRE,
        "packs_required": 2,
        "price": Decimal("68"),
        "line_total": Decimal("136"),
        "is_available": True,
    }
    data.update(overrides)
    return PlatformProduct(**data)


def test_normalize_text():
    assert normalize_text("  AMUL-Taaza  Milk ") == "amul taaza milk"


def test_exact_product_match():
    assert matches_product(make_requested(), make_candidate())


def test_wrong_brand_rejected():
    assert not matches_product(
        make_requested(),
        make_candidate(brand="Nandini")
    )


def test_wrong_variant_rejected():
    assert not matches_product(
        make_requested(),
        make_candidate(variant="Full Cream Milk")
    )


def test_wrong_name_rejected():
    assert not matches_product(
        make_requested(),
        make_candidate(product_name="Amul Gold Milk")
    )


def test_wrong_unit_rejected():
    assert not matches_product(
        make_requested(),
        make_candidate(unit=Unit.KILOGRAM)
    )


def test_unavailable_product_rejected():
    assert not matches_product(
        make_requested(),
        make_candidate(is_available=False)
    )


def test_required_pack_calculation():
    assert calculate_required_packs(
        Decimal("12"), Decimal("6")
    ) == 2


def test_single_pack_calculation():
    assert calculate_required_packs(
        Decimal("12"), Decimal("12")
    ) == 1


def test_fractional_pack_requirement_rounds_up():
    assert calculate_required_packs(
        Decimal("13"), Decimal("12")
    ) == 2
