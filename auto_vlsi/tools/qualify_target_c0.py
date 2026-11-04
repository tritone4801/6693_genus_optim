"""Local target integration qualification; these certificates never warm a campaign."""
import argparse
from pathlib import Path
import time
from auto_vlsi.catalog import materialize
from auto_vlsi.common import read_json, write_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, snapshot_original
from auto_vlsi.emitted_check import check_emitted_target, consume_target_c0
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.leaf_check import Icarus


def qualify(catalog_root, out):
    started = time.monotonic()
    started_utc = time.time()
    root = Path(__file__).parents[1]
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    original = out/"original"
    spec = DesignSpec("aes", AES_SOURCES)
    snapshot_original(root/"vendor/secworks_aes", original, spec)
    inventory = ElaboratedDesign(original, spec).inventory()
    catalog = read_json(Path(catalog_root)/"catalog.json")
    compiler = Icarus.discover()
    records = []
    forwards = [e for e in catalog["entries"] if e["direction"] == "forward"]
    inverses = [e for e in catalog["entries"] if e["direction"] == "inverse"]
    for f in forwards:
        for i in inverses:
            label = (f["implementation_id"]+"_"+i["implementation_id"]).replace(":", "_")
            candidate_root = out/label
            candidate = materialize(original, spec, inventory, catalog_root, catalog,
                                    f["implementation_id"], i["implementation_id"], candidate_root)
            result = check_emitted_target(original, spec, inventory, candidate_root, candidate, catalog,
                out/(label+"_c0"), compiler, campaign_id="LOCAL_TARGET_INTEGRATION_QUALIFICATION")
            consumed = consume_target_c0(out/(label+"_c0/receipt.json"), campaign_id="LOCAL_TARGET_INTEGRATION_QUALIFICATION",
                original_root=original, original_spec=spec, original_inventory=inventory, candidate_root=candidate_root,
                candidate=candidate, catalog=catalog, compiler=compiler, started_utc=started_utc, deadline_utc=time.time()+1)
            records.append({"candidate": label, "status": result["status"], "independently_consumed_status": consumed["status"],
                            "candidate_source_sha256": candidate["source_manifest"]["sha256"],
                            "receipt": str(out/(label+"_c0/receipt.json"))})
            print(label, result["status"], flush=True)
    report = {"schema_version": "auto_vlsi.target_integration_qualification.v1",
              "scope": "local target C0 integration; not native C1/C2 or PPA; not reusable formal target proof history",
              "catalog_sha256": catalog["sha256"], "records": records,
              "wall_s": time.monotonic()-started,
              "all_pass": all(r["status"] == r["independently_consumed_status"] == "LEAF_CHECK_PASS" for r in records)}
    write_json(out/"result.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = qualify(args.catalog, args.out)
    raise SystemExit(0 if result["all_pass"] else 1)
