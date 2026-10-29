# R9.1 decisions

2026-10-28: Began from clean local repository HEAD ec6725e39dbabb1a3001ed3b541b8bfd24ee6950 on branch work/r9-1-20261028. Extracted the supplied seed into previously absent R9/. Historical R7/R8 remain the comparison context; their results are not fresh R9 measurements.

The user requested completion according to AUTO_VLSI_R9_1_CODEX_GUIDANCE_20261028. This changes the research question from fixed-RTL three-method BO comparison to full-top RTL/recipe co-optimization. Native budget remains 8 h, at most 27 full trials, no automatic retry, fresh MMM/MME/HHE reference, and strict final 3+1 confirmation for any gain claim. Development is tracked separately.

The user explicitly authorized cadpc12 in this chat after the automatic approval reviewer identified its conflict with the global default cadpc15 pointer. Use the specified MobaXterm launcher with the cadpc12 host override for this task; the global pointer remains the default authority. Live WSL SSHTransport identity returned cadpc12.ee.columbia.edu / sh4801 / UID 35234.

Runtime design: make a versioned local copy of R8 resource, lifecycle, budget, parser and proof modules. Register the exact R9 envelope in the copied admission layer. R9 adds a complete-trial operation with substage limits enforced by its worker and a separately predeclared proof fixture class. Original R8 policies and owners are not reopened. Native launch remains disabled until implementation, tests, content freeze and fresh resource admission succeed.

No extra audit project is added. Required source bindings, functional/proof checks, resource admission and completion validation are part of the requested reproducible experiment.

2026-10-28 native qualification: all 163 finalized local tests passed before
freezing epoch1. The original positive control passed with 33 public output
bits. The negative control reached SHA_LEC_PROOF_COMPLETE and reported 1844
equivalent points plus exactly one reachable non-equivalent point, /error,
with no aborted or uncompared points. Conformal returned 16. The frozen
execution/parser path treats a nonzero return as tool_error and therefore
normal_completion=false; the strict qualification gate stopped the controller.
Both original diagnostic attempts and raw artifacts are retained. No baseline
or optimization trial has started. Investigation is limited to same-operation
evidence and return-code semantics; the original owner clock keeps running.

2026-10-28 authorized recovery: the user explicitly approved a corrected epoch
and at most two additional qualification fixtures. The original epoch remains
blocked_qualification and all original costs and artifacts are retained through
control/recovery_epoch2/recovery_lineage.json. Epoch2 inherits the original
owner deadline (2026-10-29T03:27:41.6265488Z) and qualification deadline
(2026-10-28T20:27:41.6265488Z); the full-trial cap remains 27 (B/E/C: 5/18/4).
The repair recognizes exact Conformal exit 16 only for the predeclared reachable
/error negative fixture with complete reports and no aborted or uncompared
points. It does not turn a failing proof into an equivalent design. Epoch2
passed 187 local tests before freezing. Its positive and expected-negative
native fixtures both completed and were accepted; B01 original MMM started
under the frozen epoch2 contract. Qualification is not PPA validation, gain
confirmation, physical closure, or project completion.

2026-10-28 baseline selection: the fresh original controls all passed full-top
final proof and setup/electrical admission. MMM measured 1305.08496, MME
1304.25390 and HHE 1311.15024 library_area. The frozen selector locked MME in
control/epoch2/selections/baseline_lock.json. B04, its first additional repeat,
again measured 1304.25390 with passing proof; B05 is running. No RTL candidate
improvement or confirmation is claimed by this baseline selection.

2026-10-28 baseline closure and first pilot: B05 also passed at 1304.25390
library_area, completing all five planned baseline trials. The three fresh
MME observations agree. E01 bool_factored/MME passed full-top proof and
setup/electrical admission at 1305.02664, 0.77274 above the selected baseline
(about 0.05925%). It is a qualified feasible observation with no area gain,
not a failed proof and not a confirmed winner. The frozen pilot sequence
continued to E02 t1_balanced/MME under the existing operation identity;
neither the strategy nor the original deadlines changed.

