from typing import Any

from fastapi import APIRouter, Depends, Query

from app.errors import AppError, ErrorCode, ToolInputError
from app.identity import get_current_user_id
from app.orders import list_orders
from app.products import catalog, search_products

router = APIRouter(prefix="/api", tags=["store"])


@router.get("/products")
def api_list_products(
    q: str = Query(default=""),
    category: str | None = Query(default=None),
) -> dict[str, list[dict[str, Any]]]:
    query = q.strip()
    if not query:
        return {"products": catalog.list_all(category=category)}
    return {"products": search_products(query=query, category=category)}


@router.get("/products/{product_id}")
def api_get_product(product_id: str) -> dict[str, Any]:
    product = catalog.get_public(product_id)
    if product is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Product not found.")
    return product


@router.get("/me/orders")
def api_list_my_orders(
    since: str | None = Query(default=None),
    until: str | None = Query(default=None),
    user_id: str = Depends(get_current_user_id),
) -> dict[str, list[dict[str, Any]]]:
    try:
        orders = list_orders(customer_id=user_id, since=since, until=until)
    except ToolInputError as exc:
        raise AppError(400, ErrorCode.INVALID_REQUEST, str(exc)) from exc
    return {"orders": orders}


@router.get("/me/orders/{order_id}")
def api_get_my_order(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict[str, Any]:
    orders = list_orders(customer_id=user_id)
    for order in orders:
        if order["id"] == order_id:
            return order
    raise AppError(404, ErrorCode.NOT_FOUND, "Order not found.")
