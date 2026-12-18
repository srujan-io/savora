
import re
from decimal import Decimal, ROUND_CEILING

from app.schemas.product import RequestedProduct, PlatformProduct


def normalize_text(value: str | None) -> str:
    """Normalize text for strict, case-insensitive comparison."""
    if not value:
        return ""

    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)

    return " ".join(value.split())


def matches_product(
    requested: RequestedProduct,
    candidate: PlatformProduct,
) -> bool:

    if not candidate.is_available:
        return False

    if normalize_text(requested.product_name) != normalize_text(
        candidate.product_name
    ):
        return False

    if requested.brand:
        if normalize_text(requested.brand) != normalize_text(candidate.brand):
            return False

    if requested.variant:
        if normalize_text(requested.variant) != normalize_text(
            candidate.variant
        ):
            return False

    if requested.unit != candidate.unit:
        return False

    if candidate.pack_size is None or candidate.pack_size <= 0:
        return False

    return True


def calculate_required_packs(
    requested_quantity: Decimal,
    pack_size: Decimal,
) -> int:

    if requested_quantity <= 0 or pack_size <= 0:
        raise ValueError("Quantities and pack sizes must be positive")

    return int(
        (requested_quantity / pack_size).to_integral_value(
            rounding=ROUND_CEILING
        )
    )
