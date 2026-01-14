from fastapi import FastAPI
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import Base, engine
from app.api.routers.datasets import router as datasets_router
from app.api.routers.audits import router as audits_router
from app.api.routers.compare import router as compare_router
from app.api.routers.rules import router as rules_router


def create_app() -> FastAPI:
    configure_logging()
    Base.metadata.create_all(bind=engine)

    app = FastAPI(title=settings.app_name, version="0.1.0")

    app.include_router(datasets_router, prefix="/v1", tags=["datasets"])
    app.include_router(audits_router, prefix="/v1", tags=["audits"])
    app.include_router(compare_router, prefix="/v1", tags=["compare"])
    app.include_router(rules_router, prefix="/v1", tags=["rules"])

    

    return app


app = create_app()
