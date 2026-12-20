import json
import logging

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import BASE_DIR
from app.errors import ToolInputError
from app.orders import list_orders

logger = logging.getLogger("shopdemo.tools")

# Phase 2: retrieval stays here until Phase 3 (retrieval.py) extracts it.
_CHUNKS = [
    p.strip()
    for p in (BASE_DIR / "data" / "faq.md").read_text(encoding="utf-8").split("\n## ")
    if p.strip()
]
_vectorizer = TfidfVectorizer(stop_words="english")
_CHUNK_VECS = _vectorizer.fit_transform(_CHUNKS)

TOOLS = [
    {
        "name": "search_site_content",
        "description": (
            "Search the store's help center: returns, refunds, shipping, cancellations, support. "
            "Use for general policy questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to search for"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_my_orders",
        "description": (
            "Get the current customer's own orders, optionally within a date range. "
            "Use for any question about the customer's orders."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "since": {"type": "string", "description": "Start date, YYYY-MM-DD"},
                "until": {"type": "string", "description": "End date, YYYY-MM-DD"},
            },
        },
    },
]


def search_site_content(query: str, k: int = 3) -> str:
    sims = cosine_similarity(_vectorizer.transform([query]), _CHUNK_VECS)[0]
    top = sims.argsort()[::-1][:k]
    hits = [CHUNKS_ITEM for CHUNKS_ITEM in (_CHUNKS[i] for i in top if sims[i] > 0.05)]
    return "\n\n".join(hits) or "No relevant content found."


def run_tool(name: str, args: dict, customer_id: str) -> str:
    if name == "search_site_content":
        return search_site_content(args["query"])
    if name == "get_my_orders":
        if "customer_id" in args or "user_id" in args:
            logger.warning("Ignored model-supplied identity field in get_my_orders")
        try:
            orders = list_orders(
                customer_id=customer_id,
                since=args.get("since"),
                until=args.get("until"),
            )
        except ToolInputError as exc:
            return f"Tool error: {exc}"
        return json.dumps(orders)
    return "Unknown tool."
