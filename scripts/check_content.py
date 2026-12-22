"""Validate seed content YAML: shape, known sources, and that every `related` key resolves.

Usage: uv run python scripts/check_content.py [file ...]   (default: every content file)
With explicit files, references are checked against data/seeds/content/SLUGS.yaml (the plan) plus the file itself;
with no arguments, references are checked against what the files actually define.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "seeds" / "content"
PREFIX = {"technologies": "technology", "threat_categories": "threat", "security_controls": "control", "safety_controls": "safety",
          "guidance_topics": "guidance", "facility_types": "facility", "regulatory_documents": "regulation", "incidents": "incident",
          "chemical_families": "family", "chemicals": "chemical", "materials": "material", "segments": "segment",
          "organizations": "org", "industry_categories": "category", "learning_courses": "course",
          "simulation_models": "simulation", "assessment_templates": "assessment"}
REL = {"BELONGS_TO", "CLASSIFIED_AS", "USED_IN", "PRODUCES_CATEGORY", "DEPENDS_ON_CATEGORY", "SUPPLIES_CATEGORY", "RELATED_TO",
       "REGULATED_BY", "GUIDED_BY", "PROTECTED_BY", "MITIGATED_BY", "ASSOCIATED_WITH", "REPORTED_BY", "STUDIED_IN", "DOCUMENTED_IN",
       "LOCATED_IN_REGION"}


def main(argv: list[str]) -> int:
    plan = yaml.safe_load((CONTENT / "SLUGS.yaml").read_text())
    base_sources = {s["slug"] for s in yaml.safe_load((ROOT / "data" / "seeds" / "sources.yaml").read_text())["sources"]}
    explicit = [Path(a).resolve() for a in argv]
    files = explicit or sorted(CONTENT.glob("*.yaml")) + sorted((ROOT / "data" / "synthetic").glob("*.content.yaml"))
    files = [f for f in files if f.name != "SLUGS.yaml"]
    docs = {f: yaml.safe_load(f.read_text()) for f in files}
    known: dict[str, set[str]] = {k: {str(x) for x in v} for k, v in plan.items()} if explicit else {
        "sector": {str(x) for x in plan["sector"]}, "industry": {str(x) for x in plan["industry"]}}
    all_sources = set(base_sources)
    for doc in docs.values():
        known.setdefault(PREFIX[doc["table"]], set()).update(i["slug"] for i in doc.get("items") or [])
        all_sources |= {s["slug"] for s in doc.get("sources") or []}
    known.setdefault("source", set()).update(all_sources)
    errors = 0
    for f, doc in docs.items():
        prefix = PREFIX[doc["table"]]
        seen: set[str] = set()
        local_sources = base_sources | {s["slug"] for s in doc.get("sources") or []}
        for item in doc.get("items") or []:
            where = f"{f.name}:{item.get('slug')}"
            for field in ("slug", "name", "summary", "sources", "last_verified"):
                if not item.get(field):
                    print(f"{where}: missing {field}"); errors += 1
            if item.get("slug") in seen:
                print(f"{where}: duplicate slug"); errors += 1
            seen.add(item.get("slug"))
            for s in item.get("sources") or []:
                if s not in (local_sources if explicit else all_sources):
                    print(f"{where}: unknown source {s}"); errors += 1
            for entry in item.get("related") or []:
                parts = str(entry).split(None, 1)
                key = parts[1] if len(parts) == 2 and parts[0] in REL else str(entry)
                if len(parts) == 2 and parts[0] not in REL:
                    print(f"{where}: bad relationship type in {entry!r}"); errors += 1; continue
                p, _, slug = key.partition(":")
                if slug not in known.get(p, set()):
                    print(f"{where}: dangling reference {key}"); errors += 1
        if explicit:
            missing = set(map(str, plan.get(prefix, []))) - seen
            if missing:
                print(f"{f.name}: planned slugs not yet written: {sorted(missing)}"); errors += 1
    print(f"{len(files)} file(s) checked, {errors} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
