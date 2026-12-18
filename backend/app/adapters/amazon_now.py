
from app.adapters.base import BasePlatformAdapter
from app.adapters.mock_data import create_mock_cart
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName


class AmazonNowAdapter(BasePlatformAdapter):
    platform = PlatformName.AMAZON_NOW

    async def fetch_cart(
        self, request: ShoppingCartRequest
    ) -> PlatformCart:
        return create_mock_cart(self.platform, request)
