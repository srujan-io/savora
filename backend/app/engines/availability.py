from enum import Enum

from pydantic import BaseModel

from app.engines.product_matcher import (
    calculate_required_packs,
    matches_product,
)
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName
from app.schemas.product import PlatformProduct, RequestedProduct


class ItemAvailabilityStatus(str, Enum):
    MATCHED = "matched"
    MISSING = "missing"
    INSUFFICIENT_STOCK = "insufficient_stock"
    UNKNOWN_STOCK = "unknown_stock"
    AMBIGUOUS = "ambiguous"


class ItemAvailability(BaseModel):
    requested_product: RequestedProduct
    status: ItemAvailabilityStatus
    matched_product: PlatformProduct | None = None
    required_packs: int | None = None
    available_packs: int | None = None


class BasketAvailability(BaseModel):
    platform: PlatformName
    is_serviceable: bool
    items: list[ItemAvailability]
    is_eligible: bool


class PlatformComparisonResult(BaseModel):
    cart: PlatformCart
    availability: BasketAvailability


def evaluate_basket(
    request: ShoppingCartRequest,
    platform_cart: PlatformCart,
) -> BasketAvailability:
    matched_lines: list[
        tuple[RequestedProduct, PlatformProduct, int] | None
    ] = []
    aggregated_requirements: dict[str, int] = {}

    for requested in request.items:
        matches = [
            product
            for product in platform_cart.products
            if matches_product(requested, product)
        ]

        if len(matches) != 1:
            matched_lines.append(None)
            continue

        matched = matches[0]
        pack_size = matched.pack_size
        if pack_size is None:
            matched_lines.append(None)
            continue

        required_packs = calculate_required_packs(
            requested.quantity,
            pack_size,
        )
        matched_lines.append((requested, matched, required_packs))
        aggregated_requirements[matched.platform_product_id] = (
            aggregated_requirements.get(matched.platform_product_id, 0)
            + required_packs
        )

    item_availability: list[ItemAvailability] = []

    for requested, matched_line in zip(request.items, matched_lines):
        if matched_line is None:
            matching_count = sum(
                matches_product(requested, product)
                for product in platform_cart.products
            )
            status = (
                ItemAvailabilityStatus.AMBIGUOUS
                if matching_count > 1
                else ItemAvailabilityStatus.MISSING
            )
            item_availability.append(
                ItemAvailability(
                    requested_product=requested,
                    status=status,
                )
            )
            continue

        _, matched, required_packs = matched_line
        available_packs = matched.available_packs

        if available_packs is None:
            status = ItemAvailabilityStatus.UNKNOWN_STOCK
        elif (
            available_packs
            < aggregated_requirements[matched.platform_product_id]
        ):
            status = ItemAvailabilityStatus.INSUFFICIENT_STOCK
        else:
            status = ItemAvailabilityStatus.MATCHED

        item_availability.append(
            ItemAvailability(
                requested_product=requested,
                status=status,
                matched_product=matched,
                required_packs=required_packs,
                available_packs=available_packs,
            )
        )

    is_eligible = (
        platform_cart.is_serviceable
        and all(
            item.status == ItemAvailabilityStatus.MATCHED
            for item in item_availability
        )
    )

    return BasketAvailability(
        platform=platform_cart.platform,
        is_serviceable=platform_cart.is_serviceable,
        items=item_availability,
        is_eligible=is_eligible,
    )