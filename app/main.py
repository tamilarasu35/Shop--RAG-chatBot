import logging
import time
import uuid

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import llm
from app.config import BASE_DIR
from app.errors import AppError, ErrorCode
from app.identity import get_current_user_id
from app.schemas import ChatRequest, ChatResponse

logger = logging.getLogger("shopdemo.api")

app = FastAPI(title="ShopDemo Support Assistant")


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "detail": exc.detail},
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
    detail = "Not found." if exc.status_code == 404 else str(exc.detail)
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
def chat(body: ChatRequest, user_id: str = Depends(get_current_user_id)) -> ChatResponse:
    request_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()
    status_code = 200
    tool_names: list[str] = []
    tool_result_count = 0

    try:
        if len(body.message) > 2000:
            raise AppError(
                413,
                ErrorCode.MESSAGE_TOO_LONG,
                "Message exceeds maximum length of 2000 characters.",
            )

        history = [{"role": item.role, "content": item.content} for item in body.history]
        reply, tools_used = llm.run_chat(body.message, history, user_id)
        tool_names = [t["name"] for t in tools_used]
        tool_result_count = len(tools_used)
        return ChatResponse(reply=reply, tools_used=tools_used)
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


app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="static")
