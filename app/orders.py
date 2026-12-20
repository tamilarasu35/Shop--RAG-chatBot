import datetime
import json
import logging
import re
from pathlib import Path
from typing import Any

from app.config import BASE_DIR
from app.errors import ToolInputError

logger = logging.getLogger("shopdemo.orders")

ORDERS_PATH = BASE_DIR / "data" / "orders.json"
ALLOWED_FIELDS = ("id", "placed_on", "status", "items", "total_inr")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _validate_date(value: str, label: str) -> str:
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value):
        raise ToolInputError(f"Invalid '{label}' date '{value}'. Expected YYYY-MM-DD.")
    try:
        datetime.date.fromisoformat(value)
    except ValueError as exc:
        raise ToolInputError(f"Invalid '{label}' date '{value}'. Expected YYYY-MM-DD.") from exc
    return value


def list_orders(
    customer_id: str,
    since: str | None = None,
    until: str | None = None,
    orders_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Return orders belonging only to customer_id within the optional date range."""
    if since is not None:
        _validate_date(since, "since")
    if until is not None:
        _validate_date(until, "until")
    if since is not None and until is not None and since > until:
        raise ToolInputError("'since' date must not be after 'until' date.")

    path = orders_path or ORDERS_PATH
    all_orders = json.loads(path.read_text(encoding="utf-8"))
    customer_orders = all_orders.get(customer_id, [])

    results: list[dict[str, Any]] = []
    for record in customer_orders:
        if record.get("customer_id") != customer_id:
            logger.warning(
                "Dropped order record with mismatched owner: order_id=%s", record.get("id")
            )
            continue
        placed_on = record.get("placed_on", "")
        if since and placed_on < since:
            continue
        if until and placed_on > until:
            continue
        results.append({field: record[field] for field in ALLOWED_FIELDS if field in record})

    return results
