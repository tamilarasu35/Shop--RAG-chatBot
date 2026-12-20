import json

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import BASE_DIR

# Phase 1: prototype retrieval and order lookup live here as stubs until
# Phases 2 (orders.py) and 3 (retrieval.py) extract them into dedicated modules.
_CHUNKS = [
    p.strip()
    for p in (BASE_DIR / "data" / "faq.md").read_text(encoding="utf-8").split("\n## ")
    if p.strip()
]
_vectorizer = TfidfVectorizer(stop_words="english")
_CHUNK_VECS = _vectorizer.fit_transform(_CHUNKS)

_ORDERS = json.loads((BASE_DIR / "data" / "orders.json").read_text(encoding="utf-8"))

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
    hits = [_CHUNKS[i] for i in top if sims[i] > 0.05]
    return "\n\n".join(hits) or "No relevant content found."


def get_my_orders(user_id: str, since: str | None = None, until: str | None = None) -> list:
    result = []
    for order in _ORDERS.get(user_id, []):
        if since and order["placed_on"] < since:
            continue
        if until and order["placed_on"] > until:
            continue
        result.append(order)
    return result


def run_tool(name: str, args: dict, user_id: str) -> str:
    if name == "search_site_content":
        return search_site_content(args["query"])
    if name == "get_my_orders":
        return json.dumps(get_my_orders(user_id, args.get("since"), args.get("until")))
    return "Unknown tool."
