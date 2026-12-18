
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field


class Unit(str, Enum):
    PIECE = "piece"
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITRE = "ml"
    LITRE = "l"
    PACK = "pack"


class RequestedProduct(BaseModel):
    product_name: str
    brand: str | None = None
    variant: str | None = None
    quantity: Decimal = Field(gt=0)
    unit: Unit



class PlatformProduct(BaseModel):
    platform_product_id: str
    platform: str
    product_name: str
    brand: str | None = None
    variant: str | None = None

    pack_size: Decimal | None = None
    unit: Unit | None = None

    packs_required: int = Field(default=1, ge=1)
    price: Decimal = Field(ge=0)  # Price per pack
    line_total: Decimal = Field(ge=0)

    is_available: bool
    available_packs: int | None = Field(default=None, ge=0)

