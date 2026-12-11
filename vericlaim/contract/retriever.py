"""Rank policy clauses by their relevance to a query."""
import re
import unicodedata
from collections.abc import Mapping

from rank_bm25 import BM25Okapi

from vericlaim.contract.clauses import Clause, load_clauses


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text.casefold()))


def retrieve(
    query: str, k: int = 3, *, policy: Mapping[str, Clause] | None = None,
    positive_only: bool = False,
) -> list[Clause]:
    tokens = _tokenize(query)
    if not tokens or k <= 0:
        return []

    clauses = list((load_clauses() if policy is None else policy).values())
    if not clauses:
        return []

    corpus = [_tokenize(f"{clause.title} {clause.text}") for clause in clauses]
    scores = BM25Okapi(corpus).get_scores(tokens)
    ranked = sorted(
        ((score, clause) for score, clause in zip(scores, clauses) if not positive_only or score > 0),
        key=lambda pair: pair[0], reverse=True,
    )
    return [clause for _, clause in ranked[:k]]
