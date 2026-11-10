# Baseline physical qualification

The two-hour qualification context sealed `BLOCKED_TECHNOLOGY_CONTRACT` after 149.279 seconds. Innovus 21.16-s078_1 started, imported the pinned original-RTL/MHH netlist, and created the baseline floorplan. The instrumented `route_special` command reproduced `IMPTR-2101` on the layer the router called M10.

| Bound observation | Recorded value |
| --- | --- |
| DEF and technology LEF distance scale | 4,000 database units per coordinate µm |
| Native width and spacing | 640 and 32,000 DBU, equal to 0.160 and 8.000 coordinate µm |
| Native pitch in IMPTR-2104 | 1,280 DBU, equal to 0.320 coordinate µm |
| Native narrow-track report | 937 of 937 gaps below 8.160 coordinate µm |
| Source `Pad` routing layer | 0.320 pitch, 0.160 width and minimum 8.000 spacing at the narrow table entry |
| Generated `Pad` track steps | X 1,440 DBU and Y 1,536 DBU |
| Native time and capacitance getters before and after import | 0.001 ns and 0.001 pF, equal to 1 ps and 1 fF |

The named LEFs and the generated track report have `Pad` as the upper routing layer. The numeric pitch, width and spacing in its source rule match the M10 router diagnostic. The name correspondence is an inference from these observations. The `11520x9` field is retained verbatim.

Innovus issued two `TCLCMD-1461` warnings for the Genus SDC's `set_units` commands. The getters support the unit conversion above. The conservative comparison of imported and original constraint commands did not establish full semantic equality. The failed floorplan stage ended qualification before a fresh placement and CTS check.

The matched-pair gate is blocked at physical qualification. The first unresolved engineering obligation is to bind the router's layer-name mapping and demonstrate a documented clean track configuration with the original layer rules and required signal, clock, pin, power and via connectivity.

The [physical result](PHYSICAL_PREQUALIFICATION_RESULT.json), [geometry excerpt](PHYSICAL_GEOMETRY_SUPPLEMENT.txt) and [raw native archive](physical_qualification.tar.gz) retain the exact evidence.
