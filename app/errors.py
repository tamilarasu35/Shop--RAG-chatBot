from typing import Any


class ErrorCode:
    INVALID_REQUEST = "invalid_request"
    UNAUTHENTICATED = "unauthenticated"
    MESSAGE_TOO_LONG = "message_too_long"
    RATE_LIMITED = "rate_limited"
    UPSTREAM_LLM_ERROR = "upstream_llm_error"
    INTERNAL_ERROR = "internal_error"
    NOT_FOUND = "not_found"


class AppError(Exception):
    """Application-level HTTP error rendered in the standard JSON error shape."""

    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        extra: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.extra = extra or {}
        self.headers = headers or {}
        super().__init__(detail)


class ToolInputError(Exception):
    """Raised when tool arguments from the model are invalid; returned to the model."""
