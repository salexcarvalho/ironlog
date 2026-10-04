"""IronLog API — Main FastAPI application with Swagger, middleware, and rate limiting."""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.database import ensure_runtime_schema, init_db, seed_core_reference_data
from app.core.errors import APIError, normalize_error_detail
from app.core.logger import logger, request_logger
from app.core.middleware import ResponseEnvelopeMiddleware
from app.core.observability import api_observability
from app.core.rate_limiter import limiter
from app.core.runtime_seeds import run_runtime_seeds

# ── Lifespan ──


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and log startup."""
    logger.info("Starting IronLog API...")
    if settings.debug:
        await init_db()
        logger.info("Database initialized (dev mode)")
    if settings.runtime_schema_sync:
        await ensure_runtime_schema()
        logger.info("Runtime schema sync completed")
    else:
        logger.info("Runtime schema sync disabled")
    await seed_core_reference_data()
    logger.info("Core reference seeds completed")
    await run_runtime_seeds()
    logger.info("Runtime seeds completed")
    logger.info("API running on %s:%s", settings.host, settings.port)
    yield
    logger.info("Shutting down IronLog API...")


# ── Application Factory ──


def _rotulo_de_rota(request: Request) -> str:
    """Caminho com os parâmetros no formato de template, não com os valores.

    A métrica gravava `request.url.path` cru, e `/health/metrics` era público:
    slug de academia, id de usuário, de consulta e de perfil profissional
    apareciam em `top_paths` para quem pedisse. Além do vazamento, a métrica não
    servia para nada — cada id virava um balde próprio, então `top_paths` era
    uma lista de identificadores, não de rotas.

    Requisição que não casou com rota nenhuma vira um rótulo fixo: varredura de
    scanner não deve nem poluir o contador nem ecoar a URL de volta.
    """
    rota = request.scope.get("route")
    caminho = getattr(rota, "path", None)
    return caminho if caminho else "<sem rota>"


def create_app() -> FastAPI:
    """Create and configure the FastAPI application with Swagger UI."""

    app = FastAPI(
        title="IronLog API",
        version="0.1.0",
        description="""
## IronLog API — Backend para o app de treino

### Autenticação
Endpoints protegidos aceitam JWT Bearer (`Authorization`) para mobile/API e cookie httpOnly para dashboard web.
Quando autenticar por cookie, métodos mutáveis (`POST/PUT/PATCH/DELETE`) exigem header CSRF.

### Resposta Padrão
```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "requestId": "req_abc123",
    "timestamp": "2026-04-06T14:30:00Z",
    "processTime": "0.123s"
  }
}
```

