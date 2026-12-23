import json
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import BASE_DIR

PRODUCTS_PATH = BASE_DIR / "data" / "products.json"
REQUIRED_FIELDS = (
    "id",
    "name",
    "category",
    "description",
    "price_inr",
    "sizes",
    "in_stock",
    "url",
)
PUBLIC_FIELDS = ("id", "name", "category", "price_inr", "sizes", "in_stock", "url")


class ProductCatalog:
    """In-memory TF-IDF product catalog loaded and validated at startup."""

    def __init__(self, products_path: Path | None = None) -> None:
        path = products_path or PRODUCTS_PATH
        raw = json.loads(path.read_text(encoding="utf-8"))
        products = raw.get("products")
        if not isinstance(products, list):
            raise TypeError(f"Invalid products file '{path}': missing 'products' list.")

        seen_ids: set[str] = set()
        validated: list[dict[str, Any]] = []
        for idx, product in enumerate(products):
            if not isinstance(product, dict):
                raise TypeError(f"Product at index {idx} must be an object.")
            for field in REQUIRED_FIELDS:
                if field not in product:
                    raise ValueError(
                        f"Product '{product.get('id', idx)}' missing required field '{field}'."
                    )
            pid = product["id"]
            if pid in seen_ids:
                raise ValueError(f"Duplicate product id '{pid}' in '{path}'.")
            seen_ids.add(pid)

            sizes = product["sizes"]
            in_stock = product["in_stock"]
            if not isinstance(sizes, list) or not isinstance(in_stock, dict):
                raise TypeError(f"Product '{pid}' has invalid sizes or in_stock structure.")
            if set(in_stock.keys()) != set(sizes):
                raise ValueError(
                    f"Product '{pid}' in_stock keys {sorted(in_stock.keys())} "
                    f"do not match sizes {sorted(sizes)}."
                )
            validated.append(product)

        self._products = validated
        self._by_id = {p["id"]: p for p in validated}
        self._vectorizer = TfidfVectorizer(stop_words="english")
        corpus = [f"{p['name']} {p['category']} {p['description']}" for p in validated]
        self._matrix = self._vectorizer.fit_transform(corpus) if corpus else None

    def get_url(self, product_id: str) -> str | None:
        product = self._by_id.get(product_id)
        return product["url"] if product else None

    def get_public(self, product_id: str) -> dict[str, Any] | None:
        product = self._by_id.get(product_id)
        if not product:
            return None
        return {field: product[field] for field in PUBLIC_FIELDS}

    def list_all(self, category: str | None = None) -> list[dict[str, Any]]:
        cat_filter = category.strip().lower() if category else None
        results: list[dict[str, Any]] = []
        for product in self._products:
            if cat_filter and product["category"].lower() != cat_filter:
                continue
            results.append({field: product[field] for field in PUBLIC_FIELDS})
        return results

    def search(
        self,
        query: str,
        category: str | None = None,
        limit: int = 5,
        min_score: float = 0.05,
    ) -> list[dict[str, Any]]:
        if not query.strip() or not self._products or self._matrix is None:
            return []

        sims = cosine_similarity(self._vectorizer.transform([query]), self._matrix)[0]
        ranked = sims.argsort()[::-1]
        cat_filter = category.strip().lower() if category else None

        hits: list[dict[str, Any]] = []
        for idx in ranked:
            if sims[idx] <= min_score:
                break
            product = self._products[idx]
            if cat_filter and product["category"].lower() != cat_filter:
                continue
            hits.append({field: product[field] for field in PUBLIC_FIELDS})
            if len(hits) >= limit:
                break
        return hits


catalog = ProductCatalog()


def search_products(
    query: str,
    category: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    return catalog.search(query=query, category=category, limit=limit)
