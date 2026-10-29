# Offline physical integration findings — 2026-10-28

These are software-fixture findings before the first counted physical pilot.
No SSH, Innovus, Conformal, real PDK use, physical owner launch, or real PPA
result occurred. The fixtures use a temporary R9 tree and explicit synthetic
technology, transport observations, tool outputs, and main-baseline selection.
The production payload builder, budget/request validators, RemoteRunner, worker,
source-area derivation, final-proof parser and physical result gate run unchanged
apart from the test-only technology hash table substitution.

The first complete roundtrip reached the final measurement assembly and returned
`qualified: false`, with diagnostic `['core_area']`. The route DRC zero-check
overwrote the coordinate geometry dictionary under `measured['geometry']`; the
later core-area access therefore failed. This is a real parser integration
defect discovered using complete synthetic reports. Preserve coordinate geometry
and DRC checks under distinct keys. The parser now keeps `geometry` and
`geometry_check` separately; the successful roundtrip asserts both the positive
coordinate core area and the zero DRC count coexist.

Review while wiring the roundtrip also identified an execution-boundary gap:
`make_payload` accepted an environment object without comparing it to the frozen
attempt's environment reference. The campaign wrapper checked that reference,
but the standalone execution entry point could bypass the check. The payload now
checks the exact frozen environment file bytes and object before admission. Its
mutation case confirms rejection with no native admission or fixture launch.

The initial test-fixture run also used an invalid baseline run-ID prefix; the
existing builder correctly rejected it before any attempt. Correcting the
fixture to the required `r9_` prefix does not relax production identity rules.

Eight focused roundtrip cases passed: complete synthetic return through the real
raw gate; stale embedded main authority and changed original at freeze; changed
bundle rejected before an attempt; changed tool environment rejected before an
attempt; missing coverage retained as unknown/unqualified; preparation/golden
drift rejected; actual Python fixture subprocess error stops before proof; and
terminal-ledger interruption followed by exact-handle reconciliation after phase
closure. In the last case, the saved failure and original closed-phase unknown
cost remain, one late terminal event resolves the handle, and the launch count
stays one. No owner or phase is reopened.

Command: `python3 -m unittest physical.control_runtime.test_roundtrip -v` from R9
in a separate WSL Python process. The seven initial final cases passed together;
the added reconciliation case passed independently after its implementation.

Test limits: generated passing proof/timing text exercises parsing and wiring,
not logic equivalence, installed-report compatibility, resource admission on
cadpc12, license availability, PDK suitability, real route feasibility, or any
scientific gain. No synthetic measurement belongs in research result tables.
