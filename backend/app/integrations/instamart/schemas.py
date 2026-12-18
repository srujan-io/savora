from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class InstamartConnectionStatus(str, Enum):
    NOT_AUTHENTICATED = "not_authenticated"
    AUTHORIZATION_REQUIRED = "authorization_required"
    DISCOVERING = "discovering"
    CONNECTED = "connected"
    ERROR = "error"


class ToolDefinition(BaseModel):
    name: str
    description: str | None = None
    input_schema: dict[str, Any]


class ToolCatalogue(BaseModel):
    tool_count: int
    tool_names: list[str]
    tools: list[ToolDefinition]


class MCPInitializationResult(BaseModel):
    protocol_version: str | None = None
    server_name: str | None = None
    server_version: str | None = None


class MCPDiscoveryResult(BaseModel):
    initialization: MCPInitializationResult
    catalogue: ToolCatalogue


class OAuthStartResponse(BaseModel):
    status: InstamartConnectionStatus
    authorization_url: str | None = None
    message: str


class OAuthCallbackResponse(BaseModel):
    status: InstamartConnectionStatus
    message: str


class ConnectionDiagnostic(BaseModel):
    status: InstamartConnectionStatus
    authenticated: bool
    catalogue: ToolCatalogue | None = None
    initialization: MCPInitializationResult | None = None
    authorization_url: str | None = None
    error: str | None = Field(default=None, exclude=True)
