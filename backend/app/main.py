"""FastAPI entry point for the Wonder Quest bootstrap."""

from fastapi import FastAPI

from backend.app.config import get_settings
from backend.app.logging_config import configure_logging


settings = get_settings()
configure_logging(settings)

app = FastAPI(
    title=settings.app_name,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.get("/health")
def health() -> dict[str, str]:
    """Return the deterministic, dependency-free service health response."""

    return {"status": "ok", "service": "wonder-quest"}
