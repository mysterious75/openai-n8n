from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from config import get_settings
from utils.logger import setup_logging, get_logger
import time
import uuid


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger = get_logger(__name__)
    logger.info("Starting AI Automation Hub", version=get_settings().APP_VERSION)
    yield
    logger.info("Shutting down AI Automation Hub")


app = FastAPI(
    title="AI Automation Hub",
    version="2.0.0",
    description="Production-grade AI automation backend with n8n, OpenAI, multi-agent orchestration",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    request_id = uuid.uuid4().hex[:12]

    response = await call_next(request)

    duration = int((time.time() - start_time) * 1000)
    logger = get_logger("api")
    logger.info(
        "request_completed",
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration,
    )

    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger = get_logger("error")
    logger.error(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "path": request.url.path,
        },
    )


from api.health import router as health_router
from api.lead import router as lead_router
from api.agent import router as agent_router
from api.document import router as document_router
from api.webhook import router as webhook_router

app.include_router(health_router)
app.include_router(lead_router)
app.include_router(agent_router)
app.include_router(document_router)
app.include_router(webhook_router)


@app.get("/")
async def root():
    return {
        "app": "AI Automation Hub",
        "version": "2.0.0",
        "endpoints": {
            "health": "/health",
            "leads": {
                "qualify": "POST /leads/qualify",
                "batch": "POST /leads/batch-qualify",
            },
            "agent": {
                "chat": "POST /agent/chat",
                "multi-agent": "POST /agent/multi-agent",
                "classify": "POST /agent/classify",
            },
            "documents": {
                "process": "POST /documents/process",
                "compare": "POST /documents/compare",
            },
            "webhooks": {
                "lead-form": "POST /webhook/lead-form",
                "support-query": "POST /webhook/support-query",
                "meeting-transcript": "POST /webhook/meeting-transcript",
            },
        },
    }
