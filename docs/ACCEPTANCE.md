# A–F acceptance ledger — UCS-Pro R7

**Disposition: v1.0.0rc1 release candidate; integrated A–F candidate matrix passed, full v1.0 acceptance remains conditional.** The normative handoff is unchanged. The exact executable candidate `ae20e57b51901e10b37f6ae709221f8bb859942e` passed the integrated matrix. Version metadata and documentation change for rc1; main-branch verification must establish results for the new revision. No gate is closed merely because a file exists.

## Observed evidence

- [Scoped CI 47524748801](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47524748801): Ubuntu/Python 3.12, 76 passed, zero failed/skipped, one warning; compile, wheel and schema builds passed.
- [Target lock admission 47520972382](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47520972382): four successful Windows/Ubuntu interpreter lanes; twelve committed dependency locks.
- [Prior integrated run 47521559489](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47521559489): four lanes failed; observed browser section-visibility defect and wheel Header serialization defect. Repairs and regressions are in the current candidate. See [FAILURES](FAILURES.md).
- [Prior integrated qualification 47524769567](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47524769567): three lanes passed; the Linux OS-isolation assertion failed because sysfs was mounted from the host namespace. The harness was repaired without weakening isolation.
- [Final integrated qualification 47540469382](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47540469382): all four installed lanes passed, including 77 tests per lane, CLI and publication smoke, actual wheel audit and Linux OS-isolated Chromium. [Scoped verification 47540465000](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47540465000) passed. [Recorded final evidence and raw benchmark samples](evidence/qualification-ae20e57.json).
- [Candidate file identity manifest](evidence/candidate-09f1bebb.json): actual Git blob object IDs and byte counts.

## Work-package evidence

VERIFIED below means the particular acceptance scope was exercised by the observed scoped suite; it is not cross-platform release certification. PARTIAL means implementation plus some tests exist, but specified evidence remains outstanding. All other hard acceptance criteria remain unwaived.

