"""Exact decimal technology reuse, mutation and partial-evidence rejection."""
import gzip
from pathlib import Path
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi.technology_store import TechnologyStore

LIB = '''library (fixture) {
time_unit : "1ps";
voltage_unit : "1V";
capacitive_load_unit (1,ff);
revision : "synthetic";
delay_model : table_lookup;
nom_voltage : 0.7;
nom_temperature : 25;
nom_process : 1;
default_operating_conditions : tt;
operating_conditions (tt) { process : 1; temperature : 25; voltage : 0.7; }
cell (INV) {
  area : 0.12500001;
  pin (A) { direction : input; capacitance : 0.1; }
}
}
'''


def test_cache_preserves_exact_tables_and_content_changes_invalidate(tmp_path):
    lib, lef = tmp_path/"cells.lib.gz", tmp_path/"cells.lef"
    lib.write_bytes(gzip.compress(LIB.encode(), mtime=0))
    lef.write_text("MACRO INV\n SIZE 0.5 BY 0.25 ;\nEND INV\n")
    store = TechnologyStore(tmp_path/"store")
    a = store.resolve([lib], [lef], {"units": "fixture_ps_ff", "policy": "fixture"})
    b = TechnologyStore(tmp_path/"store").resolve([lib], [lef], {"units": "fixture_ps_ff", "policy": "fixture"})
    assert not a["cache_hit"] and b["cache_hit"]
    assert a["tables"] == b["tables"]
    assert a["tables"]["liberty"][("fixture", "INV")]["raw_area"] == "0.12500001"
    lib.write_bytes(gzip.compress(LIB.replace("0.12500001", "0.12500002").encode(), mtime=0))
    c = store.resolve([lib], [lef], {"units": "fixture_ps_ff", "policy": "fixture"})
    assert c["key"] != a["key"] and not c["cache_hit"]
    assert c["tables"]["liberty"][("fixture", "INV")]["raw_area"] == "0.12500002"
    (tmp_path/"store"/c["key"]/"tables.json").write_text("{}")
    with pytest.raises(ContractError, match="changed"):
        store.resolve([lib], [lef], {"units": "fixture_ps_ff", "policy": "fixture"})


def test_cached_decoded_library_mutation_cannot_be_hidden_by_memory_cache(tmp_path):
    lib, lef = tmp_path/"cells.lib.gz", tmp_path/"cells.lef"
    lib.write_bytes(gzip.compress(LIB.encode(), mtime=0))
    lef.write_text("MACRO INV\n SIZE 0.5 BY 0.25 ;\nEND INV\n")
    store = TechnologyStore(tmp_path/"store")
    resolved = store.resolve([lib], [lef], {"fixture": True})
    Path(resolved["libraries"][0]).write_text("changed decoded data")
    with pytest.raises(ContractError, match="Decoded"):
        store.resolve([lib], [lef], {"fixture": True})
