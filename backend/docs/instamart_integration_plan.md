# Swiggy Instamart MCP integration plan

## Status and evidence boundary

This plan is for the first live Swiggy Instamart integration through the
official Swiggy MCP endpoint. It deliberately does not implement an MCP client
or assume that any tool is available to Savora.

The public evidence inspected on 2026-12-18 is:

- `https://mcp.swiggy.com`
- `https://mcp.swiggy.com/.well-known/oauth-protected-resource`
- `https://mcp.swiggy.com/.well-known/oauth-authorization-server/auth`
- `https://developers.swiggy.com`

The MCP resource metadata identifies:

- Resource: `https://mcp.swiggy.com`
- Authorization server: `https://mcp.swiggy.com/auth`
- Supported scopes: `mcp:tools`, `mcp:resources`, `mcp:prompts`
- Bearer methods: HTTP Authorization header
- Resource signing algorithm: `RS256`

The OAuth authorization-server metadata identifies:

- Authorization endpoint: `https://mcp.swiggy.com/auth/authorize`
- Token endpoint: `https://mcp.swiggy.com/auth/token`
- Dynamic registration endpoint:
  `https://mcp.swiggy.com/auth/register`
- Response type: `code`
- Grants: `authorization_code`, `refresh_token`
- PKCE method: `S256`
- Token endpoint authentication: `none`, `client_secret_post`, and
  `client_secret_basic`

No public official MCP tool catalog or tool schemas were available from the
resource endpoint without authentication. The endpoint returned 401 and an
OAuth challenge. The public developer portal was a general Swiggy API portal,
not a published Instamart MCP tool catalog. Therefore, exact MCP tool names,
input schemas, output schemas, and tool availability remain unverified.

This evidence boundary is important: an OAuth-protected MCP server exists, but
the existence of the server does not prove that an individual application can
register, receive credentials, or call Instamart tools.

## Official integration overview

The technically plausible integration is a standard OAuth-protected MCP
Streamable HTTP client:

1. Discover OAuth metadata from the official protected-resource metadata.
2. Register a client through the official dynamic-registration endpoint, if
   registration is available to the developer.
3. Start an Authorization Code flow with PKCE.
4. Exchange the authorization code for access and refresh tokens.
5. Call the official MCP resource with a Bearer token.
6. Discover tools through MCP initialization and `tools/list`.
7. Call only tools that are present in that application's live tool list.

No endpoint, tool name, or tool schema should be copied from unofficial
sources. The official resource endpoint is protected and must not be
reverse-engineered.

## Authentication flow

### Individual developer registration

The official authorization metadata advertises dynamic client registration at
`https://mcp.swiggy.com/auth/register`.

An unauthenticated registration probe established that:

- `redirect_uris` is required and must be a non-empty array.
- Registration requests use JSON.
- The endpoint accepts `POST`.

A registration request containing only `redirect_uris` returned HTTP 500.
This does not establish that registration is available to individual
developers, nor does it establish which additional fields or approval are
required. Do not infer a successful registration flow from this probe.

The next implementation step must be to obtain the official registration
instructions or approval from Swiggy Builders Club. Until then, registration
must remain unverified.

### OAuth authorization

The metadata supports Authorization Code and Refresh Token grants with PKCE
`S256`.

The intended public-client flow is:

1. Generate a cryptographically random PKCE verifier and `S256` challenge.
2. Generate a cryptographically random OAuth state value.
3. Redirect the user to the official authorization endpoint.
4. Request the `mcp:tools` scope, plus `mcp:resources` or `mcp:prompts` only
   when the application has a verified need for them.
5. Validate the returned state.
6. Exchange the code at the official token endpoint using the exact registered
   redirect URI and PKCE verifier.
7. Store refresh tokens securely and refresh them through the official token
   endpoint.

Do not use a client secret in frontend code. A browser-only public client should
use PKCE and the `none` token endpoint authentication method if that is
confirmed by the official registration response. Backend confidential clients
may use one of the metadata-supported authentication methods only after
Swiggy's official registration instructions confirm which method applies.

### Redirect configuration

The registration endpoint requires `redirect_uris`. Exact approved redirect
formats and application registration requirements are not publicly verified.

For local development, use a dedicated loopback callback only if the official
registration response accepts it. An observed registration probe using
localhost and 127.0.0.1 returned HTTP 500, so localhost support is not
confirmed.

Do not use wildcard redirects, arbitrary local ports, or production redirect
URIs without official approval. The callback URI must exactly match the
registered URI.

