import datetime
import json
from pathlib import Path

from anthropic import Anthropic
from fastapi import FastAPI, Header
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE = Path(__file__).parent
MODEL = "claude-haiku-5-5"
client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
app = FastAPI()

# ---------- 1. RAG: index the site content ----------
# Each "## " section of the FAQ becomes one chunk.
CHUNKS = [p.strip() for p in (BASE / "data" / "faq.md").read_text().split("\n## ") if p.strip()]
vectorizer = TfidfVectorizer(stop_words="english")
CHUNK_VECS = vectorizer.fit_transform(CHUNKS)


def search_site_content(query: str, k: int = 3) -> str:
    sims = cosine_similarity(vectorizer.transform([query]), CHUNK_VECS)[0]
    top = sims.argsort()[::-1][:k]
    hits = [CHUNKS[i] for i in top if sims[i] > 0.05]
    return "\n\n".join(hits) or "No relevant content found."


# ---------- 2. Personal data: orders, scoped to the logged-in user ----------
ORDERS = json.loads((BASE / "data" / "orders.json").read_text())


def get_my_orders(user_id: str, since: str | None = None, until: str | None = None) -> list:
    # Stand-in for the real order API. user_id comes from the session, never from the model.
    result = []
    for o in ORDERS.get(user_id, []):
        if since and o["placed_on"] < since:
            continue
        if until and o["placed_on"] > until:
            continue
        result.append(o)
    return result


TOOLS = [
    {
        "name": "search_site_content",
        "description": "Search the store's help center: returns, refunds, shipping, cancellations, support. Use for general policy questions.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to search for"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_my_orders",
        "description": "Get the current customer's own orders, optionally within a date range. Use for any question about the customer's orders.",
        "input_schema": {
            "type": "object",
            "properties": {
                "since": {"type": "string", "description": "Start date, YYYY-MM-DD"},
                "until": {"type": "string", "description": "End date, YYYY-MM-DD"},
            },
        },
    },
]


def run_tool(name: str, args: dict, user_id: str) -> str:
    if name == "search_site_content":
        return search_site_content(args["query"])
    if name == "get_my_orders":
        # user_id is passed by the server, so the model cannot ask for another customer's data.
        return json.dumps(get_my_orders(user_id, args.get("since"), args.get("until")))
    return "Unknown tool."


# ---------- 3. Chat endpoint: tool-use loop ----------
class ChatIn(BaseModel):
    message: str
    history: list = []  # earlier text turns: [{"role": "user"|"assistant", "content": "..."}]


@app.post("/chat")
def chat(body: ChatIn, x_user_id: str = Header(...)):
    # Demo auth: the widget sends a fixed id. In production, derive this from the
    # logged-in session or JWT on your server.
    today = datetime.date.today().isoformat()
    system = (
        f"You are the support assistant for ShopDemo. Today is {today}. "
        "Use search_site_content for policy questions and get_my_orders for questions about "
        "the customer's orders. Answer only from tool results. If the answer is not there, say "
        "you don't know and suggest emailing help@shopdemo.example. Be brief and friendly."
    )
    messages = body.history + [{"role": "user", "content": body.message}]
    tools_used = []  # logged for evaluation and auditing

    for _ in range(5):  # cap the loop so it cannot run forever
        resp = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=system,
            tools=TOOLS,
            messages=messages,
        )
        if resp.stop_reason != "tool_use":
            text = "".join(b.text for b in resp.content if b.type == "text")
            return {"reply": text, "tools_used": tools_used}

        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if block.type == "tool_use":
                tools_used.append({"name": block.name, "input": block.input})
                output = run_tool(block.name, block.input, x_user_id)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": results})

    return {"reply": "Sorry, I couldn't finish that. Please try again.", "tools_used": tools_used}


# Serve the chat widget at /
app.mount("/", StaticFiles(directory=BASE / "static", html=True), name="static")
