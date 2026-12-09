import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import BaseModel

from vericlaim import config, llm
from vericlaim.contract.clauses import Clause, load_clauses
from vericlaim.contract.retriever import retrieve


def test_load_synthetic_policy():
    clauses = load_clauses()
    assert list(clauses) == ["C-01", "C-02", "C-03", "C-04", "C-05"]
    assert clauses["C-02"] == Clause(
        id="C-02",
        title="Mechanical failure",
        text="Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
    )


@pytest.mark.parametrize(("query", "clause_id", "rank"), [
    ("mechanical failure engine", "C-02", 1),
    ("missing evidence", "C-03", 3),
    ("contradiction date amount", "C-04", 3),
    ("deductible", "C-05", 3),
])
def test_retrieve_relevant_clauses(query, clause_id, rank):
    results = retrieve(query)
    assert len(results) == 3
    assert clause_id in [clause.id for clause in results[:rank]]


def test_retrieve_preserves_french_accents(tmp_path, monkeypatch):
    policy = tmp_path / "policy.md"
    policy.write_text(
        "## Clause C-01 - Cote\n\nUne estimation.\n\n"
        "## Clause C-02 - Côte\n\nUn relief.\n\n"
        "## Clause C-03 - Franchise\n\nUn montant.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(config, "CONTRACT_FILE", policy)
    assert [clause.id for clause in retrieve("CO\u0302TE!", k=1)] == ["C-02"]


def test_retrieve_ties_and_empty_inputs(tmp_path, monkeypatch):
    assert [clause.id for clause in retrieve("inapplicable", k=2)] == ["C-01", "C-02"]
    assert retrieve("  ") == []
    assert retrieve("deductible", k=0) == []
    policy = tmp_path / "empty.md"
    policy.write_text("# Policy without clauses\n", encoding="utf-8")
    monkeypatch.setattr(config, "CONTRACT_FILE", policy)
    assert retrieve("deductible") == []


class CompletionResult(BaseModel):
    amount: int


def response(content, tokens):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(total_tokens=tokens),
    )


@pytest.fixture
def completion(monkeypatch):
    completion = Mock()
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setattr(config, "LLM_MODEL", "ollama/test")
    monkeypatch.setattr(config, "LLM_API_BASE", "http://localhost:11435")
    monkeypatch.setattr(config, "LLM_TIMEOUT_S", 2.5)
    return completion


def test_llm_disabled_without_importing_provider(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "")
    monkeypatch.setitem(sys.modules, "litellm", None)
    assert llm.complete_json("Extract the amount", CompletionResult) == (
        None, {"calls": 0, "tokens": 0, "ms": 0},
    )


def test_llm_returns_validated_model(completion, monkeypatch):
    completion.return_value = response('{"amount": 150}', 11)
    monkeypatch.setattr(llm, "perf_counter", Mock(side_effect=[8.0, 8.125]))
    prompt = "Extract the amount"
    result, usage = llm.complete_json(prompt, CompletionResult)
    assert result == CompletionResult(amount=150)
    assert usage == {"calls": 1, "tokens": 11, "ms": 125}
    completion.assert_called_once()
    options = completion.call_args.kwargs
    assert options["model"] == "ollama/test"
    assert options["api_base"] == "http://localhost:11435"
    assert options["timeout"] == 2.5
    assert options["response_format"] == {"type": "json_object"}
    assert options["num_retries"] == 0
    assert '"amount"' in options["messages"][0]["content"]
    assert options["messages"][1] == {"role": "user", "content": prompt}


@pytest.mark.parametrize("invalid", ["not JSON", '{"wrong_field": 150}'])
def test_llm_retries_invalid_response(completion, invalid):
    completion.side_effect = [response(invalid, 7), response('{"amount": 150}', 11)]
    result, usage = llm.complete_json("Extract the amount", CompletionResult)
    assert result == CompletionResult(amount=150)
    assert usage["calls"] == completion.call_count == 2
    assert usage["tokens"] == 18


def test_llm_stops_after_failed_retry(completion):
    completion.side_effect = [response("not JSON", 7), response("{}", 11)]
    result, usage = llm.complete_json("Extract the amount", CompletionResult)
    assert result is None
    assert usage["calls"] == completion.call_count == 2
    assert usage["tokens"] == 18


def test_llm_provider_unavailable(completion):
    completion.side_effect = TimeoutError
    result, usage = llm.complete_json("Extract the amount", CompletionResult)
    assert result is None
    assert usage["calls"] == completion.call_count == 1
    assert usage["tokens"] == 0
