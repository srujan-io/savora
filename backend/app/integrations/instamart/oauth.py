import asyncio
import base64
import hashlib
import secrets
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import httpx
from mcp.client.auth import OAuthClientProvider
from mcp.shared.auth import (
    AuthorizationCodeResult,
    OAuthClientMetadata,
    OAuthToken,
)

from app.integrations.instamart.auth import (
    EncryptedTokenStore,
    InstamartSettings,
)


class OAuthFlowError(RuntimeError):
    pass


class OAuthCallbackValidationError(OAuthFlowError):
    pass


class AuthenticationRequiredError(OAuthFlowError):
    pass


def generate_pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(32)
    challenge = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge_text = (
        base64.urlsafe_b64encode(challenge)
        .decode("ascii")
        .rstrip("=")
    )
    return verifier, challenge_text


class OAuthFlowCoordinator:
    def __init__(self, callback_timeout_seconds: float):
        self.callback_timeout_seconds = callback_timeout_seconds
        self.authorization_url: str | None = None
        self.expected_state: str | None = None
        self.authorization_url_event = asyncio.Event()
        self.callback_future: asyncio.Future[
            AuthorizationCodeResult
        ] | None = None

    def reset(self) -> None:
        self.authorization_url = None
        self.expected_state = None
        self.authorization_url_event = asyncio.Event()
        self.callback_future = asyncio.get_running_loop().create_future()

    async def redirect_handler(self, authorization_url: str) -> None:
        query = parse_qs(urlparse(authorization_url).query)
        state_values = query.get("state")
        if not state_values:
            raise OAuthCallbackValidationError(
                "Authorization URL did not include state"
            )
        self.authorization_url = authorization_url
        self.expected_state = state_values[0]
        self.authorization_url_event.set()

    async def callback_handler(self) -> AuthorizationCodeResult:
        if self.callback_future is None:
            raise OAuthCallbackValidationError(
                "OAuth callback flow has not started"
            )
        try:
            return await asyncio.wait_for(
                self.callback_future,
                timeout=self.callback_timeout_seconds,
            )
        except TimeoutError as exc:
            raise OAuthCallbackValidationError(
                "OAuth callback timed out"
            ) from exc

    async def handle_callback(
        self,
        code: str,
        state: str,
        iss: str | None = None,
    ) -> None:
        if not code:
            raise OAuthCallbackValidationError(
                "Authorization code is missing"
            )
        if self.expected_state is None:
            raise OAuthCallbackValidationError(
                "OAuth authorization flow has not started"
            )
        if not secrets.compare_digest(state, self.expected_state):
            raise OAuthCallbackValidationError(
                "OAuth state validation failed"
            )
        if self.callback_future is None or self.callback_future.done():
            raise OAuthCallbackValidationError(
                "OAuth callback is no longer pending"
            )

        self.callback_future.set_result(
            AuthorizationCodeResult(
                code=code,
                state=state,
                iss=iss,
            )
        )

    async def wait_for_authorization_url(self) -> str:
        await self.authorization_url_event.wait()
        if self.authorization_url is None:
            raise OAuthCallbackValidationError(
                "Authorization URL is unavailable"
            )
        return self.authorization_url


class InstamartOAuthService:
    def __init__(
        self,
        settings: InstamartSettings,
        token_store: EncryptedTokenStore,
        coordinator: OAuthFlowCoordinator,
        *,
        http_client_factory=httpx.AsyncClient,
    ):
        self.settings = settings
        self.token_store = token_store
        self.coordinator = coordinator
        self.http_client_factory = http_client_factory
        self.provider = OAuthClientProvider(
            server_url=settings.resource_url,
            client_metadata=OAuthClientMetadata(
                redirect_uris=[settings.redirect_uri],
                client_name=settings.client_name,
                scope=settings.scopes,
                grant_types=[
                    "authorization_code",
                    "refresh_token",
                ],
                response_types=["code"],
                token_endpoint_auth_method="none",
                application_type="native",
            ),
            storage=token_store,
            redirect_handler=coordinator.redirect_handler,
            callback_handler=coordinator.callback_handler,
        )

    async def has_valid_stored_tokens(self) -> bool:
        tokens = await self.token_store.get_tokens()
        return tokens is not None

    async def ensure_fresh_tokens(self) -> OAuthToken | None:
        tokens = await self.token_store.get_tokens()
        if tokens is None:
            return None

        expires_at = self.token_store.expires_at()
        if expires_at is None:
            return tokens

        now = datetime.now(timezone.utc).timestamp()
        if expires_at - now > 60:
            return tokens

        return await self.refresh_tokens(tokens)

    async def refresh_tokens(
        self,
        tokens: OAuthToken | None = None,
    ) -> OAuthToken:
        current = tokens or await self.token_store.get_tokens()
        if current is None or current.refresh_token is None:
            raise AuthenticationRequiredError(
                "No refresh token is available"
            )

        async with self.http_client_factory() as client:
            response = await client.post(
                self.settings.token_endpoint,
                json={
                    "grant_type": "refresh_token",
                    "refresh_token": current.refresh_token,
                },
            )

        if response.status_code == 400:
            try:
                error = response.json().get("error")
            except (TypeError, ValueError):
                error = None
            if error == "invalid_grant":
                raise AuthenticationRequiredError(
                    "Refresh token is invalid or expired"
                )

        if response.status_code >= 400:
            raise OAuthFlowError(
                f"Token refresh failed with HTTP {response.status_code}"
            )

        data = response.json()
        refresh_token = data.get("refresh_token")
        if refresh_token is None:
            refresh_token = current.refresh_token

        refreshed = OAuthToken(
            access_token=data["access_token"],
            refresh_token=refresh_token,
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in"),
            scope=data.get("scope"),
        )
        await self.token_store.set_tokens(refreshed)
        return refreshed