## Required environment variables

No credentials are currently available. The following names are planned
configuration only; they must not be interpreted as official credential names.
The exact official names must be confirmed before client implementation.

```dotenv
SWIGGY_MCP_RESOURCE_URL=https://mcp.swiggy.com
SWIGGY_MCP_AUTHORIZATION_SERVER_URL=https://mcp.swiggy.com/auth
SWIGGY_MCP_CLIENT_ID=
SWIGGY_MCP_CLIENT_SECRET=
SWIGGY_MCP_REDIRECT_URI=
SWIGGY_MCP_SCOPES=mcp:tools
SWIGGY_MCP_TOKEN_STORE_ENCRYPTION_KEY=
```

Configuration notes:

- `SWIGGY_MCP_CLIENT_SECRET` must be omitted for a PKCE public client unless
  official registration explicitly issues one.
- `SWIGGY_MCP_TOKEN_STORE_ENCRYPTION_KEY` is a local application secret for
  encrypted token persistence; it is not a Swiggy credential.
- Never place credentials or tokens in frontend code or committed files.
- Use a local `.env` excluded by source control for development.
- Production secrets should come from the deployment's secret manager.

The official metadata currently documents endpoint URLs. The planned
environment-variable names above are Savora implementation choices and are not
official Swiggy configuration names.

## Documented MCP tools

The following tool categories are **unverified**, because no authenticated
official tool catalog was publicly accessible:

| Capability | Official tool name | Exact purpose | Status |
| --- | --- | --- | --- |
| Product search | Unknown | Unknown | Unverified |
| Product details | Unknown | Unknown | Unverified |
| Variants | Unknown | Unknown | Unverified |
| Pricing | Unknown | Unknown | Unverified |
| Availability / inventory | Unknown | Unknown | Unverified |
| Cart creation | Unknown | Unknown | Unverified |
| Cart modification | Unknown | Unknown | Unverified |
| Cart retrieval | Unknown | Unknown | Unverified |
| Checkout handoff | Unknown | Unknown | Unverified |

Do not infer tool names such as `search_products`, `get_product_details`,
`add_to_cart`, or `checkout`. They are intentionally omitted.

The implementation must perform MCP initialization and `tools/list` after
authentication, then verify the exact tool name and JSON schema returned by
the server. A documented tool is not automatically available to Savora:

- The application may not have the required scope.
- The application may not have production approval.
- The tool may be in a sandbox-only allowlist.
- The server may expose different tools by account, region, or environment.

## Savora schema mapping

The exact MCP response fields are unknown. The mapping below is a
schema-design target only and must be updated after authenticated tool
discovery.

### `RequestedProduct`

Savora sends a requested product name, optional brand and variant, positive
Decimal quantity, and `Unit`.

The MCP client should pass the request to the exact official search tool only
after discovering that tool. It must not guess search parameters.

### `PlatformProduct`

When an official product response is available, map only fields that have
verified semantics:

- `platform_product_id`: verified stable MCP product or listing identifier.
- `platform`: `instamart`.
- `product_name`: verified display name.
- `brand`: verified brand, or `None` when absent.
- `variant`: verified variant, or `None` when absent.
- `pack_size`: verified numeric pack size, converted to `Decimal`.
- `unit`: verified unit mapped to Savora's `Unit`.
- `packs_required`: calculated by Savora's existing pack calculation.
- `price`: verified price per pack, converted to `Decimal`.
- `line_total`: verified or deterministically calculated line total.
- `is_available`: true only when official availability explicitly says the
  product is available.
- `available_packs`: explicit inventory count, or `None` if inventory is
  unknown.

Do not interpret missing inventory as unlimited stock.

### `ShoppingCartRequest`

The request location, memberships, preferred payment method, and applied
coupon are existing Savora inputs. They can only be passed to an MCP tool when
the official tool schema explicitly accepts those values.

### `PlatformCart`

Build a `PlatformCart` only after all required response fields are available:

- `platform`: `PlatformName.INSTAMART`.
- `products`: mapped `PlatformProduct` objects.
- `unavailable_items`: requested products not returned by a verified search.
- `availability`: derive only from verified availability responses.
- `pricing`: use the existing `CheckoutPricing` model and pricing engine.
- `offers`: map only verified offer data.
- `is_serviceable`: true only when an official response verifies serviceability.

Never use a search result to infer cart creation or modification access.

### `CheckoutPricing`

