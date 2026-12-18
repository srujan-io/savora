from fastapi import APIRouter, HTTPException, Query

from app.integrations.instamart.integration import (
    InstamartLiveIntegration,
)
from app.integrations.instamart.schemas import (
    ConnectionDiagnostic,
    OAuthCallbackResponse,
    OAuthStartResponse,
)


router = APIRouter(prefix="/instamart")
instamart_integration = InstamartLiveIntegration()


@router.post(
    "/oauth/start",
    response_model=OAuthStartResponse,
)
async def start_instamart_oauth() -> OAuthStartResponse:
    try:
        return await instamart_integration.start_authentication()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Instamart live authentication unavailable",
        ) from exc


@router.get(
    "/oauth/callback",
    response_model=OAuthCallbackResponse,
)
async def instamart_oauth_callback(
    code: str = Query(...),
    state: str = Query(...),
    iss: str | None = Query(default=None),
) -> OAuthCallbackResponse:
    try:
        return await instamart_integration.handle_callback(
            code,
            state,
            iss,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth callback",
        ) from exc


@router.get(
    "/diagnostic",
    response_model=ConnectionDiagnostic,
)
async def instamart_diagnostic() -> ConnectionDiagnostic:
    try:
        return await instamart_integration.diagnostic()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Instamart live diagnostic unavailable",
        ) from exc
