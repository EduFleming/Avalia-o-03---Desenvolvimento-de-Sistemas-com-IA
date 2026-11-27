"""Recomendação híbrida: TF-IDF/cosseno para conteúdo e popularidade do catálogo."""

import math
import re
import unicodedata
from collections import Counter
from typing import Any


TOKEN_PATTERN = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return TOKEN_PATTERN.findall(without_accents)


def _vectorize_documents(documents: list[str]) -> list[dict[str, float]]:
    tokenized = [tokenize(document) for document in documents]
    document_frequency: Counter[str] = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))

    total = max(len(documents), 1)
    vectors = []
    for tokens in tokenized:
        counts = Counter(tokens)
        vector = {
            token: (1 + math.log(count)) * (math.log((1 + total) / (1 + document_frequency[token])) + 1)
            for token, count in counts.items()
        }
        norm = math.sqrt(sum(value * value for value in vector.values()))
        vectors.append({key: value / norm for key, value in vector.items()} if norm else {})
    return vectors


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if len(left) > len(right):
        left, right = right, left
    return sum(value * right.get(token, 0.0) for token, value in left.items())


def recommend(
    items: list[dict[str, Any]],
    ratings: list[dict[str, Any]],
    preferences: list[str],
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Ordena itens ainda não avaliados conforme perfil de conteúdo e popularidade."""
    if not items or limit <= 0:
        return []

    item_ids = [item["id"] for item in items]
    item_by_id = {item["id"]: item for item in items}
    documents = [
        " ".join([item["title"], *item["genres"], item["description"]]) for item in items
    ]
    preference_document = " ".join(preferences)
    if preference_document:
        documents.append(preference_document)
    vectors = _vectorize_documents(documents)
    item_vectors = vectors[: len(items)]

    by_id = {rating["item_id"]: float(rating["rating"]) for rating in ratings}
    rated_ids = set(by_id)
    profile: dict[str, float] = {}
    total_weight = 0.0
    for item_id, rating in by_id.items():
        if item_id not in item_by_id:
            continue
        weight = rating - 3.0
        total_weight += abs(weight)
        for token, value in item_vectors[item_ids.index(item_id)].items():
            profile[token] = profile.get(token, 0.0) + weight * value

    if preference_document:
        for token, value in vectors[-1].items():
            profile[token] = profile.get(token, 0.0) + 1.5 * value
        total_weight += 1.5

    profile_norm = math.sqrt(sum(value * value for value in profile.values()))
    if profile_norm:
        profile = {token: value / profile_norm for token, value in profile.items()}

    popularity_values = [float(item["popularity"]) for item in items]
    min_popularity, max_popularity = min(popularity_values), max(popularity_values)
    popularity_range = max_popularity - min_popularity
    ranked = []
    for index, item in enumerate(items):
        if item["id"] in rated_ids:
            continue
        similarity = _cosine(profile, item_vectors[index]) if profile else 0.0
        # O cosseno pode ser negativo quando avaliações baixas subtraem termos do perfil.
        content_score = max(0.0, min(1.0, similarity))
        popularity_score = (
            (float(item["popularity"]) - min_popularity) / popularity_range
            if popularity_range
            else 0.5
        )
        quality_score = float(item["average_rating"]) / 5.0
        score = 0.75 * content_score + 0.15 * quality_score + 0.10 * popularity_score
        reason = (
            "Combina com os gêneros e temas do seu perfil."
            if content_score > 0.05
            else "Selecionado entre os filmes mais bem avaliados e populares do catálogo."
        )
        ranked.append(
            {
                "item": item,
                "score": round(max(0.0, min(1.0, score)), 4),
                "reason": reason,
            }
        )
    ranked.sort(key=lambda result: (-result["score"], result["item"]["title"].casefold()))
    return ranked[:limit]
