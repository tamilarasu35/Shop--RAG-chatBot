import logging
import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_API_KEY_RE = re.compile(r"sk-ant-[A-Za-z0-9_-]+")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{5,}\d|\d{7,})(?!\d)")


def redact_text(text: str) -> str:
    """Mask email addresses, Anthropic API keys, and 7+ digit phone-like numbers."""
    masked = _API_KEY_RE.sub("[REDACTED_KEY]", text)
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", masked)
    masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
    return masked


class RedactionFilter(logging.Filter):
    """Logging filter that masks sensitive values in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_text(record.getMessage())
        record.args = ()
        return True


def configure_logging_redaction() -> None:
    """Attach RedactionFilter to application loggers."""
    filt = RedactionFilter()
    for name in ("shopdemo", "shopdemo.api", "shopdemo.orders", "shopdemo.tools", "app.llm"):
        logger = logging.getLogger(name)
        if not any(isinstance(existing, RedactionFilter) for existing in logger.filters):
            logger.addFilter(filt)
