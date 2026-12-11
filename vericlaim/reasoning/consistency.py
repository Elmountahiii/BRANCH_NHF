"""Deterministic checks on the claim's evidence."""
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from vericlaim import config
from vericlaim.models import IMAGE_EVIDENCE_PREFIX, ConsistencyBlock, Evidence, EvidenceStore
from vericlaim.reasoning.sides import sides_conflict
from vericlaim.store import ESTIMATE_IDS

_DESCRIPTION = "ev-form-description"
_ESTIMATE_AMOUNT = "ev-pdf-estimate-amount"
_ZONE = re.compile(r"(avant|arri[eè]re|lat[eé]ral|moteur)(?: (gauche|droite?))?")
_DAMAGE_SEVERITIES = ("minor", "moderate", "severe")
Zone = tuple[str, str | None]
SIDE_CONFLICT = "The description and the repair estimate name different sides of the vehicle"
ESTIMATE_CONFLICT = "Les devis joints indiquent des valeurs différentes."


@dataclass(frozen=True)
class Check:
    code: str
    passed: bool
    evidence_ids: list[str]
    text: str


def _attribute(store: EvidenceStore, evidence_id: str, key: str) -> object:
    record = store.get(evidence_id)
    return record.attributes.get(key) if record is not None else None


def _date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _amount(value: object) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    amount = Decimal(value) if isinstance(value, int) else Decimal(str(value))
    return amount if amount.is_finite() and amount > 0 else None


def _zone(value: object) -> Zone | None:
    if not isinstance(value, str):
        return None
    match = _ZONE.fullmatch(" ".join(value.casefold().split()))
    if match is None:
        return None
    area, side = match.groups()
    return area.replace("è", "e").replace("é", "e"), "droite" if side == "droit" else side


def _zones_agree(declared: Zone, observed: Zone) -> bool:
    area, side = declared
    other_area, other_side = observed
    if side and other_side and side != other_side:
        return False
    if area == other_area:
        return True
    return (
        area == "lateral" and other_area in ("avant", "arriere") and other_side is not None
        or other_area == "lateral" and area in ("avant", "arriere") and side is not None
    )


def _presence(code: str, name: str, evidence_ids: list[str]) -> Check:
    text = f"{name} is present" if evidence_ids else f"Missing or unreadable {name}"
    return Check(code, bool(evidence_ids), evidence_ids, text)


def _date_checks(store: EvidenceStore) -> list[Check]:
    incident_id = "ev-form-incident-date"
    policy_id = "ev-policy-period"
    estimate_id = "ev-pdf-estimate-date"
    incident = _date(_attribute(store, incident_id, "incident_date"))
    if incident is None:
        return []

    checks = []
    start = _date(_attribute(store, policy_id, "effective_from"))
    end = _date(_attribute(store, policy_id, "effective_to"))
    if start is not None and end is not None and start <= end:
        checks.append(Check(
            "incident_outside_policy_period", start <= incident <= end, [incident_id, policy_id],
            f"Incident dated {incident} and policy period from {start} to {end}",
        ))
    estimate = _date(_attribute(store, estimate_id, "estimate_date"))
    if estimate is not None:
        checks.append(Check(
            "estimate_before_incident", estimate >= incident, [estimate_id, incident_id],
            f"Estimate dated {estimate} and incident dated {incident}",
        ))
    return checks


