
from datetime import datetime, timezone
from decimal import Decimal
from decimal import ROUND_CEILING

from app.schemas.cart import ShoppingCartRequest
from app.schemas.product import PlatformProduct
from app.schemas.platform import (
    PlatformCart,
    PlatformName,
    AvailabilityStatus,
)
from app.schemas.pricing import (
    CheckoutPricing,
    FeeComponent,
    VerificationStatus,
)
from app.schemas.product import PlatformProduct, Unit


MOCK_PRICES = {
    PlatformName.BLINKIT: {
        "milk": Decimal("68"),
        "atta": Decimal("62"),
        "eggs": Decimal("90"),
        "delivery": Decimal("20"),
        "handling": Decimal("5"),
    },
    PlatformName.INSTAMART: {
        "milk": Decimal("66"),
        "atta": Decimal("65"),
        "eggs": Decimal("88"),
        "delivery": Decimal("15"),
        "handling": Decimal("7"),
    },
    PlatformName.ZEPTO: {
        "milk": Decimal("67"),
        "atta": Decimal("60"),
        "eggs": Decimal("92"),
        "delivery": Decimal("18"),
        "handling": Decimal("4"),
    },
    PlatformName.AMAZON_NOW: {
        "milk": Decimal("65"),
        "atta": Decimal("64"),
        "eggs": Decimal("95"),
        "delivery": Decimal("10"),
        "handling": Decimal("5"),
    },
    PlatformName.BBNOW: {
        "milk": Decimal("64"),
        "atta": Decimal("61"),
        "eggs": Decimal("89"),
        "delivery": Decimal("12"),
        "handling": Decimal("6"),
    },
}


MOCK_INVENTORY = {
    PlatformName.BLINKIT: {
        "milk": 10,
        "atta": 8,
        "eggs": 6,
    },
    PlatformName.INSTAMART: {
        "milk": 1,
        "atta": 7,
        "eggs": 5,
    },
    PlatformName.ZEPTO: {
        "milk": 0,
        "atta": 6,
        "eggs": 4,
    },
    PlatformName.AMAZON_NOW: {
        "milk": None,
        "atta": 5,
        "eggs": 3,
    },
    PlatformName.BBNOW: {
        "milk": 12,
        "atta": 9,
        "eggs": 8,
    },
}


PRODUCTS = {
    "milk": {
        "name": "Amul Taaza Milk",
        "brand": "Amul",
        "variant": "Toned Milk",
        "pack_size": Decimal("1"),
        "unit": Unit.LITRE,
    },
    "atta": {
        "name": "Aashirvaad Atta",
        "brand": "Aashirvaad",
        "variant": "Whole Wheat",
        "pack_size": Decimal("1"),
        "unit": Unit.KILOGRAM,
    },
    "eggs": {
        "name": "Eggs",
        "brand": None,
        "variant": "White Eggs",
        "pack_size": Decimal("12"),
        "unit": Unit.PIECE,
    },
}


def identify_product(product_name: str) -> str | None:
    name = product_name.lower()

    if "milk" in name:
        return "milk"
    if "atta" in name or "wheat flour" in name:
        return "atta"
    if "egg" in name:
        return "eggs"

    return None



def create_mock_cart(
    platform: PlatformName,
    request: ShoppingCartRequest,
) -> PlatformCart:

    prices = MOCK_PRICES[platform]
    inventory = MOCK_INVENTORY[platform]

    products = []
    unavailable_items = []
    subtotal = Decimal("0")

    for index, requested in enumerate(request.items):
        key = identify_product(requested.product_name)

        if key is None:
            unavailable_items.append(requested.product_name)
            continue

        product_info = PRODUCTS[key]

        # Ensure requested and listed units match.
        if requested.unit != product_info["unit"]:
            unavailable_items.append(requested.product_name)
            continue

        pack_size = product_info["pack_size"]

        # Calculate the number of packs required.
        packs_required = int(
            (requested.quantity / pack_size).to_integral_value(
                rounding=ROUND_CEILING
            )
        )

        unit_price = prices[key]
        line_total = unit_price * packs_required

        subtotal += line_total

        products.append(
            PlatformProduct(
                platform_product_id=f"{platform.value}_{key}_{index}",
                platform=platform.value,
                product_name=product_info["name"],
                brand=product_info["brand"],
                variant=product_info["variant"],
                pack_size=pack_size,
                unit=product_info["unit"],
                packs_required=packs_required,
                price=unit_price,
                line_total=line_total,
                is_available=True,
                available_packs=inventory[key],
            )
        )

    availability = (
        AvailabilityStatus.AVAILABLE
        if not unavailable_items
        else AvailabilityStatus.PARTIAL
        if products
        else AvailabilityStatus.UNAVAILABLE
    )

    estimated = VerificationStatus.ESTIMATED
    unknown = VerificationStatus.UNKNOWN

    pricing = CheckoutPricing(
        product_subtotal=subtotal,

        delivery_fee=FeeComponent(
            amount=prices["delivery"],
            status=estimated,
        ),
        handling_fee=FeeComponent(
            amount=prices["handling"],
            status=estimated,
        ),

        platform_fee=FeeComponent(amount=None, status=unknown),
        surge_fee=FeeComponent(amount=None, status=unknown),
        small_cart_fee=FeeComponent(amount=None, status=unknown),
        packaging_fee=FeeComponent(amount=None, status=unknown),
        other_charges=FeeComponent(amount=None, status=unknown),

        total_status=unknown,
    )

    now = datetime.now(timezone.utc)

    return PlatformCart(
        platform=platform,
        products=products,
        unavailable_items=unavailable_items,
        availability=availability,
        pricing=pricing,
        price_checked_at=now,
        inventory_checked_at=now,
        is_serviceable=True,
    )

