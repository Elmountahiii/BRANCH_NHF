"""Image agent: damage photo / SVG -> ev-image-<file-stem>.

run(path, backend="auto") -> (Evidence | None, [ErrorState])
Backends: yolo (YOLOv8s-seg on VehiDE), vlm (Ollama vision model), svg-meta (<title>/<desc> keywords),
reviewed-demo (manual findings for the verified demo SVG).
Every missing optional dependency (ultralytics, weights, cairosvg, litellm) falls back; nothing crashes.
The SVG metadata backend builds claims from keyword matches in the title and description.
"""
from __future__ import annotations

import base64
import io
import re
import unicodedata
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from vericlaim import config
from vericlaim.models import ErrorState, Evidence

REVIEWED_DEMO_IMAGE = config.DATA_DIR / "sample-claim" / "damage-left-side.svg"
_REVIEWED_DEMO_SHA256 = "929b7e6954c199efb48750dcf1e7647bdae9b2548c187259484a5d45bfef484b"
RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
CLASS_FR = {"bosse": "bosse", "dechirure": "dechirure", "phare_casse": "phare casse",
            "piece_manquante": "piece manquante", "rayure_peinture": "rayure de peinture",
            "trou": "trou", "vitre_brisee": "vitre brisee"}
_NO_DAMAGE = re.compile(r"\b(sans dommage|aucun dommage|pas de dommage|intact\w*|no damage|undamaged)\b")
_DAMAGE = re.compile(r"\b(dommage|degat|impact|choc|rayure|bosse|damage)\w*|zone rouge")
_SEV_HIGH = re.compile(r"\b(grave|severe|majeur\w*|important\w*|lourd\w*)\b")
_SEV_LOW = re.compile(r"\b(leger\w*|mineur\w*|minor|superficiel\w*)\b")
_ZONE_RE = re.compile(r"\b(avant|arriere|moteur)\b(?:\s+(gauche|droite))?")
_SIDE_RE = re.compile(r"\b(gauche|droite)\b")

_model = None
_model_failed = False


class VlmFindings(BaseModel):
    """Schema the vision model must satisfy."""
    damage_detected: bool
    damage_types: list[str] = Field(default_factory=list, max_length=10)
    zone: str | None = Field(default=None, max_length=40)
    severity: Literal["none", "minor", "moderate", "severe"]


# ---------- helpers ----------