def _damage_checks(store: EvidenceStore, images: list[Evidence]) -> list[Check]:
    checks = []
    declared_zone = _zone(_attribute(store, _DESCRIPTION, "zone"))
    declared_severity = _attribute(store, _DESCRIPTION, "severity")
    relevant_images = images
    if declared_zone is not None:
        known_zones = [
            (image, zone) for image in images
            if (zone := _zone(image.attributes.get("zone"))) is not None
        ]
        relevant_images = [image for image, zone in known_zones if _zones_agree(declared_zone, zone)]
        matching_ids = [image.evidence_id for image in relevant_images]
        differing_ids = [] if matching_ids else [image.evidence_id for image, _ in known_zones]

        estimate_id = "ev-pdf-estimate-zone"
        estimate_zone = _zone(_attribute(store, estimate_id, "zone"))
        if estimate_zone is not None:
            if _zones_agree(declared_zone, estimate_zone):
                matching_ids.append(estimate_id)
            else:
                differing_ids.append(estimate_id)
        if matching_ids or differing_ids:
            checks.append(Check(
                "zone_mismatch", not differing_ids, [_DESCRIPTION, *(differing_ids or matching_ids)],
                "The declared zone differs from the cited evidence" if differing_ids
                else "The declared zone agrees with the cited evidence",
            ))

        same_zone = [image for image, zone in known_zones if declared_zone == zone]
        if same_zone and declared_severity != "none":
            no_damage = [image for image in same_zone if image.attributes["damage_detected"] is False]
            checks.append(Check(
                "damage_not_visible", not no_damage,
                [_DESCRIPTION, *(image.evidence_id for image in (no_damage or same_zone))],
                "A photo of the declared zone shows no visible damage" if no_damage
                else "Damage is visible in the declared zone",
            ))

    if declared_severity in ("none", *_DAMAGE_SEVERITIES):
        observed = [
            (image.evidence_id, severity) for image in relevant_images
            if image.attributes["damage_detected"] is True
            and (severity := image.attributes.get("severity")) in _DAMAGE_SEVERITIES
        ]
        if observed:
            differing = [evidence_id for evidence_id, severity in observed if severity != declared_severity]
            checks.append(Check(
                "severity_mismatch", not differing,
                [_DESCRIPTION, *(differing or [evidence_id for evidence_id, _ in observed])],
                f"The cited photos disagree with the declared severity ({declared_severity})" if differing
                else f"The cited photos agree with the declared severity ({declared_severity})",
            ))
    return checks


def audit(store: EvidenceStore) -> tuple[ConsistencyBlock, list[Check]]:
    """Return the consistency status and the evidence used for each check."""
    description = _attribute(store, _DESCRIPTION, "text")
    has_description = isinstance(description, str) and bool(description.strip())
    images = [
        evidence for evidence in store.evidences
        if evidence.source_type == "image" and evidence.evidence_id.startswith(IMAGE_EVIDENCE_PREFIX)
        and isinstance(evidence.attributes.get("damage_detected"), bool)
    ]
    estimate = _amount(_attribute(store, _ESTIMATE_AMOUNT, "amount_eur"))
    conflicts = [eid for eid in ESTIMATE_IDS if _attribute(store, eid, "estimate_conflict") is True]
    has_estimate = estimate is not None or _ESTIMATE_AMOUNT in conflicts
    required = [
        _presence("missing_description", "incident description", [_DESCRIPTION] if has_description else []),
        _presence("missing_image", "damage image", [image.evidence_id for image in images]),
        _presence("missing_estimate", "repair estimate", [_ESTIMATE_AMOUNT] if has_estimate else []),
    ]
    comparisons = _date_checks(store)
    if conflicts:
        comparisons.append(Check("conflicting_estimates", False, conflicts, ESTIMATE_CONFLICT))
    declared_id = "ev-form-declared-amount"
    declared = _amount(_attribute(store, declared_id, "amount_eur"))
    if declared is not None and estimate is not None:
        ratio = abs(declared - estimate) / estimate
        comparisons.append(Check(
            "amount_mismatch", ratio <= Decimal(str(config.AMOUNT_MISMATCH_RATIO)),
            [declared_id, _ESTIMATE_AMOUNT], f"Declared amount {declared} EUR vs repair estimate {estimate} EUR",
        ))
    if has_description:
        comparisons.extend(_damage_checks(store, images))
        estimate_id = "ev-pdf-estimate-zone"
        written = _attribute(store, estimate_id, "text") or _attribute(store, estimate_id, "zone")
        if sides_conflict(description, written):
            comparisons.append(Check("side_conflict", False, [_DESCRIPTION, estimate_id], SIDE_CONFLICT))

    missing = [check.text for check in required if not check.passed]
    contradictions = [check.text for check in comparisons if not check.passed]
    if missing:
        status = "ambiguous"
    elif contradictions:
        status = "inconsistent"
    else:
        status = "consistent"
    return ConsistencyBlock(status=status, issues=missing + contradictions), required + comparisons
