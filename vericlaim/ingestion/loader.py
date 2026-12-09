"""Load a claim + its policy + attachment paths. Never raises: load problems become issues.

`claim, policy, files = load_case(id)` works (LoadResult unpacks to 3 values);
`result.check()` returns load issues + validate() issues for the orchestrator.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from vericlaim.config import SYNTHETIC_DIR
from vericlaim.ingestion.validate import ValidationIssue, issue, validate
from vericlaim.models import Claim, ErrorState, Policy

CLAIMS_FILE = SYNTHETIC_DIR / "claims.json"
POLICIES_FILE = SYNTHETIC_DIR / "policies.json"
FOLDER_CLAIM_FILE = "claim.json"


@dataclass
class LoadResult:
    claim: Claim | None
    policy: Policy | None
    files: list[Path]
    issues: list[ValidationIssue] = field(default_factory=list)
    claim_ref: str | None = None   # JSON pointer, e.g. "claims.json#/0"
    policy_ref: str | None = None  # e.g. "policies.json#/0"

    def __iter__(self):
        return iter((self.claim, self.policy, self.files))

    def check(self) -> list[ValidationIssue]:
        """Load issues + validation issues, without duplicates."""
        out, seen = [], set()
        for i in self.issues + validate(self.claim, self.policy, self.files):
            key = (i.code, i.field, i.path)
            if key not in seen:
                seen.add(key)
                out.append(i)
        return out


def _read_json(path: Path, issues: list[ValidationIssue]) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        issues.append(issue("source_missing", ErrorState.invalid_input, "input file not found", path=path))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        issues.append(issue("malformed_json", ErrorState.invalid_input, f"malformed JSON: {e}", path=path))
    except OSError as e:
        issues.append(issue("source_unreadable", ErrorState.invalid_input, f"cannot read file: {e}", path=path))
    return None


def _entries(data: Any, key: str) -> list[tuple[str, dict]]:
    """(JSON pointer, entry) pairs from a list, or from {key: [...]}."""
    prefix = ""
    if isinstance(data, dict):
        data, prefix = data.get(key, []), f"/{key}"
    if not isinstance(data, list):
        return []
    return [(f"{prefix}/{i}", e) for i, e in enumerate(data) if isinstance(e, dict)]


def _build(model: type[BaseModel], raw: dict, prefix: str, path: Path,
           issues: list[ValidationIssue]) -> Any:
    try:
        return model.model_validate(raw)
    except ValidationError as err:
        for e in err.errors():
            loc = ".".join(str(p) for p in e["loc"])
            name = f"{prefix}.{loc}" if prefix else loc
            code = ("missing_field" if e["type"] == "missing"
                    else "invalid_amount" if loc == "estimated_amount_eur" else "invalid_field")
            issues.append(issue(code, ErrorState.invalid_input, f"{name}: {e['msg']}", field=name, path=path))
        return None


def _attachment_paths(raw_attachments: Any) -> list[str]:
    if not isinstance(raw_attachments, list):
        return []
    out = []
    for a in raw_attachments:
        p = a.get("path") if isinstance(a, dict) else a
        if isinstance(p, str) and p.strip():
            out.append(p)
    return out


def _find_policy(policy_id: Any, policies_file: Path,
                 issues: list[ValidationIssue]) -> tuple[Policy | None, str | None]:
    if not policy_id:
        return None, None
    for ptr, raw in _entries(_read_json(policies_file, issues), "policies"):
        if raw.get("policy_id") == policy_id:
            return _build(Policy, raw, "policy", policies_file, issues), f"{policies_file.name}#{ptr}"
    return None, None  # validate() reports unknown_policy


def load_case(claim_id: str, claims_file: Path | str = CLAIMS_FILE,
              policies_file: Path | str = POLICIES_FILE) -> LoadResult:
    """Synthetic case: claim from claims.json, policy from policies.json,
    attachments resolved relative to the claims file."""
    claims_file, policies_file = Path(claims_file), Path(policies_file)
    issues: list[ValidationIssue] = []
    data = _read_json(claims_file, issues)
    if data is None:
        return LoadResult(None, None, [], issues)
    ptr, raw = next(((p, e) for p, e in _entries(data, "claims") if e.get("claim_id") == claim_id),
                    (None, None))
    if raw is None:
        issues.append(issue("claim_not_found", ErrorState.invalid_input,
                            f"claim '{claim_id}' not in claims file", field="claim_id", path=claims_file))
        return LoadResult(None, None, [], issues)
    base = claims_file.resolve().parent
    files = [(base / a).resolve() for a in _attachment_paths(raw.get("attachments"))]
    claim = _build(Claim, raw, "", claims_file, issues)
    policy, policy_ref = _find_policy(raw.get("policy_id"), policies_file, issues)
    return LoadResult(claim, policy, files, issues, f"{claims_file.name}#{ptr}", policy_ref)


def _drop_none(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def load_folder(path: Path | str, policies_file: Path | str = POLICIES_FILE) -> LoadResult:
    """Sample-claim layout: <folder>/claim.json + files next to it.
    Policy comes from the known policies; an inline policy is used only if complete."""
    folder = Path(path)
    if folder.is_file():
        folder = folder.parent
    folder = folder.resolve()
    claim_file = folder / FOLDER_CLAIM_FILE
    issues: list[ValidationIssue] = []
    raw = _read_json(claim_file, issues)
    if raw is None:
        return LoadResult(None, None, [], issues)
    if not isinstance(raw, dict):
        issues.append(issue("malformed_json", ErrorState.invalid_input, "claim.json is not an object",
                            path=claim_file))
        return LoadResult(None, None, [], issues)

    files: list[Path] = []
    for a in _attachment_paths(raw.get("attachments")):
        p = (folder / a).resolve()
        if p.is_relative_to(folder):
            files.append(p)
        else:  # uploads must not reach outside their folder
            issues.append(issue("unsafe_path", ErrorState.invalid_input,
                                "attachment path leaves the claim folder", path=a))

    inc = raw.get("incident") if isinstance(raw.get("incident"), dict) else {}
    pol = raw.get("policy") if isinstance(raw.get("policy"), dict) else {}
    mapped = _drop_none({
        "claim_id": raw.get("claim_id"),
        "policy_id": raw.get("policy_id") or pol.get("policy_id"),
        "incident": _drop_none({
            "date": inc.get("date"),
            "type": inc.get("type") or "",  # absent in this layout; validate() flags it as low_quality
            "description": inc.get("description"),
        }),
        "estimated_amount_eur": raw.get("estimated_amount_eur", inc.get("estimated_amount_eur")),
        "attachments": _attachment_paths(raw.get("attachments")),
        "reported_by": raw.get("reported_by"),
    })
    claim = _build(Claim, mapped, "", claim_file, issues)

    policy, policy_ref = _find_policy(mapped.get("policy_id"), Path(policies_file), issues)
    if policy is None and pol:
        inline = dict(pol)
        if isinstance(inline.get("coverage"), str):
            inline["coverage"] = [inline["coverage"]]
        try:
            policy, policy_ref = Policy.model_validate(inline), f"{FOLDER_CLAIM_FILE}#/policy"
        except ValidationError:
            policy = None  # incomplete inline policy -> validate() reports unknown_policy
    return LoadResult(claim, policy, files, issues, f"{FOLDER_CLAIM_FILE}#", policy_ref)
