# Focused verification

Final implementation revision `e67c37e278fef5e0b41b880c6c0068daa1ece2d8`. The input-selection tests used the actual parent evidence. The native-host suites ran on cadpc12 before final create.

| Suite | Checks | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: | ---: |
| [Linux independent result, CTS, routing-layer, electrical/RC, timing and proof consumers](LIVE_REPORT_TESTS.xml) | 38 | 38 | 0 | 0 |
| [Linux ownership, controller interruption and acceptance deadline faults](NATIVE_GUARD_TESTS.xml) | 3 | 3 | 0 | 0 |
| [Real locked parent, older HHE, fresh A11, SDC and proof identity tests](WINNER_INPUT_TESTS.xml) | 5 | 5 | 0 | 0 |

The final-source readback independently matched all native primary pins to their LVT masters, their early/late insertion extrema to the native skew-group summary, and all previously observed DVDD connectivity findings to the full-net checker. [Native preflight](FINAL_PREFLIGHT_READBACK.json)

An intermediate run on the two helper CPUs skipped the four-core supervisor-loss fixture. Its records are retained with the intermediate parser revision. The final four-core run executed the fixture and checked the bounded adopted tree, its sentinels and the original stage identity. [Intermediate scope](../attempts/consumer_revision_1f91ee53f617/TEST_SCOPE.json)
