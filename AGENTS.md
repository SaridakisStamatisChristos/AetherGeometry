# AetherGeometry engineering instructions

## Mission and scope
Build a local-first, CPU-capable geometry research workstation and reusable Python kernel. Follow the Master Implementation Handoff as the normative contract. A–F is the initial release, G–L advanced expansions. Do not implement outside the active authorized campaign. Inspect current branch, HEAD, project instructions, license, CI and evidence ledger before changing files. Preserve unrelated work and do not modify neighboring repositories.

## Core rules
- Core-code-first: scientific kernel and data contracts before UI polish, CI closure and packaging.
- Reuse NumPy, SciPy/Qhull, Shapely/GEOS and trimesh through thin, tested adapters. No mandatory GPU, Blender, paid API, account or cloud runtime. No arbitrary project-supplied code.
- Explicit coordinate space, dimensional units, stable IDs, immutable inputs, operation versions and provenance. Never infer geographic distance from raw degrees. Preserve source bytes and report all lossy conversions.
- Exact signs classify represented inputs. Near-degenerate is not collinear unless predicate proves zero. Never silently perturb, snap, repair, weld or discard sites, mixed-dimensional results or holes. Numerical constructions are approximate unless separately justified.
- Distinguish invalid, empty, unsupported, degenerate, numerical failure and budget exhaustion. Keep execution status separate from evidence quality. Watertightness alone does not certify solid validity. Do not label algebraic volume physical volume without qualification.
- No fabricated results, benchmark claims, green CI, native integration or traces. Never claim renderer output is algorithm evidence. Nontracing backend animations are presentation-only.
- All external assets local, licensed and hashed; no hidden network during runtime. Preserve notices and verify actual dependency artifacts.

## Implementation protocol
1. Reconcile current HEAD and previous campaign ledger; identify authoritative next package and dependencies. Read relevant math, schema and acceptance contracts.
2. Implement smallest coherent production path and its tests; avoid empty scaffold or speculative enterprise infrastructure. Keep numerical modules independent of UI and rendering.
3. Run focused tests, lint and type checks for affected packages. Use independent small rational/analytic oracles, property tests, adversarial fixtures and regression cases. Record concrete failures and minimize counterexamples. Fix earliest invalidated contract and rerun dependent gates.
4. Exercise CLI/SDK/UI parity and actual documented commands. On Windows use spawn-safe worker and native PowerShell installer; Ubuntu uses bash/venv. Use real browser and actual FFmpeg artifacts when qualifying those paths.
5. Keep evidence ledger per package: requirement, revision, files, test command, exit result, artifact reference, independent oracle/coverage, limitations and next action. OPEN/UNVERIFIED cannot become VERIFIED by presence of files. Do not weaken gates or suppress failing tests.
6. Run full matrix at integrated qualification or when cross-platform evidence is essential. Review exact candidate revision and every required gate before readiness claims. No tag/merge/publish/deploy without user authorization.

## Suggested commands (confirm actual pyproject and paths)
python -m pytest tests/unit tests/reference -q
python -m pytest tests/property tests/adversarial -q
python -m pytest tests/integration tests/browser tests/packaging -q
python -m build
python -m pip check
aethergeometry doctor
aethergeometry list-operations --json
Use configured lint/type check commands from the repository. Scope tests during implementation, final matrix on integrated candidate. Do not report commands as run unless actually executed.

## Public API and compatibility
SDK/CLI/HTTP use shared kernel. Keep schemas versioned and migrations atomic. Any API change requires corresponding schema/docs/tests and explicit compatibility record. Do not import external Aether projects by default. Native adapter capability verified only by real consumer round trip; neutral fixtures are not native integration evidence.

## Performance and safety
Bound allocations, workers, archives, file sizes and render budgets. Loopback-only studio, strict Origin/Host/token, safe paths and no arbitrary expression execution. Validate original input and numerical output before publication. Report actual hardware, baseline semantics, raw samples, validation coverage and memory. Optional accelerators must match CPU semantics and stay optional.

## Handoff
At stop report completed packages and actual evidence, open/failed/blocked gates, current revision, CI links if observed, residual risks, and exact next action. Do not resurrect superseded decisions or re-run unchanged failed actions. If user requests an expansion, preserve core compatibility and evidence.
