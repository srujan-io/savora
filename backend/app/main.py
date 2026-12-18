
from fastapi import FastAPI
from app.api.instamart_routes import router as instamart_router
from app.api.routes import router

app = FastAPI(
    title="Savora API",
    description="Multi-platform Quick Commerce Shopping Optimizer",
    version="0.2.0"
)

app.include_router(router, prefix="/api/v1", tags=["Shopping"])
app.include_router(
    instamart_router,
    prefix="/api/v1",
    tags=["Instamart Integration"],
)


@app.get("/")
def root():
    return {
        "message": "Savora backend is running!",
        "version": "0.2.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "savora-backend"
    }
