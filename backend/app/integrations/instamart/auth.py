import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class InstamartConfigurationError(RuntimeError):
    pass


class InstamartSettings(BaseSettings):
    resource_url: str = "https://mcp.swiggy.com/im"
    authorization_server_url: str = "https://mcp.swiggy.com/auth"
    token_endpoint: str = "https://mcp.swiggy.com/auth/token"
    redirect_uri: str = (
        "http://localhost:8000/api/v1/instamart/oauth/callback"
    )
    client_name: str = "Savora"
    scopes: str = "mcp:tools"
    token_file: Path = Path("~/.savora/instamart_tokens.enc")
    token_encryption_key: SecretStr | None = None
    callback_timeout_seconds: float = 300
    discovery_timeout_seconds: float = 30

    model_config = SettingsConfigDict(
        env_prefix="SWIGGY_MCP_",
        case_sensitive=False,
        extra="ignore",
    )


class EncryptedTokenStore:
    def __init__(
        self,
        token_file: Path,
        encryption_key: SecretStr | None,
    ):
        self.token_file = token_file.expanduser()
        self.encryption_key = encryption_key

    def _fernet(self) -> Fernet:
        if self.encryption_key is None:
            raise InstamartConfigurationError(
                "SWIGGY_MCP_TOKEN_ENCRYPTION_KEY is required"
            )

        try:
            return Fernet(self.encryption_key.get_secret_value())
        except (TypeError, ValueError) as exc:
            raise InstamartConfigurationError(
                "SWIGGY_MCP_TOKEN_ENCRYPTION_KEY is invalid"
            ) from exc

    def _load(self) -> dict[str, Any]:
        if not self.token_file.exists():
            return {}

        try:
            decrypted = self._fernet().decrypt(
                self.token_file.read_bytes()
            )
            data = json.loads(decrypted)
        except (InvalidToken, OSError, json.JSONDecodeError) as exc:
            raise InstamartConfigurationError(
                "Unable to read encrypted Instamart token storage"
            ) from exc

        if not isinstance(data, dict):
            raise InstamartConfigurationError(
                "Encrypted Instamart token storage is malformed"
            )
        return data

    def _save(self, data: dict[str, Any]) -> None:
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        encrypted = self._fernet().encrypt(
            json.dumps(data, separators=(",", ":")).encode("utf-8")
        )
        temporary_file = self.token_file.with_suffix(".tmp")
        temporary_file.write_bytes(encrypted)
        os.replace(temporary_file, self.token_file)

    async def get_tokens(self) -> OAuthToken | None:
        token_data = self._load().get("tokens")
        if token_data is None:
            return None
        return OAuthToken.model_validate(token_data)

    async def set_tokens(self, tokens: OAuthToken) -> None:
        data = self._load()
        data["tokens"] = tokens.model_dump(mode="json")
        data["expires_at"] = (
            datetime.now(timezone.utc).timestamp()
            + (tokens.expires_in or 0)
        )
        self._save(data)

    async def get_client_info(
        self,
    ) -> OAuthClientInformationFull | None:
        client_data = self._load().get("client_info")
        if client_data is None:
            return None
        return OAuthClientInformationFull.model_validate(client_data)

    async def set_client_info(
        self,
        client_info: OAuthClientInformationFull,
    ) -> None:
        data = self._load()
        data["client_info"] = client_info.model_dump(mode="json")
        self._save(data)

    def expires_at(self) -> float | None:
        value = self._load().get("expires_at")
        return float(value) if value is not None else None

    def clear(self) -> None:
        if self.token_file.exists():
            self.token_file.unlink()
