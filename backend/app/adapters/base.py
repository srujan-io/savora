
from abc import ABC, abstractmethod

from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName


class BasePlatformAdapter(ABC):
    """
    Common interface for all quick-commerce platform adapters.
    """

    platform: PlatformName

    @abstractmethod
    async def fetch_cart(
        self,
        request: ShoppingCartRequest
    ) -> PlatformCart:
        """
        Fetch product availability, prices, fees and offers
        for the requested shopping basket.
        """
        pass
