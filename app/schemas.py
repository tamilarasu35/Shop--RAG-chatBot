from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


def _sanitize_text(value: str) -> str:
    """Remove NUL and control characters except newline and tab, then trim."""
    cleaned = "".join(
        ch for ch in value if ch in ("\n", "\t") or (ord(ch) >= 32 and ord(ch) != 127)
    )
    return cleaned.strip()


class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        cleaned = _sanitize_text(value)
        if not cleaned:
            raise ValueError("History content must not be empty.")
        if len(cleaned) > 2000:
            raise ValueError("History content must be at most 2000 characters.")
        return cleaned


class ChatRequest(BaseModel):
    message: str
    history: list[HistoryItem] = Field(default_factory=list, max_length=10)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        cleaned = _sanitize_text(value)
        if not cleaned:
            raise ValueError("Message must not be empty.")
        return cleaned


class ToolUsage(BaseModel):
    name: str
    input: dict[str, Any]


class SourceRef(BaseModel):
    type: Literal["order", "product", "policy", "review"]
    id: str


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[ToolUsage]
    sources: list[SourceRef] = Field(default_factory=list)
