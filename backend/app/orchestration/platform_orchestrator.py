import asyncio

from app.adapters.registry import get_platform_adapters
from app.engines.availability import (
    PlatformComparisonResult,
    evaluate_basket,
)
from app.schemas.cart import ShoppingCartRequest


class PlatformOrchestrator:

    def __init__(self):
        self.adapters = get_platform_adapters()

    async def compare_platforms(
        self,
        request: ShoppingCartRequest
    ) -> list[PlatformComparisonResult]:

        tasks = [
            adapter.fetch_cart(request)
            for adapter in self.adapters
        ]

        results = await asyncio.gather(
            *tasks,
            return_exceptions=True
        )

        platform_results = []

        for adapter, result in zip(self.adapters, results):

            if isinstance(result, Exception):
                print(
                    f"[ERROR] {adapter.platform.value}: {result}"
                )
                continue

            platform_results.append(
                PlatformComparisonResult(
                    cart=result,
                    availability=evaluate_basket(request, result),
                )
            )

        return platform_results
