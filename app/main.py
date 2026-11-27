import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agents.code_review_agent import SensitiveInputError
from app.agents.providers import AIProviderError
from app.agents.skill_manager import SkillManagerError
from app.core.config import settings
from app.routers.code import router as code_router
from app.routers.health import router as health_router
from app.services.code_analysis import AnalysisServiceError
from app.tools.code_analysis import CodeAnalysisToolError

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

app.include_router(health_router)
app.include_router(code_router)


@app.exception_handler(AnalysisServiceError)
async def handle_analysis_service_error(
    request: Request, exc: AnalysisServiceError
) -> JSONResponse:
    logging.getLogger(__name__).error(
        "Analysis service failed for %s %s",
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal analysis service error."},
    )


@app.exception_handler(AIProviderError)
async def handle_ai_provider_error(
    request: Request, exc: AIProviderError
) -> JSONResponse:
    logging.getLogger(__name__).error(
        "AI provider error (%s) for %s %s",
        type(exc).__name__,
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.public_detail},
    )


@app.exception_handler(SensitiveInputError)
async def handle_sensitive_input_error(
    request: Request, exc: SensitiveInputError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)},
    )


@app.exception_handler(SkillManagerError)
async def handle_skill_manager_error(
    request: Request, exc: SkillManagerError
) -> JSONResponse:
    logging.getLogger(__name__).error(
        "Required analysis skill is unavailable for %s %s: %s",
        request.method,
        request.url.path,
        exc,
    )
    return JSONResponse(
        status_code=503,
        content={"detail": "The required analysis skill is unavailable."},
    )


@app.exception_handler(CodeAnalysisToolError)
async def handle_code_analysis_tool_error(
    request: Request, exc: CodeAnalysisToolError
) -> JSONResponse:
    logging.getLogger(__name__).error(
        "Static analysis configuration error for %s %s: %s",
        request.method,
        request.url.path,
        exc,
    )
    return JSONResponse(
        status_code=503,
        content={"detail": "The static analysis configuration is invalid."},
    )
