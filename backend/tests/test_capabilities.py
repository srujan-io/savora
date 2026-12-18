from app.adapters.capabilities import (
    CapabilityState,
    IntegrationType,
    get_platform_capabilities,
    get_platform_capability,
)
from app.schemas.platform import PlatformName


def test_all_five_platforms_are_registered():
    capabilities = get_platform_capabilities()

    assert set(capabilities) == set(PlatformName)
    assert len(capabilities) == 5


def test_browser_user_assisted_integration_is_registered():
    capability = get_platform_capability(PlatformName.BLINKIT)

    assert capability.integration_type == (
        IntegrationType.BROWSER_USER_ASSISTED
    )
    assert capability.browser_user_assisted_supported == (
        CapabilityState.SUPPORTED
    )
    assert capability.product_search_supported == (
        CapabilityState.SUPPORTED
    )


def test_cart_automation_operations_are_unsupported():
    for platform in PlatformName:
        capability = get_platform_capability(platform)

        assert capability.cart_creation_supported == (
            CapabilityState.UNSUPPORTED
        )
        assert capability.cart_modification_supported == (
            CapabilityState.UNSUPPORTED
        )
        assert capability.checkout_handoff_supported == (
            CapabilityState.UNSUPPORTED
        )


def test_deep_link_support_is_unknown():
    for platform in PlatformName:
        capability = get_platform_capability(platform)

        assert capability.supported_deep_links == (
            CapabilityState.UNKNOWN
        )
