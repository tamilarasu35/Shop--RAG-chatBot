import re

from fastapi import Header

from app import config
from app.errors import AppError, ErrorCode

_USER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def get_current_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> str:
    """Resolve the requesting customer ID on the server.

    In demo mode, reads and validates the X-User-Id header.
    In production (or any non-demo mode), fails closed with 401 unauthenticated.
    """
    if config.AUTH_MODE != "demo":
        raise AppError(401, ErrorCode.UNAUTHENTICATED, "Authentication required.")

    if not x_user_id or not _USER_ID_RE.fullmatch(x_user_id):
        raise AppError(401, ErrorCode.UNAUTHENTICATED, "Invalid or missing customer identity.")

    return x_user_id
