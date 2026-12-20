from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("History content must not be empty.")
        if len(trimmed) > 2000:
            raise ValueError("History content must be at most 2000 characters.")
        return trimmed


class ChatRequest(BaseModel):
    message: str
    history: list[HistoryItem] = Field(default_factory=list, max_length=10)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Message must not be empty.")
        return trimmed


class ToolUsage(BaseModel):
    name: str
    input: dict[str, Any]


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[ToolUsage]