2026-10-28 fourth pilot: E02 t1_balanced/MME and E03 w_balanced/MME
completed with passing full-top proof and constraint checks, at 1304.44344
and 1304.66214 library_area respectively; both are larger than the selected
baseline. E04 w_decoded/MME then passed at 1303.67070, 0.58320 below the
1304.25390 selected baseline (0.0447152% observed reduction), with setup WNS
0.2 ps and TNS 0. This is the first favorable screening observation, below
the 1% target and without independent confirmation. The frozen pilot sequence
continues to E05 rotate16/MME; no strategy, proof scope or deadline changed.

2026-10-28 structural pilot: E05 rotate16/MME stopped at its RTL precheck,
with Conformal exit 16 and a failed strict verdict. The complete native report
contains 33 equivalent public-output points but 576 non-equivalent internal
DFF comparisons; the overall verification fails. The output-point count does
not establish equivalence while those obligations remain unresolved, and this
report alone is not an external functional counterexample. Genus was not run.
The terminal operation and cleanup are reconciled; its 59.097536325 s full
wall cost and one E attempt remain charged. E06 all_same_state/MME proceeds
under the original sequence. No state point is deleted, policy weakened,
RTL patched or native trial retried in the frozen epoch.

2026-10-28 six-pilot branch: E06 all_same_state/MME completed with passing
33-output final proof and setup/electrical checks, at 1304.91000 library_area
and zero setup WNS/TNS. All six predeclared pilot attempts are terminal;
E05 remains a charged failed precheck. The frozen selector recorded
control/epoch2/selections/branch_decision.json with same_state_factorial,
reason measured_same_state_mapping_or_quality_signal, citing all six run IDs.
It now fills the remaining ten same-state combinations under MME, followed
by at most two selected candidate recipe crossings, within the existing E
time/18-attempt cap. E07 adds_balanced/MME started. E04 w_decoded/MME remains
the best observed screening point; no winner lock, final confirmation, or
target attainment is asserted by this branch choice.

2026-10-28 fixed-MME domain closure: E16 decoded_t1/MME passed at
1305.56610 library_area. Snapshot 20261028T225017.072338Z has all 16
same-state binary cells feasible: original/MME three times and each of 15
non-original combinations once. Five non-original cells are smaller than
original and ten larger. E13 combo_t1_w0_b1_d1/MME remains the screening
minimum, 1303.56864, a 0.0525404% observed reduction. This does not meet
the 1% target or confirm a winner. The separate rotate16 failure remains
charged, queue variants remain unmeasured, and E17 has started the
minimum variant's predeclared MMM recipe crossing. The compact table is a
read-only derivative, not a new native trial or completion authority.

2026-10-28 screening closure and confirmation: E17 (locked-source variant
under MMM) passed at 1303.80192 library_area. E18 under HHE passed at
1313.43930, setup WNS 0.3 ps, TNS zero, and 557.042900085 s complete wall.
All eighteen E attempts are terminal, including the charged E05 precheck
failure. The frozen selector persisted the observed MME winner
combo_t1_w0_b1_d1 (source 686238797e142285f8ed3f3398a7f904fd337020eb40d69ab3a9be680c9b0cd9)
in control/epoch2/selections/winner_lock.json before entering C. It started
C01 at 1793228959.951352 under the same inherited owner and original
absolute deadline. The planned three fresh winner repeats plus one fresh
baseline repeat remain mandatory; the 0.0525404% screening reduction is
still unconfirmed. HHE's hierarchy differs from MMM/MME, so per-module
bucket correspondence is not assumed across that recipe.

2026-10-28 first independent confirmation: C01 qualified at 1303.56864
library_area, matching E13's screening area, with setup WNS 0.3 ps, TNS zero,
and a passing normally completed original-to-final proof. Its complete wall
cost is 556.269383907 s (Genus 429.554697353 s; aggregate proof 47.422641962 s).
C02 started at 1793229524.2436392 using the same locked candidate and recipe.
One passing fresh repeat is insufficient for full confirmation: two remaining
winner repeats and the fresh original/MME baseline repeat must still settle.
Snapshot 20261028T231924.580026Z preserves that boundary without a completion
claim. The main frozen producer, policy, absolute deadlines and attempt caps
remain unchanged; reporting changes stay outside the native producer.

