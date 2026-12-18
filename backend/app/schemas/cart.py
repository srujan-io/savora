
from pydantic import BaseModel, Field
from app.schemas.product import RequestedProduct


class ShoppingCartRequest(BaseModel):
    location: str
    items: list[RequestedProduct] = Field(min_length=1)
    user_memberships: list[str] = Field(default_factory=list)
    preferred_payment_method: str | None = None
    applied_coupon: str | None = None
