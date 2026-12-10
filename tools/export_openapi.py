"""Write the API's OpenAPI document for the frontend types:  python -m tools.export_openapi"""
import json

from api.main import app
from vericlaim.config import ROOT

OUT = ROOT / "frontend" / "src" / "api" / "openapi.json"

if __name__ == "__main__":
    schema = app.openapi()
    # computed fields of DecisionOutput are always present in responses
    out = schema["components"]["schemas"]["DecisionOutput"]
    out["required"] = sorted(set(out.get("required", [])) | {"needs_human_review", "label"})
    OUT.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
