import asyncio
from contextlib import suppress

from app.integrations.instamart.auth import (
    EncryptedTokenStore,
    InstamartSettings,
)
from app.integrations.instamart.mcp_client import InstamartMCPClient
from app.integrations.instamart.oauth import (
    AuthenticationRequiredError,
    InstamartOAuthService,
    OAuthFlowCoordinator,
)
from app.integrations.instamart.schemas import (
    ConnectionDiagnostic,
    InstamartConnectionStatus,
    MCPDiscoveryResult,
    OAuthCallbackResponse,
    OAuthStartResponse,
)


class InstamartLiveIntegration:
    def __init__(
        self,
        settings: InstamartSettings | None = None,
        token_store: EncryptedTokenStore | None = None,
        oauth_service: InstamartOAuthService | None = None,
        mcp_client: InstamartMCPClient | None = None,
    ):
        self.settings = settings or InstamartSettings()
        self.token_store = token_store or EncryptedTokenStore(
            self.settings.token_file,
            self.settings.token_encryption_key,
        )
        self.coordinator = OAuthFlowCoordinator(
            self.settings.callback_timeout_seconds
        )
        self.oauth_service = oauth_service or InstamartOAuthService(
            self.settings,
            self.token_store,
            self.coordinator,
        )
        self.mcp_client = mcp_client or InstamartMCPClient(
            self.oauth_service
        )
        self.discovery_task: asyncio.Task[
            MCPDiscoveryResult
        ] | None = None

    def _start_discovery(self) -> asyncio.Task[MCPDiscoveryResult]:
        if self.discovery_task is not None:
            if not self.discovery_task.done():
                return self.discovery_task
            self.discovery_task = None

        self.discovery_task = asyncio.create_task(
            self._discover_live()
        )
        return self.discovery_task

    async def _discover_live(self) -> MCPDiscoveryResult:
        await self.oauth_service.ensure_fresh_tokens()
        return await self.mcp_client.discover()

    async def start_authentication(self) -> OAuthStartResponse:
        self.coordinator.reset()
        discovery_task = self._start_discovery()
        authorization_url_task = asyncio.create_task(
            self.coordinator.wait_for_authorization_url()
        )

        done, pending = await asyncio.wait(
            {discovery_task, authorization_url_task},
            return_when=asyncio.FIRST_COMPLETED,
        )

        if authorization_url_task in done:
            authorization_url = authorization_url_task.result()
            for task in pending:
                if task is discovery_task:
                    continue
                task.cancel()
            return OAuthStartResponse(
                status=InstamartConnectionStatus.AUTHORIZATION_REQUIRED,
                authorization_url=authorization_url,
                message="Complete OAuth authorization in the browser",
            )

        authorization_url_task.cancel()
        with suppress(asyncio.CancelledError):
            await authorization_url_task

        try:
            await discovery_task
        except Exception as exc:
            raise AuthenticationRequiredError(
                "Live Instamart authentication failed"
            ) from exc

        return OAuthStartResponse(
            status=InstamartConnectionStatus.CONNECTED,
            message="Instamart MCP is authenticated",
        )

    async def handle_callback(
        self,
        code: str,
        state: str,
        iss: str | None = None,
    ) -> OAuthCallbackResponse:
        await self.coordinator.handle_callback(code, state, iss)
        return OAuthCallbackResponse(
            status=InstamartConnectionStatus.DISCOVERING,
            message="OAuth callback accepted",
        )

    async def diagnostic(self) -> ConnectionDiagnostic:
        if self.discovery_task is None:
            if not await self.oauth_service.has_valid_stored_tokens():
                return ConnectionDiagnostic(
                    status=InstamartConnectionStatus.NOT_AUTHENTICATED,
                    authenticated=False,
                    error=None,
                )
            self._start_discovery()

        task = self.discovery_task
        if task is None:
            return ConnectionDiagnostic(
                status=InstamartConnectionStatus.ERROR,
                authenticated=False,
                error="Discovery task is unavailable",
            )

        if task.done():
            try:
                result = task.result()
            except Exception as exc:
                return ConnectionDiagnostic(
                    status=InstamartConnectionStatus.ERROR,
                    authenticated=False,
                    error=str(exc),
                )
            return ConnectionDiagnostic(
                status=InstamartConnectionStatus.CONNECTED,
                authenticated=True,
                catalogue=result.catalogue,
                initialization=result.initialization,
            )

        if self.coordinator.authorization_url_event.is_set():
            return ConnectionDiagnostic(
                status=(
                    InstamartConnectionStatus.AUTHORIZATION_REQUIRED
                ),
                authenticated=False,
                authorization_url=self.coordinator.authorization_url,
            )

        return ConnectionDiagnostic(
            status=InstamartConnectionStatus.DISCOVERING,
            authenticated=False,
        )
