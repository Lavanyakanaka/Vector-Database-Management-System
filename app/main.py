from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")
app.include_router(api_router)


@app.get("/health")
def health() -> JSONResponse:
    return JSONResponse(content={"status": "ok"})
