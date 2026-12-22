"""PubChem PUG REST: identifiers, computed properties and structure records for encyclopedia substances."""
from __future__ import annotations

import re
from datetime import date

import httpx
import yaml

from sector_core.settings import get_settings

from .core import RateLimiter, Snapshot, http_client, request_with_retry

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound"
PROPS = "MolecularFormula,MolecularWeight,IUPACName,InChIKey"
CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")


def cas_checksum_ok(cas: str) -> bool:
    """CAS Registry Number check digit validation (chemical identifier resolution safeguard)."""
    if not CAS_RE.match(cas or ""):
        return False
    digits = cas.replace("-", "")
    body, check = digits[:-1], int(digits[-1])
    return sum((i + 1) * int(d) for i, d in enumerate(reversed(body))) % 10 == check


def fetch() -> Snapshot:
    """Resolve every chemical in chemicals.yaml that declares a pubchem_cid."""
    items = yaml.safe_load((get_settings().seeds_dir / "content" / "chemicals.yaml").read_text())["items"]
    snap = Snapshot(dataset="pubchem-compound-properties", adapter="pubchem", version_label=date.today().isoformat(),
                    retrieved_at=date.today(), source_urls=[BASE])
    limiter = RateLimiter(4)  # PubChem asks for no more than 5 requests per second
    compounds: dict[str, dict] = {}
    with http_client(60) as client:
        for item in items:
            cid = item.get("pubchem_cid")
            if not cid:
                continue
            entry: dict = {"cid": cid}
            limiter.wait()
            props = request_with_retry(client, "GET", f"{BASE}/cid/{cid}/property/{PROPS}/JSON").json()["PropertyTable"]["Properties"][0]
            entry.update(molecular_formula=props.get("MolecularFormula"), molecular_weight=float(props["MolecularWeight"]) if props.get("MolecularWeight") else None,
                         iupac_name=props.get("IUPACName"), inchikey=props.get("InChIKey"))
            # cross-check the seed CAS number against PubChem's synonym list
            limiter.wait()
            try:
                syn = request_with_retry(client, "GET", f"{BASE}/cid/{cid}/synonyms/JSON").json()["InformationList"]["Information"][0].get("Synonym", [])
            except httpx.HTTPStatusError:
                syn = []
            cas_list = [s for s in syn if CAS_RE.match(s)]
            entry["cas_in_pubchem"] = bool(item.get("cas")) and item["cas"] in cas_list
            if item.get("cas") and not entry["cas_in_pubchem"]:
                snap.notes.append(f"{item['slug']}: seed CAS {item['cas']} not among PubChem synonyms for CID {cid} (PubChem lists {cas_list[:3]})")
            for kind in ("3d", "2d"):
                limiter.wait()
                try:
                    r = request_with_retry(client, "GET", f"{BASE}/cid/{cid}/record/SDF", params={"record_type": kind}, retries=2)
                    entry.update(structure_sdf=r.text, structure_kind=kind)
                    break
                except httpx.HTTPStatusError:
                    continue
            compounds[item["slug"]] = entry
    snap.extra["compounds"] = compounds
    return snap
