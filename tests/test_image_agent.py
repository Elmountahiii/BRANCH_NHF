import json

import pytest

from vericlaim import config
from vericlaim.agents import image_agent
from vericlaim.models import ErrorState

SAMPLE = config.DATA_DIR / "sample-claim"


def _noise(n):
    import os
    from PIL import Image
    return Image.frombytes("RGB", (n, n), os.urandom(n * n * 3))


def _fixture_attrs(claim: str, evidence_id: str) -> dict:
    data = json.loads((config.FIXTURES_DIR / f"{claim}.json").read_text(encoding="utf-8"))
    return next(e for e in data["evidences"] if e["evidence_id"] == evidence_id)["attributes"]


@pytest.mark.parametrize("claim,stem", [("CLM-SYN-001", "damage-left-side"),
                                        ("CLM-SYN-002", "damage-front-bumper")])
def test_svg_meta_matches_fixture(claim, stem):
    ev, errors = image_agent.run(SAMPLE / f"{stem}.svg", backend="svg-meta")
    expected = _fixture_attrs(claim, f"ev-image-{stem}")
    assert errors == []
    assert ev.evidence_id == f"ev-image-{stem}"
    assert ev.attributes["backend"] == "svg-meta"
    assert ev.attributes["damage_detected"] == expected["damage_detected"]
    assert ev.attributes["severity"] == expected["severity"]
    assert ev.attributes["zone"] == expected["zone"]
    assert ev.confidence == config.SVG_META_CONFIDENCE


def test_auto_svg_falls_back_to_svg_meta(monkeypatch):
    monkeypatch.setattr(config, "VLM_MODEL", "")
    ev, _ = image_agent.run(SAMPLE / "damage-left-side.svg")
    assert ev.attributes["backend"] == "svg-meta"


def test_blank_png_is_low_quality(tmp_path):
    from PIL import Image
    p = tmp_path / "blank.png"
    Image.new("RGB", (400, 300), "white").save(p)
    ev, errors = image_agent.run(p)
    assert ev is None and errors == [ErrorState.low_quality]


def test_tiny_png_is_low_quality(tmp_path):
    from PIL import Image
    p = tmp_path / "tiny.png"
    _noise(20).save(p)
    assert image_agent.run(p)[1] == [ErrorState.low_quality]


def test_missing_or_unsupported_file(tmp_path):
    assert image_agent.run(tmp_path / "nope.png")[1] == [ErrorState.invalid_input]


def test_noisy_png_without_backend_is_extraction_failed(tmp_path, monkeypatch):
    from PIL import Image
    monkeypatch.setattr(config, "VLM_MODEL", "")
    monkeypatch.setattr(image_agent, "_model_failed", True)  # simulate missing weights
    p = tmp_path / "noise.png"
    _noise(200).save(p)
    ev, errors = image_agent.run(p)
    assert ev is None and errors == [ErrorState.extraction_failed]


def test_severity_thresholds():
    assert image_agent._severity_from_ratio(0.01) == "minor"
    assert image_agent._severity_from_ratio(0.05) == "moderate"
    assert image_agent._severity_from_ratio(0.12) == "severe"


@pytest.mark.skipif(not config.IMAGE_YOLO_WEIGHTS.is_file(), reason="YOLO weights absent")
def test_yolo_on_noise_returns_yolo_evidence(tmp_path):
    from PIL import Image
    p = tmp_path / "noise.png"
    _noise(320).save(p)
    ev, errors = image_agent.run(p, backend="yolo")
    if ev is None:  # ultralytics not installed
        pytest.skip("ultralytics unavailable")
    assert ev.attributes["backend"] == "yolo" and errors == []
