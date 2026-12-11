"""Optional LiteLLM completion with validated JSON responses."""
import json
from time import perf_counter
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from vericlaim import config

ModelT = TypeVar("ModelT", bound=BaseModel)


def complete_json(prompt: str, schema: type[ModelT]) -> tuple[ModelT | None, dict[str, int]]:
    usage = {"calls": 0, "tokens": 0, "ms": 0}
    if not config.LLM_MODEL:
        return None, usage

    from litellm import completion

    start = perf_counter()
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    messages = [
        {"role": "system", "content": f"Return only JSON matching this schema:\n{schema_json}"},
        {"role": "user", "content": prompt},
    ]
    result = None
    for _ in range(2):
        usage["calls"] += 1
        try:
            response = completion(
                model=config.LLM_MODEL,
                messages=messages,
                api_base=config.LLM_API_BASE or None,  # empty for online providers
                timeout=config.LLM_TIMEOUT_S,
                response_format={"type": "json_object"},
                num_retries=0,
            )
        except Exception:
            break

        provider_usage = getattr(response, "usage", None)
        usage["tokens"] += getattr(provider_usage, "total_tokens", 0) or 0
        content = response.choices[0].message.content if response.choices else None
        try:
            result = schema.model_validate_json(content)
        except ValidationError:
            continue
        break

    usage["ms"] = int((perf_counter() - start) * 1000)
    return result, usage
