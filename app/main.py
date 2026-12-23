import logging
import re
import time
import uuid

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config, llm
from app.config import BASE_DIR
from app.errors import AppError, ErrorCode
from app.identity import get_current_user_id
from app.logging_utils import configure_logging_redaction
from app.ratelimit import rate_limiter
from app.schemas import ChatRequest, ChatResponse
from app.store_api import router as store_api_router

_PRODUCT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")

configure_logging_redaction()
logger = logging.getLogger("shopdemo.api")

_HTML_CSP = (
    "default-src 'self'; "
    "img-src 'self' data:; "
    "style-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)

app = FastAPI(title="ShopDemo Support Assistant")


@app.middleware("http")
async def security_and_cors_middleware(request: Request, call_next) -> Response:
    origin = request.headers.get("origin")
    allowed_origin = (
        origin if origin and origin != "*" and origin in config.CORS_ALLOWED_ORIGINS else None
    )

    if request.method == "OPTIONS" and allowed_origin:
        response = Response(status_code=204)
        response.headers["Access-Control-Allow-Methods"] = "GET, POST"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-User-Id"
    else:
        response = await call_next(request)

    if allowed_origin:
        response.headers["Access-Control-Allow-Origin"] = allowed_origin
        response.headers["Vary"] = "Origin"
        if config.CORS_ALLOW_CREDENTIALS:
            response.headers["Access-Control-Allow-Credentials"] = "true"

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    if response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Content-Security-Policy"] = _HTML_CSP

    return response


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    content = {"error": exc.code, "detail": exc.detail, **exc.extra}
    return JSONResponse(
        status_code=exc.status_code,
        content=content,
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"error": ErrorCode.INVALID_REQUEST, "detail": "Invalid request payload."},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = ErrorCode.NOT_FOUND if exc.status_code == 404 else ErrorCode.INVALID_REQUEST
    detail = "Not found." if exc.status_code == 404 else "Request error."
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": code, "detail": detail},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled internal error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"error": ErrorCode.INTERNAL_ERROR, "detail": "Internal server error."},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(
    request: Request,
    body: ChatRequest,
    user_id: str = Depends(get_current_user_id),
) -> ChatResponse:
    request_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()
    status_code = 200
    tool_names: list[str] = []
    tool_result_count = 0

    try:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check_and_record(user_id, client_ip)

        if len(body.message) > 2000:
            raise AppError(
                413,
                ErrorCode.MESSAGE_TOO_LONG,
                "Message exceeds maximum length of 2000 characters.",
            )

        history = [{"role": item.role, "content": item.content} for item in body.history]
        reply, tools_used, sources = llm.run_chat(body.message, history, user_id)
        tool_names = [t["name"] for t in tools_used]
        tool_result_count = len(tools_used)
        return ChatResponse(reply=reply, tools_used=tools_used, sources=sources)
    except AppError as exc:
        status_code = exc.status_code
        raise
    except Exception:
        status_code = 500
        raise
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request_id=%s endpoint=/chat status=%s duration_ms=%s tools=%s tool_results=%s",
            request_id,
            status_code,
            duration_ms,
            tool_names,
            tool_result_count,
        )


app.include_router(store_api_router)


@app.get("/")
@app.get("/products")
def page_products() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "store" / "products.html", media_type="text/html")


@app.get("/product/{product_id}")
def page_product(product_id: str) -> FileResponse:
    if not _PRODUCT_ID_RE.fullmatch(product_id):
        raise AppError(404, ErrorCode.NOT_FOUND, "Product not found.")
    return FileResponse(BASE_DIR / "static" / "store" / "product.html", media_type="text/html")


@app.get("/orders")
def page_orders() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "store" / "orders.html", media_type="text/html")


@app.get("/orders/{_order_id}")
def page_order(_order_id: str) -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "store" / "order.html", media_type="text/html")


@app.get("/assistant")
def page_assistant() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "assistant.html", media_type="text/html")


app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=False), name="static")