| Gate | State | Evidence and remaining work |
|---|---|---|
| A1 | PARTIAL | Core/studio wheel locks, capability probes; installed core-only verification passed on all four lanes. |
| A2 | PARTIAL | Typed objects, schema and rejection tests; all-variant round-trip and broader malformed-array cases outstanding. |
| A3 | PARTIAL | 729 exact orientation triples, cancellation witness, metamorphic checks; broader resource and extreme arithmetic evidence outstanding. |
| A4 | PARTIAL | Shared registry, SDK and CLI tested; installed CLI smoke passed; full independent parity coverage remains open. |
| A5 | PARTIAL | Immutable revisions, concurrency, fault injection, persisted history, stale and cancelled jobs, source bundle integrity; installed platform evidence passed; artifact lifecycle coverage remains open. |
| B1 | PARTIAL | 6,561 grid segment combinations, exact line relations and rounding fixtures; complete constructed-coordinate residual coverage outstanding. |
| B2 | PARTIAL | Analytic triangle and circle cases, 100 seeded construction adversaries, near tangent tests; branch replay and full residual evidence outstanding. |
| B3 | PARTIAL | Typed DAG, explicit affine/unit transformation, durable undo/redo; diamond invalidation and live degeneracy recovery evidence outstanding. |
| B4 | PARTIAL | Analytic square-hole, boundary and centroid checks, explicit point-on-surface; complete concavity/translation/empty fixtures outstanding. |
| B5 | PARTIAL | Overlay area identity and mixed dimensions, sampled membership, explicit snap/repair; full buffer error fixture outstanding. |
| C1 | PARTIAL | Exhaustive 512 grid subsets, exact containment, alias tests and real trace; complete trace replay and permutation evidence outstanding. |
| C2 | PARTIAL | Analytic triangulations, 100 seeded spatial adversaries, exact empty-circle checks; near-degenerate/backend-failure cases outstanding; 10k medium workload passed correctness but missed timing target. |
| C3 | VERIFIED | One/two-site, collinear/boundary/duplicate and outside-window cases; 100 seeded partitions, coverage and original nearest-site checks. |
| C4 | VERIFIED | 100 brute-force clouds, ties, radius zero, empty/k>n, source snapshot mutation and STRtree candidate false positive. |
| C5 | PARTIAL | Frozen sweep IDs and diagnostic retention; full comparative experiment replay and exported count parity outstanding. |
| D1 | PARTIAL | OBJ, ASCII/binary STL, explicit welding and source bundle test; all malformed/oversize and export round trips outstanding. |
| D2 | PARTIAL | Tetra/cube, open and reversed meshes, bow-tie vertex, 100 seeded analytic cases; triple-edge and complete adversarial evidence outstanding. |
| D3 | VERIFIED | Cube central/outside/coplanar/tangent/open-section cases; 100 seeded section cases and basis/reconstruction residuals. |
| D4 | PARTIAL | Twelve SVG/PNG scenes tested, no executable SVG; coordinate anchor and actual visual review outstanding. |
| D5 | PARTIAL | Frame manifests, actual trace vs presentation reveal, missing FFmpeg fallback; FFprobe smoke passed; interrupted export qualification outstanding. |
| E1 | PARTIAL | Loopback API security, stale revision, route blocking; Linux OS-level isolation passed; broader malformed API tests outstanding. |
| E2 | PARTIAL | Actual browser drag/undo/keyboard exercised by prior run; repaired integrated browser suite passed; construction and hole-edit evidence incomplete. |
| E3 | PARTIAL | Actual linked section view repaired, imported cloud spatial browser path added; browser suite passed; imported mesh controls and cancellation/pagination coverage incomplete. |
| E4 | PARTIAL | JSON/SVG/PNG real-run parity observed in prior browser run; added frames/browser bundle path; complete MP4/contrast/visual evidence pending. |
| E5 | PARTIAL | Twelve actual gallery operations and edited input regression tests; frozen source bundle and blank-to-publication browser test passed; complete per-gallery edit coverage outstanding. |
| F1 | PARTIAL | MIT selected with explicit owner authority; wheel lock and native installer evidence, actual notice extraction and CycloneDX inventory added; four candidate lanes passed; legal review of repackaged binaries remains outstanding. |
| F2 | PARTIAL | SDK, CLI, CSV/OBJ/STL/WKT/NPZ/neutral exchange, portable source bundles; installed CLI smoke passed; native neutral consumer compatibility remains unverified. |
| F3 | PARTIAL | Four candidate lanes green; Linux OS-level isolation verified. Windows page-route isolation is not OS-wide network isolation. |
| F4 | PARTIAL | 76 tests plus exhaustive and seeded subcases; small/medium benchmark implemented; medium samples recorded: 8/10 targets met, hull and Delaunay missed. Cold-start, 180-frame video baseline and UI latency still need observed evidence. |
| F5 | PARTIAL | README, license, notes, file manifest, exact candidate and failure lineage retained; all hard requirements and final visual/artifact inspections not yet closed. |

## R01–R14 claim ledger

R01 local runtime verified on Linux; Windows OS-level isolation unverified; R02 typed immutable data PARTIAL; R03 predicate semantics PARTIAL; R04 planar/graph PARTIAL; R05 spatial computation PARTIAL; R06 meshes PARTIAL; R07 scientific publication PARTIAL; R08 browser persistence PARTIAL; R09 SDK/CLI PARTIAL; R10 installed candidate matrix VERIFIED; RC metadata revision pending; R11 reproducibility/benchmarks PARTIAL; R12 neutral interoperability PARTIAL (native consumers outside this authorized campaign); R13 expansion deferred to G–L; R14 licensing/provenance PARTIAL (MIT and notices present, binary inventories verified; legal review distinct).

Assumptions: x86-64 Windows and Ubuntu, Python 3.11–3.12; bounded core domain; CPU-only renderer; external FFmpeg optional. No universal exact constructions, solid certification, native integration or comparative performance claim. G–L remain unimplemented and their complete specification is preserved. No neighboring repository changes. Owner approved regular merge as v1.0.0rc1; no full stable release or public release publication implied. No independent-provider certification is claimed.
