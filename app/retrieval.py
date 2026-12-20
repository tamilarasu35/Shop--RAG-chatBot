import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import BASE_DIR


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    title: str
    text: str
    audience: str
    trust_level: str
    lang: str = "en"


class Retriever:
    """In-memory TF-IDF retriever with audience filtering."""

    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        self._vectorizer = TfidfVectorizer(stop_words="english")
        corpus = [f"{c.title}\n{c.text}" for c in chunks]
        self._matrix = self._vectorizer.fit_transform(corpus) if corpus else None

    def search(
        self,
        query: str,
        audiences: Iterable[str],
        k: int = 3,
        min_score: float = 0.05,
    ) -> list[Chunk]:
        if not query.strip() or not self.chunks or self._matrix is None:
            return []

        allowed = set(audiences)
        if not allowed:
            return []

        sims = cosine_similarity(self._vectorizer.transform([query]), self._matrix)[0]
        ranked = sims.argsort()[::-1]

        hits: list[Chunk] = []
        for idx in ranked:
            if sims[idx] <= min_score:
                break
            chunk = self.chunks[idx]
            if chunk.audience in allowed:
                hits.append(chunk)
                if len(hits) >= k:
                    break
        return hits


def load_chunks(
    faq_path: Path | None = None,
    reviews_path: Path | None = None,
) -> list[Chunk]:
    """Load public FAQ chunks and untrusted user-generated review chunks."""
    chunks: list[Chunk] = []

    faq_file = faq_path or (BASE_DIR / "data" / "faq.md")
    faq_text = faq_file.read_text(encoding="utf-8")
    sections = faq_text.split("\n## ")
    for idx, section in enumerate(sections[1:], start=1):
        lines = [line.strip() for line in section.strip().splitlines() if line.strip()]
        if not lines:
            continue
        title = lines[0]
        body = "\n".join(lines[1:]) if len(lines) > 1 else ""
        chunks.append(
            Chunk(
                id=f"faq-{idx:03d}",
                source="faq.md",
                title=title,
                text=body,
                audience="public",
                trust_level="trusted",
                lang="en",
            )
        )

    reviews_file = reviews_path or (BASE_DIR / "data" / "reviews.json")
    reviews_data = json.loads(reviews_file.read_text(encoding="utf-8"))
    for review in reviews_data.get("reviews", []):
        chunks.append(
            Chunk(
                id=review["id"],
                source="reviews.json",
                title=review["product"],
                text=review["text"],
                audience="user_generated",
                trust_level="untrusted",
                lang=review.get("lang", "en"),
            )
        )

    return chunks


def build_default_retriever() -> Retriever:
    return Retriever(load_chunks())


retriever = build_default_retriever()