2026-10-28 second independent confirmation: C02 qualified at 1303.56864
library_area, with setup WNS 0.3 ps, TNS zero and passing normally completed
final proof. Its full wall is 565.532971144 s, including Genus 435.314657647 s
and aggregate proof 48.683705919 s. C03 started at 1793230098.1630468 and
is observed live under its original operation identity. Two fresh winner
repeats now agree with E13, but the third winner repeat and the original/MME
baseline confirmation remain outstanding. Snapshot 20261028T232900.936195Z
contains all actual costs and no completion claim. The intermediate report's
supplementary scatter ticks were repaired in a new r2 output; no native
producer, constraint, policy, candidate or deadline was changed.

2026-10-28 human-facing SSH recovery: the existing MobaXterm window reported
Session closed; its visible terminal retained a cadpc12 connection-reset
message. The specified Open-CadenceMobaXterm.ps1 launcher reopened
sh4801@cadpc12.ee.columbia.edu:22 with -X, StrictHostKeyChecking=yes and the
existing project known_hosts. The explicit project cadpc12 authorization was
used; the global cadpc15 pointer was not changed. At 23:36:43 UTC the client
displayed the logged-in [sh4801@cadpc12 ~] prompt and remote home browser.
No credential was requested in chat, inspected, entered by the agent or
written to a file by the agent; the client reached its login prompt using
its existing authentication. The two closed tabs remain preserved. The structured control
session and C03 operation remained live through this client recovery;
no native attempt, process identity, frozen producer or budget was reset.
This is digital CLI work; no Virtuoso/CIW or Spectre health is inferred.

2026-10-28 third independent confirmation: C03 qualified at 1303.56864
library_area, with setup WNS 0.3 ps, TNS zero and passing normally completed
final proof. Its full wall is 623.842371941 s, including Genus 462.500298603 s
and aggregate proof 77.827411667 s; the longer actual cost remains charged.
All three fresh candidate confirmations now match E13, but the required
original/MME baseline confirmation is still open. C04 started at
1793230730.7122357 and is observed live. It consumes the final full-trial
slot: 5 B + 18 E + 4 C, including the E05 failed precheck. The four Q attempts
(two historical and two authorized replacements) remain separately disclosed.
Snapshot 20261028T234001.175402Z has no completion claim; physical owner/input
handoff still waits for actual final baseline evidence and main closure.

2026-10-28 main closure: C04 original/MME qualified at 1304.25390 area,
zero setup WNS/TNS, with passing normal final proof. Full wall is
554.059973001 s (Genus 434.908462512 s; proof 32.109769489 s). The actual
completion gate published complete_below_target, winner_confirmed=true,
all_costs_final=true, checked_artifact_bytes=true and no reasons. Across all
four comparable baseline and four winner observations, min(B)=1304.25390
and max(W)=1303.56864; conservative gain is 0.000525403834330088
(0.0525403834%), below the 1% target and 3% stretch. This is a confirmed
small gain, not complete_no_gain or a global optimum claim.
The keeper closed at 1793231294.1836724 after 15632.557123661 s from the
inherited original start. Both main executor/keeper sessions returned exit0;
C04 manager and worker are observed no longer alive. All budget phases are
complete. The actual closed snapshot is 20261028T234846.804466Z, 31 attempts,
29 accepted records (26 qualified PPA plus two new Q and the charged failed
precheck), two preserved historical Q and zero analysis warnings. Local
preparation of the confirmed-winner physical input now uses the actual main
closure; the independent physical clock has not yet started.

