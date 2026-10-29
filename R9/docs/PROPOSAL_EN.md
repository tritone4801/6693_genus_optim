# Budgeted Equivalence-Checked RTL and Synthesis Co-Optimization in ASAP7

> Historical R9 seed proposal. The current revision is [PROPOSAL_R9_1.md](PROPOSAL_R9_1.md), which replaces the ten-pilot schedule with six pilots and the R9.1 catalog/qualification/completion protocol. This document's status statements describe its original preparation snapshot, not current execution.

**Shangqi Han · EECS E6693 · Revised project proposal · October 28, 2026**  
**Status:** Draft for a course scope update; instructor approval is not established. Native R9 Genus, Conformal, and Innovus runs completed: **zero**.

## 1. Problem and motivation

The project seeks at least **1% standard-cell area reduction**, with **3% as a stretch objective**, while preserving the complete SHA224/SHA256 implementation's external behavior, latency, throughput, and timing requirements. These are experimental objectives, not guaranteed outcomes.

The previous effort-only study observed approximately 0.064% improvement over its MMM reference. This motivates circuit-level changes. We ask whether a small portfolio of equivalent RTL implementations and synthesis recipes improves a strong baseline within workstation limits.

## 2. Prior work and project position

Cadence Genus already performs substantial datapath optimization, so additional effort does not necessarily create a different circuit [R05]. FIST demonstrates that small improvements over experienced manual tuning can matter, but its larger budget and physical parameter space do not predict this project's gain [R08]. HyBO highlights parameter interactions across synthesis and implementation; its multidimensional, multiobjective study motivates limited interaction experiments here, not immediate replication of a complex learning model [R09].

The implementation adopts the separation of configuration, evaluator, metrics, and search policy illustrated by ORFS AutoTuner [R10]. secworks supplies the reference RTL structure; OpenTitan provides a reference for an optional message-window alternative [R03,R04]. The contribution is a validated workflow and measured findings, without a claim of general machine-learning superiority.

## 3. Proposed method and fixed contract

The main portfolio preserves state boundaries and changes four binary RTL choices: grouping the five-operand compression sum, grouping the message-expansion sum, factoring Ch/Maj, and replacing indexed message-word selection with an explicit decoded form. Sixteen RTL combinations crossed with three synthesis recipes form **48 same-state actions**. All candidates originate from a hash-pinned, immutable original; the original remains the formal golden throughout.

The tool contract retains Genus 21.16-s062_1, Conformal 21.20-s200, and the selected ASAP7 7.5t v28 LVT/TT/NLDM views. Innovus remains the physical implementation tool, with its actual installed version to be recorded. The clock remains 1 ns, and the existing SDC, electrical limits, model identity, wrapper, reset, modes, and transaction behavior remain fixed.

An optional queue-based message scheduler changes internal state correspondence and requires separate full-top sequential-proof admission. Clock gating, retiming, new memory macros, relaxed timing, and reduced interfaces are excluded from the primary domain. Existing generated-clock checks and missing qualified physical scripts make clock gating additional flow development, rather than an immediately usable switch.

## 4. Baselines, search, and budget

The strong baseline is the smallest feasible area from **new original-RTL MMM, MME, and HHE runs**, followed by two additional runs of the selected recipe. Historical results remain reference evidence, not free training observations. HHE has a closely matched Genus21/SHA256/ASAP7 practice reference [R07].

Initial screening evaluates ten predeclared single-factor and interaction candidates using the selected baseline recipe. At most eight further trials explore useful combinations, recipe changes, or separately admitted queue candidates. Final confirmation reserves three fresh winner runs and one fresh baseline run. Selection and promotion depend on valid evidence, not merely a small reported area.

The synthesis/proof campaign has an **eight-hour owner cap** and **27 complete-trial cap**:

| Phase | Wall-time cap | Complete trials |
|---|---:|---:|
| Qualification | 1 hour | 0 |
| Strong baseline | 1.5 hours | 5 |
| Screening and refinement | 4 hours | 18 |
| Independent confirmation | 1.5 hours | 4 |

Use cadpc12, one native job, CPU affinity 0–7, eight Genus threads, and the existing Conformal thread configuration. Existing resource checks remain active. Synthesis, proof, and complete-trial caps are 1800, 900, and 3000 seconds. RTL prechecks count toward trial limits; both proof stages share the 900-second cap. Child, phase, and owner deadlines all apply; cleanup reserve is included. Historical runtime is only a planning estimate. Incomplete work and exhausted budgets remain explicit outcomes.

## 5. Verification and evaluation

Every promoted candidate requires original-to-candidate RTL equivalence and original-to-final-netlist equivalence. Candidate-to-its-own-netlist proof alone cannot validate an RTL change. Tool errors, proof unknowns, timeouts, and demonstrated inequivalence retain separate statuses [R06].

Local Icarus differential simulation checks full-wrapper outputs, SHA224/SHA256 known answers, multiblock operation, preload while busy, digest visibility, asynchronous reset, overlapping controls, and randomized bus activity. Its 24 RTL combinations comprise 16 same-state variants and eight optional queue variants; they are not 48 native synthesis results. Simulation is preliminary evidence, not formal proof.

Area is recomputed from mapped leaf cells and source Liberty areas. Setup feasibility, electrical coverage, source/constraint hashes, netlist identity, and actual costs accompany each result. Final gain uses a conservative minimum confirmed baseline area versus maximum confirmed winner area. Complete-trial wall time and owner elapsed time are reported separately.

A conditional **six-hour Innovus follow-up**, separate from the eight-hour campaign, first establishes the original baseline flow and then permits at most two promoted candidates. Actual cost is unknown; fixed-flow post-CTS/routed evidence is required before claiming physical area or hold closure. Unfinished physical validation is reported as such [R11].

## 6. Deliverables, risks, and scope revision

Committed deliverables are the prepared generator, finite action catalog, proposal policies, evidence interfaces, local regression records, a newly measured strong baseline, and a bounded native investigation with complete outcomes. The native commitments depend on successful access and qualification. The report will explain measured circuit changes, costs, and limitations even if the 1% objective is missed. Three-percent improvement, optional state transformation, and successful physical confirmation are stretch outcomes.

The principal risks are synthesis normalizing equivalent expressions, insufficient area headroom, proof difficulty, and unavailable physical-flow prerequisites. Bounded screening, immutable golden bindings, explicit admission, and phase deadlines address these risks without weakening correctness.

The October 28 user authorization supersedes the earlier fixed-RTL, three-BO-method emphasis at project-execution level. Equal-budget fairness is retained for any later Random-versus-structured-search comparison; that optional study is separate and currently disabled. Historical proposals and R7/R8 evidence remain preserved. L03 supports this project direction and the commit/stretch distinction; this draft does not imply instructor approval [R01,R02].

**References:** Source identifiers R01–R12 resolve to the original URLs, provenance, and applicability limits in `references.json`; adoption decisions are explained in `docs/RELATED_WORK.md`.
