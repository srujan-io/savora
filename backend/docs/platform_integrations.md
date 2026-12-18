# Platform integration capabilities

This document records the integration evidence available for Savora's five
quick-commerce platforms as of 2026-12-18.

## Evidence standard

Savora distinguishes these integration classes:

- **Official API**: a public, documented API for the operation being used.
- **Official partner integration**: a documented partner workflow that
  explicitly supports the operation.
- **Supported deep link**: a documented link format for handoff.
- **Browser-based user-assisted workflow**: the user performs the action on
  the platform's official website or app.
- **Unsupported or unavailable**: no supported automation was identified.

The capability registry describes automation support. Browser-based
user-assisted support is recorded separately so that product search or viewing
does not imply cart modification access.

## Findings

| Platform | Public consumer cart API found | Official partner/seller portal found | Supported deep-link specification found | Supported workflow |
| --- | --- | --- | --- | --- |
| Blinkit | No | Yes, seller and partner portals | No | Browser user-assisted |
| Swiggy Instamart | No | Yes, Instamart brand partner portal | No | Browser user-assisted |
| Zepto | No | Yes, Zepto brand seller portal | No | Browser user-assisted |
| Amazon Now | No | Amazon seller APIs exist, but not consumer cart APIs | No | Browser user-assisted |
| BB Now | No | No public consumer partner integration identified | No | Browser user-assisted |

### Blinkit

- Official consumer site: https://blinkit.com/
- Official seller hub: https://seller.blinkit.com/
- Official partner page: https://partners.blinkit.com/

The seller and partner pages establish official business onboarding, not
consumer cart automation. No public official consumer cart API or supported
deep-link specification was identified. Product search, inventory, pricing,
and offers can be viewed by a user in the official browser workflow, but
Savora must not automate cart creation, modification or checkout handoff.

### Swiggy Instamart

- Official Instamart site: https://instamart.in/
- Official Instamart brand portal: https://partner.instamart.in/instamart
- Official Swiggy Instamart partner page:
  https://www.swiggy.com/instamart-partner

The partner pages are seller/brand workflows. They do not establish an official
consumer cart API. No supported deep-link specification was identified.
Browser-based user-assisted shopping is available, while automated cart
creation, modification and checkout handoff remain unsupported.

### Zepto

- Official consumer site: https://www.zepto.com/
- Official brand partner portal: https://brands.zepto.co.in/login

The brand portal is a seller workflow, not evidence of consumer cart automation.
No public official consumer cart API or supported deep-link specification was
identified. Browser-based user-assisted shopping is available; automated cart
mutation and checkout handoff are unsupported.

### Amazon Now

- Official Amazon India site: https://www.amazon.in/
- Amazon Now page: https://www.amazon.in/now
- Official Amazon Selling Partner API documentation:
  https://developer-docs.amazon.com/sp-api/docs/welcome

Amazon's Selling Partner API is an official seller integration. It does not
establish access to a user's Amazon Now consumer cart. No public Amazon Now
consumer cart API or supported deep-link specification was identified.
Browser-based user-assisted shopping is available, while automated cart
creation, modification and checkout handoff are unsupported.

### BB Now

- Official BigBasket site: https://www.bigbasket.com/
- Official BB Now route: https://www.bigbasket.com/bbnow/

No public official consumer cart API or supported deep-link specification was
identified. Browser-based user-assisted shopping is available, while automated
cart creation, modification and checkout handoff are unsupported.

## Integration limitations

- Do not invent API endpoints or authentication schemes.
- Do not reverse-engineer private platform APIs.
- Do not bypass authentication, CAPTCHA, rate limits or platform restrictions.
- Do not infer cart modification access from product search access.
- Do not use a seller, brand or partner portal as evidence for consumer cart
  automation.
- Re-check official documentation before changing a capability from UNKNOWN or
  UNSUPPORTED.
