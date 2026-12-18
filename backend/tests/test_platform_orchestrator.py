import asyncio
from decimal import Decimal

from fastapi.testclient import TestClient

from app.api import routes
from app.engines.availability import ItemAvailabilityStatus
from app.main import app
from app.orchestration.platform_orchestrator import PlatformOrchestrator
from app.schemas.cart import ShoppingCartRequest
from app.schemas.platform import PlatformCart, PlatformName
from app.schemas.pricing import CheckoutPricing, FeeComponent
from app.schemas.product import PlatformProduct, RequestedProduct, Unit


class FakeAdapter:
    def __init__(
        self,
        platform: PlatformName,
        cart: PlatformCart | None = None,
        error: Exception | None = None,
    ):
        self.platform = platform
        self.cart = cart
        self.error = error

    async def fetch_cart(
        self,
        request: ShoppingCartRequest,
    ) -> PlatformCart:
        if self.error is not None:
            raise self.error
        assert self.cart is not None
        return self.cart


def make_request() -> ShoppingCartRequest:
    return ShoppingCartRequest(
        location="Bengaluru",
        items=[
            RequestedProduct(
                product_name="Amul Taaza Milk",
                brand="Amul",
                variant="Toned Milk",
                quantity=Decimal("1"),
                unit=Unit.LITRE,
            )
        ],
    )


def make_cart(
    platform: PlatformName,
    *,
    available_packs: int | None = 1,
) -> PlatformCart:
    product = PlatformProduct(
        platform_product_id=f"{platform.value}_milk_0",
        platform=platform.value,
        product_name="Amul Taaza Milk",
        brand="Amul",
        variant="Toned Milk",
        pack_size=Decimal("1"),
        unit=Unit.LITRE,
        packs_required=1,
        price=Decimal("68"),
        line_total=Decimal("68"),
        is_available=True,
        available_packs=available_packs,
    )
    pricing = CheckoutPricing(
        product_subtotal=Decimal("68"),
        delivery_fee=FeeComponent(),
        handling_fee=FeeComponent(),
        platform_fee=FeeComponent(),
        surge_fee=FeeComponent(),
        small_cart_fee=FeeComponent(),
        packaging_fee=FeeComponent(),
        other_charges=FeeComponent(),
    )
    return PlatformCart(
        platform=platform,
        products=[product],
        availability="available",
        pricing=pricing,
        is_serviceable=True,
    )


def make_orchestrator(
    carts: list[PlatformCart | None],
    errors: list[Exception | None] | None = None,
) -> PlatformOrchestrator:
    orchestrator = PlatformOrchestrator()
    platforms = list(PlatformName)
    errors = errors or [None] * len(platforms)
    orchestrator.adapters = [
        FakeAdapter(platform, cart, error)
        for platform, cart, error in zip(platforms, carts, errors)
    ]
    return orchestrator


def test_all_platforms_return_successfully():
    carts = [make_cart(platform) for platform in PlatformName]
    orchestrator = make_orchestrator(carts)

    results = asyncio.run(orchestrator.compare_platforms(make_request()))

    assert len(results) == 5
    assert all(result.availability.is_eligible for result in results)
    assert [result.cart.platform for result in results] == list(PlatformName)


def test_one_platform_returns_incomplete_basket():
    carts = [make_cart(platform) for platform in PlatformName]
    carts[0] = make_cart(PlatformName.BLINKIT, available_packs=0)
    orchestrator = make_orchestrator(carts)

    results = asyncio.run(orchestrator.compare_platforms(make_request()))

    blinkit = results[0]
    assert not blinkit.availability.is_eligible
    assert (
        blinkit.availability.items[0].status
        == ItemAvailabilityStatus.INSUFFICIENT_STOCK
    )


def test_one_adapter_failing_while_others_succeed():
    carts = [make_cart(platform) for platform in PlatformName]
    errors = [None] * 5
    errors[2] = RuntimeError("adapter failure")
    orchestrator = make_orchestrator(carts, errors)

    results = asyncio.run(orchestrator.compare_platforms(make_request()))

    assert len(results) == 4
    assert PlatformName.ZEPTO not in [
        result.cart.platform for result in results
    ]


def test_all_adapters_failing(monkeypatch):
    errors = [RuntimeError("adapter failure") for _ in PlatformName]
    orchestrator = make_orchestrator([None] * 5, errors)
    monkeypatch.setattr(routes, "orchestrator", orchestrator)

    client = TestClient(app)
    response = client.post(
        "/api/v1/compare",
        json=make_request().model_dump(mode="json"),
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "All platform adapters failed"}