Use `Decimal` for every monetary field. Preserve `FeeComponent` verification
statuses and never treat unknown fees as zero. The existing pricing engine
must remain the only checkout arithmetic authority.

## Unsupported or unverified requirements

The following remain unsupported or unverified:

- Exact MCP tool names and JSON schemas.
- Product search tool availability.
- Product detail, variant, pricing, availability and cart tool availability.
- Dynamic client registration success for an individual developer.
- Localhost redirect support.
- Required application registration fields beyond `redirect_uris`.
- Production approval, sandbox approval, or a test account.
- Region and location requirements.
- Cart creation, modification, retrieval, or checkout handoff support.
- Offer discovery support.
- Whether a tool can be called with a user token or only an application token.
- Whether tool availability differs by account or environment.

The current capability registry remains browser-assisted and marks automated
cart creation, modification and checkout handoff unsupported. It should not
be changed until authenticated official tool discovery proves otherwise.

## Implementation sequence

1. Obtain official Swiggy Builders Club registration instructions and approval.
2. Confirm the exact dynamic-registration fields and approved redirect URI
   formats.
3. Confirm whether localhost development is supported and which environment
   is available for testing.
4. Register a development application and store credentials only in secret
   configuration.
5. Implement OAuth metadata discovery and PKCE Authorization Code flow.
6. Implement secure token storage and refresh.
7. Implement MCP initialization and authenticated `tools/list`.
8. Record the live tool names and schemas in a versioned adapter contract.
9. Implement a response parser for each verified tool.
10. Map verified responses to `PlatformProduct`, `PlatformCart`, and
    `CheckoutPricing`.
11. Add the Instamart MCP adapter behind a provider/configuration switch.
12. Keep the existing mock adapter as the default until live verification
    succeeds.
13. Enable the live adapter only in a configured environment.

Do not add a fallback that silently converts a live authentication or tool
failure into mock data. Mock and live behavior must be explicit.

## Testing strategy

### Unit tests

- OAuth metadata parsing.
- PKCE verifier/challenge generation.
- State validation.
- Redirect URI exact-match validation.
- Token refresh and expiry handling.
- MCP initialization and `tools/list` response parsing.
- Tool-name allowlisting.
- Response schema validation.
- `Decimal` conversion and precision.
- Unknown inventory remains `None`.
- Missing or malformed fields produce explicit errors.
- No secret appears in logs or serialized responses.

### Contract tests

Use recorded official MCP responses, with credentials removed, to verify:

- Exact tool names.
- Exact input schemas.
- Exact output schemas.
- Product search to `PlatformProduct` mapping.
- Availability and inventory semantics.
- Pricing and fee verification statuses.
- Cart operation support, only if officially available.

### Integration tests

- Dynamic registration with an official development redirect.
- Authorization Code flow with PKCE.
- Refresh token flow.
- Authenticated MCP initialization.
- Authenticated `tools/list`.
- One verified read-only product search.
- One verified product-detail call, if documented.
- One verified availability/pricing call, if documented.
- Explicit failure when a tool is absent from the live allowlist.

Do not test cart mutation or checkout until official tool discovery and
approval explicitly establish those operations.

### Production readiness

Before production:

- Obtain Swiggy approval for the required operations.
- Confirm which tools are production-enabled.
- Confirm rate limits and retry rules from official documentation.
- Confirm user consent and token lifecycle requirements.
- Confirm allowed redirect URIs and callback hostnames.
- Confirm observability without logging secrets or personal data.
- Confirm that mock functionality remains the default when live
  configuration is absent.

## Technical conclusion

Technically possible today:

- Discover official OAuth protected-resource metadata.
- Discover official authorization, token, and dynamic-registration endpoints.
- Implement OAuth Authorization Code with PKCE and token refresh.
- Implement MCP initialization and tool discovery once authenticated.

Requires registration or approval:

- Successful dynamic client registration.
- An approved redirect URI.
- An application/client ID.
- Any client secret, if a confidential client is approved.
- Access to Instamart MCP tools.
- Production access, if the tools are approval-gated.
- Cart creation, modification, or checkout operations, if such tools exist.

Exact next implementation steps:

1. Obtain official Swiggy Builders Club registration instructions.
2. Confirm localhost support and approved redirect formats.
3. Obtain a development client or approved registration flow.
4. Authenticate and retrieve the live `tools/list` catalog.
5. Record exact tool names and schemas.
6. Implement only verified read-only tools first.
7. Add live adapter configuration without changing the mock default.
