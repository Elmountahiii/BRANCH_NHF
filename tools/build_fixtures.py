"""Builds the golden EvidenceStores for the 4 official cases.

These are the ground truth Dev A's pipeline must reproduce and the input Dev B
develops against. Form/policy facts come straight from the dataset files;
document and image facts are read by hand from repair-estimate.txt and the SVGs.
Run: python tools/build_fixtures.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYN = ROOT / "data" / "synthetic-dataset"
OUT = ROOT / "tests" / "fixtures" / "evidence"

claims = {c["claim_id"]: (i, c) for i, c in enumerate(json.loads((SYN / "claims.json").read_text()))}
policies = {p["policy_id"]: (i, p) for i, p in enumerate(json.loads((SYN / "policies.json").read_text()))}

EST = "repair-estimate.txt"
ESTIMATE = [  # same synthetic estimate, attached to 001, 003, 004
    ("ev-pdf-estimate-amount", f"{EST}#Montant total TTC", "Le devis de reparation indique un montant de 1850 EUR TTC.", 0.99, {"amount_eur": 1850}),
    ("ev-pdf-estimate-date", f"{EST}#Date du devis", "Le devis est date du 2026-11-18.", 0.99, {"estimate_date": "2026-11-18"}),
    ("ev-pdf-estimate-zone", f"{EST}#Zone", "Le devis porte sur l'aile avant gauche et la portiere avant gauche.", 0.95, {"zone": "avant gauche"}),
]
IMAGES = {
    "damage-left-side.svg": ("ev-image-damage-left-side", "damage-left-side.svg#left-door",
                             "L'image montre un dommage lateral sur la portiere avant gauche.", 0.9,
                             {"damage_detected": True, "zone": "avant gauche", "severity": "moderate"}),
    "damage-front-bumper.svg": ("ev-image-damage-front-bumper", "damage-front-bumper.svg#front-bumper",
                                "La vue avant ne montre pas de dommage notable sur le pare-chocs.", 0.86,
                                {"damage_detected": False, "zone": "avant", "severity": "none"}),
}
# Hints a keyword map can read from each description (zone, severity).
DESCRIPTION_HINTS = {
    "CLM-SYN-001": {"zone": "lateral", "severity": None},
    "CLM-SYN-002": {"zone": "avant", "severity": "minor"},
    "CLM-SYN-003": {"zone": None, "severity": "severe"},
    "CLM-SYN-004": {"zone": "moteur", "severity": None},
}
# Expected consistency outcome per case (what Dev B's auditor should find).
CONSISTENCY = {
    "CLM-SYN-001": ("consistent", []),
    "CLM-SYN-002": ("ambiguous", [
        "missing: repair estimate (C-03)",
        "declared front impact but ev-image-damage-front-bumper shows no damage",
    ]),
    "CLM-SYN-003": ("inconsistent", [
        "declared 9800 EUR vs estimate 1850 EUR (ev-form-declared-amount, ev-pdf-estimate-amount)",
        "estimate dated 2026-11-18 before incident 2026-11-25 (ev-pdf-estimate-date, ev-form-incident-date)",
        "declared major damage vs moderate in image (ev-form-description, ev-image-damage-left-side)",
    ]),
    "CLM-SYN-004": ("inconsistent", [
        "mechanical failure declared but estimate covers body damage front-left (ev-form-incident-type, ev-pdf-estimate-zone)",
    ]),
}


def ev(eid, src, ref, text, conf, attrs):
    return {"evidence_id": eid, "source_type": src, "source_ref": ref, "claim": text, "confidence": conf, "attributes": attrs}


def build(claim_id):
    ci, c = claims[claim_id]
    pi, p = policies[c["policy_id"]]
    cref, pref = f"claims.json#/{ci}", f"policies.json#/{pi}"
    inc = c["incident"]
    evs = [
        ev("ev-form-incident-date", "form", f"{cref}/incident/date", f"La date du sinistre declaree est le {inc['date']}.", 1.0, {"incident_date": inc["date"]}),
        ev("ev-form-incident-type", "form", f"{cref}/incident/type", f"Le type de sinistre declare est {inc['type']}.", 1.0, {"incident_type": inc["type"]}),
        ev("ev-form-declared-amount", "form", f"{cref}/estimated_amount_eur", f"Le montant declare est {c['estimated_amount_eur']} EUR.", 1.0, {"amount_eur": c["estimated_amount_eur"]}),
        ev("ev-form-description", "form", f"{cref}/incident/description", f"Description declaree : {inc['description']}", 1.0,
           {"text": inc["description"], **{k: v for k, v in DESCRIPTION_HINTS[claim_id].items() if v}}),
        ev("ev-policy-coverage", "contract", f"{pref}/coverage", f"La police {p['policy_id']} couvre : {', '.join(p['coverage'])}.", 1.0, {"coverage": p["coverage"], "product": p["product"]}),
        ev("ev-policy-period", "contract", f"{pref}/effective_from", f"La police est valide du {p['effective_from']} au {p['effective_to']}.", 1.0,
           {"effective_from": p["effective_from"], "effective_to": p["effective_to"]}),
        ev("ev-policy-deductible", "contract", f"{pref}/deductible_eur", f"La franchise est de {p['deductible_eur']} EUR.", 1.0, {"deductible_eur": p["deductible_eur"]}),
    ]
    for a in c["attachments"]:
        name = Path(a).name
        if name == EST:
            evs += [ev(e, "pdf", r, t, cf, at) for e, r, t, cf, at in ESTIMATE]
        elif name in IMAGES:
            e, r, t, cf, at = IMAGES[name]
            evs.append(ev(e, "image", r, t, cf, {**at, "backend": "manual"}))
    status, issues = CONSISTENCY[claim_id]
    # fraud block left neutral: Dev B's scorer fills it; tests compare decisions, not this.
    return {"claim_id": claim_id, "domain": "auto", "evidences": evs,
            "fraud": {"score": 0.0, "signals": []}, "consistency": {"status": status, "issues": issues}}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for cid in claims:
        (OUT / f"{cid}.json").write_text(json.dumps(build(cid), ensure_ascii=False, indent=2) + "\n")
        print("wrote", cid)
