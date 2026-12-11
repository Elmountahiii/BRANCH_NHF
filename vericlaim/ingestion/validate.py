"""Input validation + attachment classification. Never raises: problems become issues."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel

from vericlaim import config
from vericlaim.models import Claim, ErrorState, Policy

if TYPE_CHECKING:
    from pymupdf import Page

ALLOWED_EXTENSIONS = {".json", ".pdf", ".txt", ".png", ".jpg", ".jpeg", ".svg"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".svg"}
DOCUMENT_EXTENSIONS = {".txt", ".pdf"}

# Cheap content check: an estimate names itself as a quote/repair doc AND carries an amount.
_DOC_MARKERS = ("devis", "estimate", "quote", "reparation", "repair", "facture", "invoice")
_AMOUNT_MARKERS = ("montant", "total", "amount", "eur", "€")
_SNIFF_BYTES = 8192

AttachmentKind = Literal["image", "estimate", "unknown"]


class ValidationIssue(BaseModel):
    code: str  # malformed_json, missing_field, invalid_amount, unknown_policy, missing_file, ...
    state: ErrorState
    message: str
    field: str | None = None
    path: str | None = None


def issue(code: str, state: ErrorState, message: str, field: str | None = None,
          path: Path | str | None = None) -> ValidationIssue:
    return ValidationIssue(code=code, state=state, message=message, field=field,
                           path=str(path) if path is not None else None)


def needs_ocr(page: Page, text: str) -> bool:
    """A page with little text and an embedded image is a scan candidate."""
    return len(text.strip()) < config.OCR_MIN_PAGE_CHARS and bool(page.get_image_info())


def _looks_like_estimate(text: str) -> bool:
    t = text.lower()
    return any(m in t for m in _DOC_MARKERS) and any(m in t for m in _AMOUNT_MARKERS)


def _pdf_candidate(path: Path) -> bool:
    import pymupdf

    try:
        with pymupdf.open(path) as doc:
            if not doc.is_pdf:
                return False
            text = []
            for page in doc:
                layer = page.get_text()
                if needs_ocr(page, layer):
                    return True  # The document agent checks the OCR text before accepting any fields.
                text.append(layer)
            return _looks_like_estimate("\n".join(text))
    except (OSError, RuntimeError, ValueError):  # unreadable, corrupt or encrypted document
        return False


def classify_attachment(path: Path | str) -> AttachmentKind:
    p = Path(path)
    ext = p.suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext not in DOCUMENT_EXTENSIONS:
        return "unknown"
    if ext == ".pdf":
        return "estimate" if _pdf_candidate(p) else "unknown"
    try:
        with p.open("rb") as fh:
            text = fh.read(_SNIFF_BYTES).decode("utf-8", errors="ignore")
    except OSError:
        return "unknown"
    return "estimate" if _looks_like_estimate(text) else "unknown"


def validate_file(path: Path) -> list[ValidationIssue]:
    ext = path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return [issue("unsupported_type", ErrorState.invalid_input,
                      f"unsupported attachment type '{ext or '(none)'}'", path=path)]
    if not path.is_file():
        return [issue("missing_file", ErrorState.invalid_input, "attachment not found", path=path)]
    try:
        size = path.stat().st_size
    except OSError:
        return [issue("unreadable_file", ErrorState.low_quality, "attachment unreadable", path=path)]
    if size == 0:
        return [issue("empty_file", ErrorState.low_quality, "attachment is empty", path=path)]
    if ext in DOCUMENT_EXTENSIONS and classify_attachment(path) == "unknown":
        return [issue("unrecognized_document", ErrorState.low_quality,
                      "document does not look like a repair estimate", path=path)]
    return []


def validate(claim: Claim | None, policy: Policy | None, files: list[Path]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if claim is None:
        issues.append(issue("claim_unavailable", ErrorState.invalid_input, "claim could not be loaded"))
    else:
        for field, value in (("claim_id", claim.claim_id), ("policy_id", claim.policy_id),
                             ("incident.description", claim.incident.description)):
            if not str(value).strip():
                issues.append(issue("missing_field", ErrorState.invalid_input,
                                    f"required field '{field}' is empty", field=field))
        if not claim.incident.type.strip():  # recoverable: the form agent can extract it from the description
            issues.append(issue("missing_field", ErrorState.low_quality,
                                "incident type not provided", field="incident.type"))
        if not claim.estimated_amount_eur > 0:
            issues.append(issue("invalid_amount", ErrorState.invalid_input,
                                "estimated_amount_eur must be > 0", field="estimated_amount_eur"))
        if policy is None:
            issues.append(issue("unknown_policy", ErrorState.invalid_input,
                                f"policy '{claim.policy_id}' not found in known policies", field="policy_id"))
        elif policy.policy_id != claim.policy_id:
            issues.append(issue("policy_mismatch", ErrorState.invalid_input,
                                f"claim references '{claim.policy_id}', policy is '{policy.policy_id}'",
                                field="policy_id"))
    for f in files:
        issues.extend(validate_file(Path(f)))
    return issues
