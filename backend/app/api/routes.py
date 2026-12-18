
from fastapi import APIRouter, HTTPException

from app.engines.availability import PlatformComparisonResult
from app.schemas.cart import ShoppingCartRequest
from app.orchestration.platform_orchestrator import PlatformOrchestrator


router = APIRouter()

orchestrator = PlatformOrchestrator()


@router.post(
    "/compare",
    response_model=list[PlatformComparisonResult]
)
async def compare_platforms(request: ShoppingCartRequest):

    try:
        results = await orchestrator.compare_platforms(request)

        if not results:
            raise HTTPException(
                status_code=503,
                detail="All platform adapters failed"
            )

        return results

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Comparison failed"
        ) from exc
