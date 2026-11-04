"""Qualify the generic library without consuming or warming target PPA history."""
import argparse
from pathlib import Path
from auto_vlsi.catalog import build_catalog
from auto_vlsi.leaf_check import Icarus

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    args = p.parse_args()
    result = build_catalog(Path(__file__).parents[1]/"vendor", args.out, Icarus.discover())
    print({"qualified_entries": len(result["entries"]), "rejected": result["rejected"], "catalog_sha256": result["sha256"]})