### Status
- ✅ **Auth** — register, login, refresh, logout, forgot/reset password
- ✅ **Users** — profile CRUD, avatar upload, real stats
- ✅ **Exercises** — 80 exercises seeded, muscle groups, search/filter
- ✅ **Sync** — push/pull/resolve with DB persistence
- ✅ **Admin** — user/exercise management, system metrics
- ✅ **Health** — DB connectivity check
- ✅ **Social** — feed, follow, share, community templates (MVP)
- ✅ **Referrals** — code generation and redeem reward flow
- 🚧 **Management** — multi-tenant gym management (Dashboard V1)
        """,
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=f"{settings.api_prefix}/redoc",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        lifespan=lifespan,
        swagger_ui_parameters={
            "defaultModelsExpandDepth": -1,
            "displayRequestDuration": True,
            "filter": True,
        },
    )

    # ── Middleware ─

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Response Envelope
    app.add_middleware(ResponseEnvelopeMiddleware)

    # Request logging with timing
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        request_id = getattr(request.state, "request_id", "unknown")

        request_logger.log_request(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration=process_time,
            request_id=request_id,
        )
        api_observability.record_request(
            method=request.method,
            path=_rotulo_de_rota(request),
            status_code=response.status_code,
            duration=process_time,
            csrf_failed=bool(getattr(request.state, "csrf_failed", False)),
        )

        response.headers["X-Process-Time"] = f"{process_time:.3f}"
        return response

    # ── Error contract ──
    #
    # FastAPI's default handler serializes ``HTTPException.detail`` under a
    # ``detail`` key, which buries the standardized ``error.code`` built by
    # ``app.core.errors`` and leaves clients unable to branch on it. These
    # handlers emit the envelope documented in API_PLAN/SPECS §4 directly;
    # ResponseEnvelopeMiddleware passes it through untouched because it already
    # carries a ``success`` key.

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        payload = normalize_error_detail(
            exc.detail,
            exc.status_code,
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=payload,
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])[1:]) or None,
                "message": err.get("msg"),
                "type": err.get("type"),
            }
            for err in exc.errors()
        ]
        payload = normalize_error_detail(None, 422, request_id=getattr(request.state, "request_id", None))
        payload["error"]["code"] = APIError.VALIDATION_ERROR
        payload["error"]["message"] = "Request validation failed"
        payload["error"]["details"] = details
        return JSONResponse(status_code=422, content=payload)

    # Rate limiting
    if settings.rate_limit_per_minute > 0:
        app.state.limiter = limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
        app.add_middleware(SlowAPIMiddleware)

    # ── Routers ──

    from app.routers import (
        admin,
        ai,
        ai_analysis,
        auth,
        branding,
        challenges,
        consultations,
        exercises,
        gamification,
        health,
        management,
        marketplace,
        mcp,
        overview_v2,
        payments,
        premium,
        professional,
        referrals,
        social,
        sync,
        users,
        whitelabel,
        workouts,
    )

    app.include_router(health.router, prefix=settings.api_prefix, tags=["Health"])
    app.include_router(auth.router, prefix=f"{settings.api_prefix}/auth", tags=["Auth"])
    app.include_router(users.router, prefix=f"{settings.api_prefix}/users", tags=["Users"])
    app.include_router(exercises.router, prefix=f"{settings.api_prefix}/exercises", tags=["Exercises"])
    app.include_router(sync.router, prefix=f"{settings.api_prefix}/sync", tags=["Sync"])
    app.include_router(workouts.router, prefix=settings.api_prefix, tags=["Workouts"])
    app.include_router(professional.router, prefix=settings.api_prefix, tags=["Professional"])
    app.include_router(admin.router, prefix=settings.api_prefix, tags=["Admin"])
    app.include_router(premium.router, prefix=settings.api_prefix, tags=["Premium & Analytics"])
    app.include_router(gamification.router, prefix=settings.api_prefix, tags=["Gamification"])
    app.include_router(challenges.router, prefix=settings.api_prefix, tags=["Challenges"])
    app.include_router(payments.router, prefix=settings.api_prefix, tags=["Payments"])
    app.include_router(social.router, prefix=settings.api_prefix, tags=["Social & Community"])
    app.include_router(referrals.router, prefix=settings.api_prefix, tags=["Referrals"])
    app.include_router(marketplace.router, prefix=settings.api_prefix, tags=["Marketplace"])
    app.include_router(
        consultations.router,
        prefix=settings.api_prefix,
        tags=["Consultations"],
    )
    app.include_router(
        whitelabel.router,
        prefix=settings.api_prefix,
        tags=["White-label"],
    )
    app.include_router(
        branding.router,
        prefix=settings.api_prefix,
        tags=["Branding"],
    )
    app.include_router(
        management.router,
        prefix=settings.api_prefix,
        tags=["Management"],
    )
    app.include_router(
        ai.router,
        prefix=settings.api_prefix,
        tags=["AI"],
    )
    app.include_router(
        ai_analysis.router,
        prefix=settings.api_prefix,
        tags=["AI"],
    )
    app.include_router(
        mcp.router,
        prefix=settings.api_prefix,
        tags=["MCP"],
    )
    app.include_router(
        overview_v2.router,
        prefix=f"{settings.api_prefix}/overview/v2",
        tags=["Overview v2"],
    )

    # ── Root ─

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": settings.app_name,
            "version": "0.1.0",
            "status": "running",
            "swagger": f"{settings.api_prefix}/docs",
            "redoc": f"{settings.api_prefix}/redoc",
        }

    return app


app = create_app()
