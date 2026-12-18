from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.platform import PlatformName


class CapabilityState(str, Enum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


class IntegrationType(str, Enum):
    OFFICIAL_API = "official_api"
    OFFICIAL_PARTNER_INTEGRATION = "official_partner_integration"
    SUPPORTED_DEEP_LINK = "supported_deep_link"
    BROWSER_USER_ASSISTED = "browser_user_assisted"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


class VerificationLevel(str, Enum):
    OFFICIAL_DOCUMENTATION = "official_documentation"
    OFFICIAL_PARTNER_PORTAL = "official_partner_portal"
    USER_ASSISTED_EVIDENCE = "user_assisted_evidence"
    UNVERIFIED = "unverified"


class PlatformCapability(BaseModel):
    platform: PlatformName
    product_search_supported: CapabilityState
    inventory_check_supported: CapabilityState
    pricing_supported: CapabilityState
    offer_discovery_supported: CapabilityState
    cart_creation_supported: CapabilityState
    cart_modification_supported: CapabilityState
    checkout_handoff_supported: CapabilityState
    browser_user_assisted_supported: CapabilityState
    supported_deep_links: CapabilityState
    integration_type: IntegrationType
    verification_level: VerificationLevel
    limitations: list[str] = Field(default_factory=list)


def _browser_capability(
    platform: PlatformName,
    *,
    limitations: list[str],
) -> PlatformCapability:
    return PlatformCapability(
        platform=platform,
        product_search_supported=CapabilityState.SUPPORTED,
        inventory_check_supported=CapabilityState.SUPPORTED,
        pricing_supported=CapabilityState.SUPPORTED,
        offer_discovery_supported=CapabilityState.SUPPORTED,
        cart_creation_supported=CapabilityState.UNSUPPORTED,
        cart_modification_supported=CapabilityState.UNSUPPORTED,
        checkout_handoff_supported=CapabilityState.UNSUPPORTED,
        browser_user_assisted_supported=CapabilityState.SUPPORTED,
        supported_deep_links=CapabilityState.UNKNOWN,
        integration_type=IntegrationType.BROWSER_USER_ASSISTED,
        verification_level=VerificationLevel.OFFICIAL_DOCUMENTATION,
        limitations=limitations,
    )


PLATFORM_CAPABILITIES: dict[PlatformName, PlatformCapability] = {
    PlatformName.BLINKIT: _browser_capability(
        PlatformName.BLINKIT,
        limitations=[
            "No public consumer cart API was identified.",
            "Seller and partner portals do not establish consumer cart automation.",
            "Automated cart creation, modification and checkout handoff are unsupported.",
            "A supported deep-link specification was not identified.",
        ],
    ),
    PlatformName.INSTAMART: _browser_capability(
        PlatformName.INSTAMART,
        limitations=[
            "No public consumer cart API was identified.",
            "The Instamart brand portal is for sellers and does not establish consumer cart automation.",
            "Automated cart creation, modification and checkout handoff are unsupported.",
            "A supported deep-link specification was not identified.",
        ],
    ),
    PlatformName.ZEPTO: _browser_capability(
        PlatformName.ZEPTO,
        limitations=[
            "No public consumer cart API was identified.",
            "The Zepto brand portal is for sellers and does not establish consumer cart automation.",
            "Automated cart creation, modification and checkout handoff are unsupported.",
            "A supported deep-link specification was not identified.",
        ],
    ),
    PlatformName.AMAZON_NOW: _browser_capability(
        PlatformName.AMAZON_NOW,
        limitations=[
            "No public Amazon Now consumer cart API was identified.",
            "Amazon's seller APIs do not establish consumer cart modification access.",
            "Automated cart creation, modification and checkout handoff are unsupported.",
            "A supported deep-link specification was not identified.",
        ],
    ),
    PlatformName.BBNOW: _browser_capability(
        PlatformName.BBNOW,
        limitations=[
            "No public BB Now consumer cart API was identified.",
            "The official BigBasket website supports browser-based shopping only.",
            "Automated cart creation, modification and checkout handoff are unsupported.",
            "A supported deep-link specification was not identified.",
        ],
    ),
}


def get_platform_capability(
    platform: PlatformName,
) -> PlatformCapability:
    return PLATFORM_CAPABILITIES[platform]


def get_platform_capabilities() -> dict[
    PlatformName,
    PlatformCapability,
]:
    return dict(PLATFORM_CAPABILITIES)
