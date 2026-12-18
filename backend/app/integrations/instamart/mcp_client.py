from collections.abc import Callable

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.integrations.instamart.oauth import InstamartOAuthService
from app.integrations.instamart.schemas import (
    MCPDiscoveryResult,
    MCPInitializationResult,
)
from app.integrations.instamart.tool_discovery import (
    ToolDiscoveryService,
)


class InstamartMCPClient:
    def __init__(
        self,
        oauth_service: InstamartOAuthService,
        *,
        http_client_factory: Callable[
            [],
            httpx2.AsyncClient,
        ] = httpx2.AsyncClient,
        session_factory=ClientSession,
        transport_factory=streamable_http_client,
    ):
        self.oauth_service = oauth_service
        self.http_client_factory = http_client_factory
        self.session_factory = session_factory
        self.transport_factory = transport_factory

    async def discover(self) -> MCPDiscoveryResult:
        async with self.http_client_factory(
            auth=self.oauth_service.provider
        ) as http_client:
            async with self.transport_factory(
                self.oauth_service.settings.resource_url,
                http_client=http_client,
            ) as streams:
                async with self.session_factory(*streams) as session:
                    initialized = await session.initialize()
                    tools_result = await session.list_tools()

        server_info = initialized.serverInfo
        initialization = MCPInitializationResult(
            protocol_version=initialized.protocolVersion,
            server_name=server_info.name,
            server_version=server_info.version,
        )
        catalogue = ToolDiscoveryService.parse(tools_result)

        return MCPDiscoveryResult(
            initialization=initialization,
            catalogue=catalogue,
        )