def _norm(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def _severity_from_ratio(ratio: float) -> str:
    if ratio < config.IMAGE_SEVERITY_MINOR_MAX:
        return "minor"
    return "moderate" if ratio <= config.IMAGE_SEVERITY_MODERATE_MAX else "severe"


def _make_evidence(path: Path, backend: str, confidence: float, damage: bool, severity: str,
                   types: list[str] | None = None, zone: str | None = None,
                   boxes: list[dict] | None = None) -> Evidence:
    attrs: dict = {"damage_detected": damage, "severity": severity if damage else "none", "backend": backend}
    if types:
        attrs["damage_types"] = types
    if zone:
        attrs["zone"] = zone
    if boxes:
        attrs["boxes"] = boxes
    if damage:
        claim = f"L'image montre un dommage ({attrs['severity']})"
        claim += f" sur la zone {zone}." if zone else "."
    else:
        claim = "L'image ne montre pas de dommage notable" + (f" sur la zone {zone}." if zone else ".")
    return Evidence(evidence_id=f"ev-image-{re.sub(r'[^a-z0-9]+', '-', path.stem.lower()).strip('-')}",
                    source_type="image", source_ref=path.name, claim=claim,
                    confidence=confidence, attributes=attrs)


def _check_quality(path: Path) -> bool:
    """False when a raster is too small or blurry/blank (Laplacian variance)."""
    from PIL import Image, ImageFilter, ImageStat
    with Image.open(path) as im:
        gray = im.convert("L")
    if min(gray.size) < config.IMAGE_MIN_SIDE_PX:
        return False
    lap = gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    w, h = lap.size
    lap = lap.crop((1, 1, w - 1, h - 1))  # PIL leaves the 1px border unfiltered
    return float(ImageStat.Stat(lap).var[0]) >= config.IMAGE_BLUR_MIN


# ---------- backends ----------

def _load_yolo():
    global _model, _model_failed
    if _model is None and not _model_failed:
        try:
            from ultralytics import YOLO
            if not config.IMAGE_YOLO_WEIGHTS.is_file():
                raise FileNotFoundError(config.IMAGE_YOLO_WEIGHTS)
            _model = YOLO(str(config.IMAGE_YOLO_WEIGHTS))
        except Exception:
            _model_failed = True
    return _model


def _run_yolo(path: Path) -> Evidence | None:
    model = _load_yolo()
    if model is None:
        return None
    try:
        res = model.predict(str(path), verbose=False)[0]
        n = 0 if res.boxes is None else len(res.boxes)
        if n == 0:
            return _make_evidence(path, "yolo", config.IMAGE_NO_DAMAGE_CONFIDENCE, False, "none")
        confs = [float(c) for c in res.boxes.conf]
        names = sorted({CLASS_FR.get(model.names[int(c)], str(model.names[int(c)])) for c in res.boxes.cls})
        ratio = 0.0
        if res.masks is not None:
            union = res.masks.data.any(dim=0)
            ratio = float(union.float().mean())
        boxes = [{"label": CLASS_FR.get(model.names[int(c)], str(model.names[int(c)])), "confidence": round(conf, 2),
                  "box": [round(float(v), 4) for v in xyxy]}  # x1, y1, x2, y2 as fractions of the photo
                 for c, conf, xyxy in zip(res.boxes.cls, confs, res.boxes.xyxyn)]
        return _make_evidence(path, "yolo", round(max(confs), 2), True, _severity_from_ratio(ratio), names,
                              boxes=boxes)
    except Exception:
        return None


def _rasterize_svg(path: Path) -> bytes | None:
    try:
        import cairosvg
        return cairosvg.svg2png(url=str(path), output_width=768)
    except Exception:
        return None


def _vlm_complete(png: bytes) -> VlmFindings | None:
    try:
        import litellm
    except Exception:
        return None
    url = "data:image/png;base64," + base64.b64encode(png).decode()
    prompt = ("Describe the vehicle damage visible in the image. Answer JSON only: "
              '{"damage_detected": bool, "damage_types": [str], "zone": str|null, '
              '"severity": "none"|"minor"|"moderate"|"severe"}. Zone in French (avant, arriere, lateral, gauche, droite).')
    msgs = [{"role": "user", "content": [{"type": "text", "text": prompt},
                                         {"type": "image_url", "image_url": {"url": url}}]}]
    for _ in range(2):  # 1 retry
        try:
            r = litellm.completion(model=config.VLM_MODEL, messages=msgs, api_base=config.LLM_API_BASE,
                                   timeout=config.LLM_TIMEOUT_S, response_format={"type": "json_object"})
            return VlmFindings.model_validate_json(r.choices[0].message.content)
        except Exception:
            continue
    return None


def _run_vlm(path: Path) -> Evidence | None:
    if not config.VLM_MODEL:
        return None
    if path.suffix.lower() == ".svg":
        png = _rasterize_svg(path)
    else:
        png = path.read_bytes()
    f = _vlm_complete(png) if png else None
    if f is None:
        return None
    return _make_evidence(path, "vlm", config.VLM_CONFIDENCE, f.damage_detected, f.severity,
                          f.damage_types, f.zone)


def _run_svg_meta(path: Path) -> Evidence | None:
    raw = path.read_text(encoding="utf-8", errors="ignore")[:20000]
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    desc = re.search(r"<desc[^>]*>(.*?)</desc>", raw, re.S | re.I)
    t, d = _norm(title.group(1) if title else ""), _norm(desc.group(1) if desc else "")
    text = f"{t} {d}".strip()
    if not text:
        return None
    if _NO_DAMAGE.search(text):
        damage = False
    elif _DAMAGE.search(text):
        damage = True
    else:
        return None
    severity = "none"
    if damage:
        severity = "severe" if _SEV_HIGH.search(text) else "minor" if _SEV_LOW.search(text) else "moderate"
    zone = None
    for src in (d, t):  # description is more precise than the title
        m = _ZONE_RE.search(src)
        if m:
            zone = " ".join(g for g in m.groups() if g)
            break
    if zone is None and "lateral" in text:
        m = _SIDE_RE.search(text)
        zone = "lateral" + (f" {m.group(1)}" if m else "")
    return _make_evidence(path, "svg-meta", config.SVG_META_CONFIDENCE, damage, severity, zone=zone)


def _run_reviewed_demo(path: Path) -> Evidence | None:
    # Git can check out the reviewed SVG with CRLF line endings on Windows.
    if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != _REVIEWED_DEMO_SHA256:
        return None
    return _make_evidence(path, "manual", config.REVIEWED_DEMO_IMAGE_CONFIDENCE,
                          True, "moderate", zone="avant gauche")


# ---------- public ----------

def run(path: str | Path, backend: str = "auto") -> tuple[Evidence | None, list[ErrorState]]:
    """Use reviewed-demo to try verified findings between VLM and SVG metadata."""
    path = Path(path)
    suffix = path.suffix.lower()
    if not path.is_file() or (suffix != ".svg" and suffix not in RASTER_SUFFIXES):
        return None, [ErrorState.invalid_input]
    if suffix in RASTER_SUFFIXES:
        try:
            if not _check_quality(path):
                return None, [ErrorState.low_quality]
        except Exception:
            return None, [ErrorState.extraction_failed]
        order = {"auto": ["yolo", "vlm"], "yolo": ["yolo"], "vlm": ["vlm"]}.get(backend, [])
    else:  # vector drawing: no blur check, YOLO is meaningless on it
        order = {"auto": ["vlm", "svg-meta"], "vlm": ["vlm"], "svg-meta": ["svg-meta"],
                 "reviewed-demo": ["vlm", "reviewed-demo", "svg-meta"]}.get(backend, [])
    runners = {"yolo": _run_yolo, "vlm": _run_vlm, "svg-meta": _run_svg_meta,
               "reviewed-demo": _run_reviewed_demo}
    for name in order:
        ev = runners[name](path)
        if ev is not None:
            return ev, []
    return None, [ErrorState.extraction_failed]