2026-10-28 independent physical start: three actual inputs were prepared
and frozen in physical/control/frozen_contract.json: baseline_pilot,
confirmed_winner, baseline_repeat. The contract binds 40 producer sources,
the original golden, original-rule power grid, fixed geometry/pins and the
unchanged main contract. Main ledger/return/SDK evidence produced the unique
quiescent handoff; all admitted operations and five main phases are settled.
The fresh physical root on cadpc12 was observed absent and parent-writable.
The unique physical keeper started at 1793231726.0485556, deadline
1793253326.0485556, PID309/birth11273, in WSL boot
c23866cb-cf85-4a8a-89ee-1e1243c21ccb. This new clock follows actual main
closure; it does not resume or reset the former main owner/boot. Limits are
21600 s, three attempts, 7200 s per attempt and no automatic retries, with
the included 600 s owner reserve. Setup completed at 1793231802.6421583;
P opened at 1793231802.7049487 and physical_01_baseline_pilot was admitted.
The same operation's Innovus child is PID517175/start_ticks10740355 on
remote boot339a6482-7868-4e57-a006-95019d155dd4. Its actual startup log
shows v21.16-s078_1 and successful license checkout. Native flow, postroute
checks and original-to-postroute proof remain unqualified until the pilot
actually settles; no routed area or retention is claimed now.


## 2026-10-29 terminal physical result and final artifacts

The baseline pilot terminated at import, Innovus exit 1, with native TCLCMD-981 rejecting the output filename argument of write_sdc. No placement/CTS/route or final implementation proof ran. The frozen stop-on-failure/no-retry rule closed the physical comparison; winner and repeat remain unrun. Actual owner wall is 278.5575039386749 s, pilot complete-trial wall 198.69318401999996 s, native worker 161.1165033169964 s, Innovus stage 125.8761987350008 s, CPU 48.374433 s. All are finalized with no unresolved operation. The installed 21.16 command reference lists a positional file_name, so the exact API/runtime discrepancy is unresolved; no unverified repair or postroute result is claimed. Frozen producer sources remain unchanged. See docs/PHYSICAL_QUALIFICATION_GAP_R9_1.md and physical/final_disposition.json.

Final snapshot 20261029T001143.079879Z includes the terminal physical failure and main complete_below_target result. The six-page/two-column/10-point report final_r4, 13-slide editable presentation final_epoch2_r1 and terminal-synchronized two-page proposal were rendered and visually reviewed. A source/evidence copy and relocated offline replay, actual private commit/push and final ZIP readback remain the concrete delivery steps. Historical intermediate documentation was preserved under docs/status_history/20261029_before_terminal_delivery; documentation status does not alter frozen scientific identities or native outcomes.


The first relocated copy exposed absolute historical-ledger/physical-source paths and produced 13 reporting warnings; its incomplete result remains retained. A reporting-only resolver now accepts the original R9 root only from the owner-bound contract golden directory and still checks every original byte/hash binding. Undeclared roots, prefix collisions, traversal, changed copied files and an unbound contract are rejected; 24 focused analysis checks passed. A new independent full copy replay reproduced all four CSVs and four PNGs, including the terminal physical failure, with zero warnings. See validation/relocated_saved_evidence_replay_20261029.json. Frozen native producers, contracts, receipt identities and all native outcomes are unchanged.


## Actual private publication and independent delivery

Content commit be0b501fbbffe30ad1cca9c8b8b2f1b7dbe5b9b5 was normally pushed to the verified private work/r9-1-20261028 branch and confirmed by the actual remote ref. Only R9 was staged; all 4148 allowed files were present, with no protected or outside-scope path. Explicit negative ignored pathspecs caused git-add exit 1, but the permitted set was fully staged; no force-add was used. Actual logs and sanitized metadata are retained.

R1 independent package and ZIP completed: 8247 copied files, 8249 archive entries, 209438950 archive bytes. Key PDFs/PPTX, result tables, retained native fatal log and R8/R7 layout were read back. Replay from the actual packaged copy reproduced all four tables and four PNGs with zero warnings, valid owner ledger and physical source associations. Records: docs/publication/package_readback_R1_20261029.json and validation/package_relocated_replay_R1_20261029.json. Research remains complete_below_target / physical_unqualified; packaging adds no native result. A new sibling metadata-refresh export will include these actual delivery records without overwriting R1 or altering frozen sources.
