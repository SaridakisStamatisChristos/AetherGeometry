# AetherGeometry — Master Implementation Handoff

**Wave III / 04 · Revision 1.0 · 2026-12-03**  
**Repository:** https://github.com/SaridakisStamatisChristos/AetherGeometry  
**Disposition:** implementation specification, not implemented software or release certification.  
**Predecessor:** AetherGraph handoff. **Successor:** AetherThermo.  
**Campaigns:** A–F initial release (30 subcampaigns); G–L research expansions (30 subcampaigns). Exactly 60 total.

## 1. Executive brief and product mandate

Build a local scientific geometry workstation and a separately importable computational geometry kernel. A researcher should be able to import points, curves, polygons and triangle meshes, construct geometrical objects interactively, run well-defined geometric algorithms, examine their numerical limitations, save a repeatable experiment and publish the exact geometry and its explanatory animation. A second Aether engine should be able to call the same geometry service without starting a browser. This is not a CAD replacement or a general solid-modeling system. Its differentiator is the combination of computational geometry, explicit numerical evidence, inspectable intermediate constructions, and scientific publishing. The product should teach what an algorithm computes, not merely display a visually persuasive answer.

The initial version targets an ambitious two-day engineering sprint, not a contractual deadline or evidence that the full release is already achievable. Favor thin, well-tested adapters around established libraries; do not write an entire geometry library or rendering engine from scratch. Core A–F must work without the research extras. Every release gate is conjunctive: a polished gallery cannot substitute for numerical validity, and a correct CLI does not substitute for the working studio. If the time budget is insufficient, report the exact unclosed gates and retain an honest release candidate rather than delete required acceptance checks. G–L are specified now, but implemented separately after the initial release qualifies.

### 1.1 User workflows

- **Construction laboratory:** open an empty plane, add free points, define a midpoint, perpendicular bisector, circle or intersection, then drag a free point and recompute its dependent nodes. Inspect coordinates, degeneracies and construction dependency graph. Undo and redo edits; save and reopen the same project.
- **Algorithm explorer:** import or generate a point cloud; run convex hull, Delaunay, clipped Voronoi, or nearest-neighbor queries. Select a face/site/edge to see input provenance and numerical diagnostics. Compare two algorithms on the same frozen input. Animate an actual educational hull trace or reveal the final triangulation with explicit presentation-only semantics.
- **Planar geometry engineer:** construct polygons with holes; inspect validity, boundary relations, areas and centroids; compute union, intersection, difference, symmetric difference, buffer and distance. Select an explicit precision grid if appropriate. Review any topology changes before publishing a new artifact; retain original inputs.
- **Mesh researcher:** import a local triangular OBJ or STL file, inspect connected components, boundary and nonmanifold edges, normals, area, signed volume where meaningful, and a planar slice. Export validated mesh data for physics or materials experiments. Avoid treating a closed-looking rendering as proof of a solid.
- **Scientific publisher:** prepare a figure showing the original geometry, computed result and diagnostic annotations. Export SVG, PNG, scientific JSON/CSV/NPZ, numbered frames and MP4 with manifest. Re-run the project without a network connection.
- **Developer:** install only the kernel dependency group where appropriate; call typed functions from Python, pass arrays and explicit coordinate units, get a result and evidence envelope. Run the same command headlessly on Windows and Ubuntu. Do not copy UI code or launch a local server for numerical work.

### 1.2 Hard requirements and evidence ledger

| ID | Contract | Initial owner | Required future evidence |
|---|---|---|---|
| R01 | Local-first, no paid API or mandatory cloud, Blender or GPU | A1,F1,F3 | Offline network-disabled end-to-end run |
| R02 | Typed geometry, units, immutable IDs, atomic versioning | A2,A5 | Schema and migration/recovery tests |
| R03 | Explicit robust predicate, degeneracy and precision semantics | A3,B1 | Exact rational oracle and adversarial tests |
| R04 | Usable planar geometry and construction graph | B1–B5 | Analytic fixtures and drag/undo/reopen tests |
| R05 | Hulls, Delaunay, Voronoi and spatial query | C1–C5 | Oracle, partition, incidence, nearest checks |
| R06 | Triangular mesh inspection and slicing | D1–D3 | Mesh topology and analytic slice tests |
| R07 | Scientific figures and meaningful animation | D4,D5,E4 | Render artifacts, trace semantics, ffprobe |
| R08 | Interactive editing, result inspection and persistence | E1–E5 | Browser tests exercising real computation |
| R09 | CLI, Python SDK and data export | A1,A4,F2 | Wheel-installed commands and parity tests |
| R10 | Cross-platform installation and qualification | F1,F3,F5 | Windows/Ubuntu actual matrix and installer smoke |
| R11 | Reproducible experiments, evidence, benchmark honesty | A5,E5,F4,F5 | Replay manifests, raw benchmark samples, gate ledger |
| R12 | Integration without duplication | F2,L1–L2 | Neutral interchange round trip, native compatibility when observed |
| R13 | Advanced capabilities isolated and qualified | G–L | Per-subcampaign evidence and final expansion CI |
| R14 | Licensing, source and dataset provenance | A1,F1,L5 | SBOM, notices, wheel/asset review |

All rows begin OPEN for implementation. This handoff's structural checks and executed reference arithmetic are separate evidence and cannot close any R01–R14 product requirement. No source modifications, PRs or release operations are authorized by this specification alone. The implementation session must inspect current branches, AGENTS.md, CI and repository license before choosing any integration path.

### 1.3 Non-goals and assumptions

No proprietary CAD kernel, BIM, parametric manufacturing tolerances, engineering certification, full constraint-solver sketcher, NURBS CAD, finite-element solver, photogrammetry, GPU-only renderer, GIS projection system, map-tile server, network analytics suite, automated theorem proving or arbitrary imported code execution. No claims of universal exact construction, topology preservation under arbitrary rounding, mesh repair that reconstructs ground truth, complete geometric algebra, or watertight 3D Boolean support in A–F. No STL unit inference; no geography interpreted as Cartesian meters. Generic 3D perspective viewing can be present without volumetric rendering. Optional 3D booleans and meshing are research expansions. Use permissive dependencies where feasible; project licensing is the owner's decision, and cannot be inferred from dependency licenses.

Assumption A-01: Python 3.11 and 3.12 x86-64 on Windows 10/11 and Ubuntu 22.04/24.04 are the initial support targets where the actual matrix can execute. A-02: browser UI via loopback, with no Node toolchain required for installed operation; local vendored JS assets are allowed. A-03: ordinary finite binary64 planar coordinates, explicit unit scale and moderate coordinate magnitudes constitute the primary computational domain. Exact predicates classify the represented numbers, not unknown physical measurements. A-04: FFmpeg and ffprobe are external tools needed only for MP4. A-05: advanced libraries may lack compatible wheels; probe and gate individual capabilities, not the whole core. A-06: target repository was inaccessible (404); no assertion is made that it does not exist. Reinspect before implementation. These defaults are reversible except for serialized coordinate semantics, which require migration and explicit versioning.

## 2. Existing software, evidence and ecosystem boundaries

### 2.1 Read-only repository observations

The GitHub connector retrieved the following README content on 2026-12-03. Blob identifiers are observed content SHAs, not independently verified commit HEADs or CI outcomes.

| Repository | Observation | Boundary |
|---|---|---|
| [AetherAtlas](https://github.com/SaridakisStamatisChristos/AetherAtlas) | README blob `f31d2d6ca3188e1277293f3bb964ed33397b8deb`; declares GEOS/PROJ, GeoJSON, cartography, geodesic measures, timeline and CPU Skia publishing | Atlas owns CRS, geographic measures, dateline/poles, historical layers and map presentation. Geometry owns local Cartesian computational geometry. |
| [AetherMathStudio](https://github.com/SaridakisStamatisChristos/AetherMathStudio) | README blob `94fe02105a8894d8d263d6b2aa25d944de7a403c`; mathematical scene model, 2D/3D geometry, topology, triangle centers, mesh seam diagnostics, plotting and animations | MathStudio owns broad educational scenes, calculus and symbolic math. Geometry owns general editable geometric topology, validated polygon/mesh operations, indexing and reusable services. |
| [AetherScholar](https://github.com/SaridakisStamatisChristos/Aetherscholar-) | README blob `cc6fcabb87811499c070bb6acc12594899ddab4d`; evidence notebook, source versions, JSON export | Scholar owns literature and claims; Geometry exports experiment results with evidence and references but does not manage a bibliography corpus. |
| AetherGraph, AetherGrid, AetherMolecule, AetherPhysics, AetherOptimization, AetherGeometry | README fetches returned 404 | Do not assume APIs or installed status. Use proposed interchange contracts and later inspect actual repositories; no changes to any neighboring repository. |

AetherGraph handoff in this conversation proposes graph topology and network algorithms. Convert mesh adjacency or visibility graphs via explicit vertex IDs and edge costs; do not duplicate large graph search or network science. AetherOptimization owns constrained optimization and advanced numerical solver services; geometry owns geometric feasibility and construction, not a duplicate general nonlinear optimizer. AetherGrid should own experiment orchestration and tabular interchange, not geometry computation. Physics owns time integration, collision response and conservation; Geometry supplies shapes, contact candidates, distance and boundaries only. Molecule and Materials own atomistic units, chemistry, periodic cells and material semantics; Geometry can return Euclidean hulls and meshes under explicit coordinate transforms without implying chemical bonding or physically meaningful surface area. AetherNumerics will own general numerical methods and error analysis; exact sign predicates remain geometry-specific. No mandatory circular dependencies. All integrations use artifacts or opt-in adapters, with independent CLI operation if neighbors are absent.

### 2.2 Technology selection and reuse

| Library / application | Role | Decision and constraints |
|---|---|---|
| NumPy | Typed arrays and vector operations | Core; float64 coordinates, int64 checked indices, no object-array input |
| SciPy `spatial` / Qhull | cKDTree, convex hull, Delaunay, Voronoi | Core; rank and duplicate checks; finite, original-coordinate verification; never silently joggle input |
| Shapely 2.1+ / GEOS | Planar predicates, overlays, STRtree, buffers, constrained triangulation where supported | Core planar backend; pin version and GEOS capabilities, validate inputs and outputs; distinguish empty and invalid |
| Python `fractions.Fraction` | Exact sign and small analytic oracle | Core small-input fallback and tests; not an unrestricted exact kernel; bound complexity |
| Matplotlib + Pillow | CPU vector/raster figures, text and camera-independent plots | Core publication path; bundled deterministic style and font licensing |
| trimesh | Mesh loading and analysis | Core mesh group or default wheel dependency; load with processing disabled; no silent welding or repair |
| FastAPI, Uvicorn, Pydantic | Local typed service | Studio extras; loopback only, same SDK engine |
| Browser Canvas/SVG, optional vendored Three.js | Interactive viewport and inspection | Canvas/SVG initial, projected CPU wireframe and triangle views; optional WebGL preview must not disable CPU path |
| Shewchuk predicates | Adaptive precision exact signs | G1 native optional after license review; compare to rational oracle |
| Manifold3D | 3D solid Boolean operations | I3 optional; explicit backend, no Blender fallback, validate manifold input, represent empty result |
| meshio | Scientific mesh exchange | I5 optional; reject unsupported elements and metadata losses |
| Gmsh | Mature meshing application | Advanced opt-in external bridge only after GPL/exception, version and distribution review; not core dependency |
| CGAL | Mature C++ geometry kernels | Research comparator or opt-in adapter only after package-specific GPL/LGPL/commercial-license review; avoid mandatory native build |
| GeoGebra, FreeCAD, QGIS, Blender, MeshLab, ParaView | Mature construction/CAD/GIS/modeling/visualization | Complement; do not reproduce full feature sets. Use neutral file interchange where semantics can be preserved. Blender never required. |

The dependency set favors binary wheels and a simple CPU path. A pure-Python implementation of general polygon overlay would impose large robustness risk for no product benefit. Conversely, GEOS double-precision topology and Qhull triangulation are not proof-grade exact constructions. Use an exact sign oracle for small cases and explicit validity/evidence contracts for approximate operations. Planar geometry may use precision snapping only by user choice; Shapely documents collapse and topology changes under precision reduction. SciPy documents omitted coplanar points and Qhull degeneracy; report them rather than claim every site was preserved. A native adaptive-predicate backend can be added when profiling shows exact rational fallback is costly. Do not confuse independent implementations with independent wrappers over GEOS/Qhull.

Authoritative references checked for this specification: [Shapely precision](https://shapely.readthedocs.io/en/latest/reference/shapely.set_precision.html), [SciPy spatial tutorial](https://docs.scipy.org/doc/scipy/tutorial/spatial.html), [Delaunay API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.Delaunay.html), [Shewchuk robust predicates](https://www.cs.cmu.edu/~quake/robust.html), [CGAL FAQ](https://www.cgal.org/FAQ.html), [Trimesh API](https://trimesh.org/), [Trimesh Boolean API](https://trimesh.org/trimesh.boolean.html). These are documentation sources, not a verified lockfile. Implementation must select supported stable versions, record wheel hashes and license metadata, and run tests on the exact selected versions. License indicators: NumPy/SciPy BSD-style, Shapely BSD-style with GEOS LGPL, trimesh MIT, Matplotlib PSF-derived, Manifold Apache-2.0 subject to actual artifact inspection; do not infer transitive licensing from these indicative names. Preserve relevant notices for distributed binary dependencies. Use source links and original artwork, no copied screenshots or unlicensed datasets.

## 3. Architecture, ownership and execution

```mermaid
flowchart TD
  U[Browser studio] --> API[Loopback API]
  C[CLI] --> S[SDK / application service]
  API --> S
  S --> M[Immutable project + construction DAG]
  S --> W[Bounded computation jobs]
  W --> K[Geometry kernel and registry]
  K --> P[Exact signs / construction math]
  K --> G[GEOS planar adapter]
  K --> Q[Qhull / cKDTree adapter]
  K --> T[Triangle mesh adapter]
  W --> V[Independent validation and diagnostics]
  V --> R[Result snapshot + evidence]
  R --> D[CPU display specification / export]
  D --> F[SVG / PNG / frames / MP4]
  R --> X[Neutral scientific interchange]
  M --> Z[Atomic local project storage]
```

### 3.1 Topology lock

Single repository, Python package `aethergeometry`, CLI `aethergeometry`, local static browser interface. A core service owns operation requests, result validation, persistence and artifact references; SDK and CLI share it directly, not via HTTP. HTTP routes are typed adapters. Numerical modules never import frontend, Matplotlib, FastAPI or external Aether packages. Rendering consumes immutable evaluated scene snapshots, not mutable raw widgets. Mesh processing is isolated from planar operations. Geometry types own stable object and vertex IDs; backend-specific indices stay inside adapters and must be mapped back. A construction evaluation service accepts a validated DAG and produces explicit node states; it never mutates upstream definitions. Numeric arrays are immutable by contract (copy or read-only ownership with tested aliasing). Use a simple operation registry with schema, supported dimensions/types, version, requirements, input size estimate, execution and validation. No arbitrary Python expressions or unrestricted plugin imports via project JSON.

Use a process worker for potentially long native computations; spawn-safe on Windows, no fork-only assumptions. Use `multiprocessing` spawn with importable worker entry and guarded executable startup, bounded queue, input hash and revision, parent-owned commit of results. Job states `queued/running/succeeded/failed/cancel_requested/cancelled/stale`; a cancelled native operation may be terminated in a dedicated child, but do not claim cancellation until process is reaped. Stale results never replace current state. Preview may be synchronous for cheap operations under a time budget; the same kernel path is used. Avoid global mutable GEOS or plotting state. Set BLAS thread policy per worker before import where practical, record effective settings, prevent oversubscription. Limit simultaneous compute jobs (default one or two) and memory estimates; reject or request a reduced workload rather than crash. A worker's partial output is private staging data, not a valid published run.

### 3.2 Repository structure

```text
AetherGeometry/
  pyproject.toml                  # package, entry point, extras, supported Python
  requirements-lock/              # platform/extra lockfiles + hash policy
  LICENSE                         # owner-approved license only
  THIRD_PARTY_NOTICES.md
  AGENTS.md
  CLAUDE.md
  README.md
  install.sh / install.ps1
  geometry.sh / geometry.ps1
  src/aethergeometry/
    __init__.py                   # public versioned SDK exports
    cli.py                        # CLI entry, no import side effects
    contracts/                    # enums, typed requests/results, tolerance policies
    kernel/                       # predicates, primitives, constructions, transforms
    planar/                       # GEOS adapters, validity, overlay, measures
    spatial/                      # point sets, hull, triangulation, Voronoi, indices
    mesh/                         # strict import, topology, measures, section
    research/                     # added only when G–L functions implemented
    operations/                   # registry, dispatch, original-input validation
    project/                      # schemas, revisions, serialization, migrations
    jobs/                         # worker lifecycle, cancellation, limits
    experiments/                  # templates, seeded generator, run orchestration
    render/                       # scene adapter, themes, plot and frame exports
    interchange/                  # neutral formats, provenance manifests
    studio/                       # API and packaged local HTML/CSS/JS
    examples/                     # editable packaged data, rights manifest
  schemas/                        # versioned JSON Schema and examples
  tests/
    unit/ property/ reference/ adversarial/ integration/ browser/ packaging/
  fixtures/                       # small independent oracles and data rights
  benchmarks/                     # workloads, scripts, reference baseline definitions
  docs/                           # contracts, ADRs, usage, release and evidence
  scripts/                        # audit, environment probe, offline wheelhouse
  .github/workflows/              # scoped, cross-platform, release, optional extras
```

Batch topology: A establishes contracts, storage, SDK, evidence; B planar; C spatial; D mesh and renderer; E integrates UI; F packages and qualifies. Future G robust/kernel extensions; H constrained triangulation and geometry applications; I mesh/solid engineering; J advanced spatial/dynamic/3D; K scientific integration and authoring; L performance and qualification. Do not add a nominal module for an unimplemented feature just to satisfy this tree. Future folders are planned boundaries. Maintain ledger entries per subcampaign with files, required tests, actual commands, exit code, revision, artifacts, open obligations and failure lineage.

## 4. Mathematical and scientific contracts

### 4.1 Domain and numeric policy

Coordinates are finite real values represented as IEEE binary64 unless a specific exact rational oracle input is declared. Units: `unitless`, `m`, `mm`, `cm`, `um`, or explicit SI scale with named label; a dataset has one coordinate space, dimension and scale. Transform only via an explicit affine map and unit conversion. For affine maps preserve orientation sign only when determinant is positive; reflection changes sign, zero determinant may reduce dimension and must be surfaced. Import lon/lat into the Cartesian kernel only through an explicit external projection with provenance; raw EPSG:4326 values must not produce area in m². Geometry attributes may contain finite JSON scalars; never store NaN or Infinity as JSON numeric tokens. Unbounded geometry requires a tagged semantic type, not arbitrary enormous coordinates. Empty, missing, invalid, degenerate, unsupported, numerical failure and budget exceeded are distinct states.

Default release domain for interactive examples: 2D/3D Cartesian coordinates of magnitude ≤ 1e9 in declared units, input count ≤ configurable caps. This bound is a resource/safety default, not a theorem guaranteeing stability. Use translated local origins and normalized scale for conditioning where necessary; persist transformation and verify original coordinates. Do not translate with floating-point cancellation and then claim exact signs for the original points: exact oracle converts original binary64 values first. Compute local length scale `L` from bounding-box extent or explicit domain scale; do not use distance from world origin as tolerance scale. For a quantity of dimension k use `abs_tol_k + rel_tol * scale_k` where scale_k is physically meaningful (e.g. L^k) and report it. Example default `rel_tol=1e-9`; absolute tolerance in declared units is an explicit setting, not a universal epsilon. Bounds on normalized determinant residual and data validity are not the same as topological equivalence. Classification of exact predicates has no tolerance; near-degenerate diagnostics may coexist with a nonzero exact sign. User-selected merge/snap tolerance changes geometry, so preserve source and quantify effects. Use `math.hypot`, stable dot products, `math.fsum`/compensated accumulations when justified; never square huge values without scale guards. Avoid comparing a dimensionful determinant to a dimensionless threshold.

### 4.2 Predicates, intersections and constructions

For planar points `a,b,c`, orientation is sign of `(bx-ax)(cy-ay) - (by-ay)(cx-ax)`. Return `LEFT/RIGHT/COLLINEAR` in y-up Cartesian space. A fast approximate determinant is not a certified sign unless an error-bound filter is proven valid for the exact arithmetic path; A–F may use exact `Fraction.from_float` directly for bounded pedagogical predicates and an approximate estimate only for display. In-circle predicate uses the translated determinant of rows `[x-dx,y-dy,(x-dx)^2+(y-dy)^2]`, normalized by the orientation of abc, with a degenerate triangle returning undefined. For bounded input, rational determinant gives a separate oracle. A–F only need incircle for verification; production triangulation delegated to Qhull. G adds fast adaptive signs and independent comparisons. Exact rational arithmetic on binary floats does not infer ideal decimal quantities; input decimal strings may be explicitly stored as rational in oracle fixtures but are not the general project coordinate type.

Segments: closed endpoints, zero-length segment is a point. Use exact orientation and bounding boxes for intersection classification, with typed result `none`, `point`, `overlap_segment`; nonparallel intersection coordinates are constructed rationally from exact input in the small kernel then rounded with recorded residual. Collinear overlap selects shared interval along the dominant nonzero axis; touch is a point. Parallel distinct lines have no intersection, coincident lines infinite solutions, not an arbitrary point. Infinite lines represented by a point and nonzero direction, normalized only for approximate operations. Circle center plus finite nonnegative radius, zero radius point; classify line-circle and circle-circle tangency via exact squared-distance comparisons for represented values where possible, then compute points stably. Negative radicand from a near-tangent approximate computation may only be clamped if classification and error bound justify it; else return numerical failure. Coincident positive-radius circles have infinite intersections. Choose construction branch by explicit side/ID and stable ordering, not whichever branch is nearest cursor after reload. Midpoint, projection, perpendicular and angle bisector require declared domain; angle between nonzero vectors via atan2 of cross magnitude and dot. Zero vector and opposite rays for ambiguous bisectors are explicit degenerate cases. Circumcenter from a nonsingular 2x2 linear system, with residual check of three equal radii; no result for collinear points. Triangle incenter from side-length-weighted vertices; degenerate triangle rejected. Barycentric coordinates satisfy sum one and reconstruction, with containment including boundary only by explicit policy. Derived nodes carry input revision, operation parameters, dependency IDs and status. Downstream of invalid nodes is blocked; stale previous values visible only if labeled stale and never used for fresh computation.

### 4.3 Polygon, topology and Boolean geometry

Canonical planar polygon: exterior ring and zero or more holes, each with at least three distinct finite points; schema uses implicit closing edge, adapters close exactly once. Normalize ring orientation outer CCW, holes CW only after validation; do not assume orientation establishes validity. Polygon validity includes no self-intersection, appropriate hole containment and boundary contacts per GEOS model, no crossing interiors; reject invalid input with reason and location if available. A closed polyline is not automatically a valid polygon. Multipolygon topology requires backend validation. Preserve mixed-dimensional results from intersection (e.g. edge or point) rather than discard them as zero area. Set-theoretic predicates `contains`, `covers`, `touches`, `intersects`, `within` preserve DE-9IM distinctions. Boundary points may be covered but not contained. Distance is nonnegative minimum Euclidean distance; empty input returns undefined not 0; point-on-surface differs from centroid which may lie outside concave geometry or inside holes. Shoelace signed area `0.5 Σ cross(v_i,v_{i+1})`; use translated coordinates and robust accumulation. Polygon centroid via cross-weighted ring moments, subtract holes consistently; zero area undefined. Perimeter includes hole boundaries. Boolean identity `area(A∪B)+area(A∩B)=area(A)+area(B)` for valid planar regions, tested within declared dimensional tolerances. Difference need not commute. An explicit grid precision operation records source/result geometry, grid, validity, area and component/hole changes; collapse is not silently discarded. GEOS `make_valid` is an explicit repair, may return lines/points/multi; report type changes and never overwrite source or promise original intent. Buffer approximates arcs with declared resolution and join/cap semantics, and negative buffers can collapse. Distinguish morphology from exact circular geometry. Nearest point may be nonunique; return a valid minimizer and report tie policy rather than falsely claim uniqueness.

### 4.4 Point sets, convex hull, Delaunay and Voronoi

Point set stores stable site IDs and coordinates; exact coincident coordinates may be deduplicated for computation with a many-to-one map and declared stable representative (lexicographically smallest ID). Do not merge near duplicates by tolerance unless asked. Hull dimension is rank of affine span under declared classification. A–F 2D hull supports empty, point, segment, polygon; monotone chain on sorted unique points with exact orientation is appropriate for a bounded educational trace, SciPy is a production comparator. Remove collinear interior boundary points under strict-vertex policy, optionally show them as input markers. Hull must contain every input, ordered polygon convex, each hull vertex from input, no false vertices from perturbation. For 2D full-rank Delaunay use SciPy/Qhull with fixed documented options, reject failures or omitted unexpected sites; no silent QJ joggle. Canonicalize orientation and IDs of triangles, not specific diagonal choice for cocircular sets. Validate positive triangle area, indices, adjacency edge incidence, sum area equals hull area, no interior overlap for bounded validation, and empty open circumdisk for independent small cases. Cocircular cases can admit multiple correct triangulations; validate invariants rather than equality to one triangulation. For large inputs avoid O(n²) validation by documented sampling and local neighbor predicates; state scope and never promote partial validation to exhaustive proof. Computational geometry algorithms depend on the input conditioning; report backend errors and residuals.

Voronoi cell for site p inside explicit rectangular window W is `{x∈W: ||x-p||² ≤ ||x-q||² for every q}`. Bounded reference implementation clips W by bisector half-planes for every other unique site (small n, O(n³) conservative worst-case operations if polygons grow linearly). Use translated formula `2(q-p)·(x-p) ≤ ||q-p||²`, avoiding cancellation from large squared absolute coordinates. Correct clipping handles one site, two sites, collinear and cocircular sites, duplicate aliases, window boundaries and site outside W; if initial release restricts sites to window, reject outsiders explicitly (selected default: require all sites inside closed W). Compute and validate area coverage, disjoint interiors, site coverage, nearest-site condition at vertices; shared boundaries can belong to both. Mark clipped edges as window edges, not true finite Voronoi edges. Unbounded Voronoi objects use tagged rays in advanced campaign, not sentinel points. Delaunay duality not one-to-one at cocircular degeneracy. Initial implementation capped at 256 unique sites for full half-plane clipping; expand only after benchmark and validation. cKDTree nearest queries return distance and stable IDs; exact mode `eps=0`, ties resolved by collecting candidates in conservative radius then comparing distances under documented rule (exact squared Fraction for bounded tie set if strict identity requested). Use explicit `k`, radius inclusive, missing neighbor tagged rather than infinity index; enforce k≤n or define shorter output (choose shorter). Spatial index immutable snapshot; updates rebuild or version index, never mutate backing arrays. STRtree returns envelope candidates, exact predicates as second stage; no claim bounding box is exact intersection. Distance metrics are Euclidean unless request explicitly selects supported alternatives; no toroidal metric in core.

### 4.5 Triangle meshes and 3D

Triangle mesh is `vertices[N,3]` and `faces[M,3]` indexed zero-based. Validate finite data, index range before casting, distinct face indices, nonzero geometric area per face, duplicate faces and isolated vertices separately. Do not silently process import (trimesh `process=False` or equivalent), repair or weld without an explicit operation. Keep vertex/face ID mapping through import; STL inherently duplicates vertices per triangle, so require explicit exact-weld option for topology/solid diagnostics; distinguish input facets from derived indexed mesh. OBJ may have normals/UV/materials unsupported by core; reject unsupported topology or report loss and preserve original source. Mesh area is sum `0.5||cross(b-a,c-a)||`. Undirected edges from face indices give incidence: one incident face boundary, two potentially manifold, >2 nonmanifold. Orientation consistency checks directed edge cancellation, and vertex links detect bow-tie/nonmanifold vertices. Edge counts alone do not prove embedded solid: self-intersection, nested shells and winding require independent checks. Euler characteristic `V-E+F` on declared active complex excluding isolated vertices unless explicitly included; connected components via face adjacency and separate vertex connectivity semantics. For closed consistently oriented embedded shell, signed volume `Σ dot(a,cross(b,c))/6`, preferably relative to local reference origin; translation invariance relies on closed oriented faces. Do not compute physical volume for open, nonmanifold, self-intersecting or unknown-validity input; expose raw algebraic signed volume with `unverified_solid` diagnostic if useful. Core qualifies analytic fixtures and limited embedded checks; do not claim general solid proof. Negative signed volume indicates orientation issue, not automatically fix. Mesh centroid of volume restricted to verified applicable shells; surface centroid weighted by triangle areas. Normals undefined for zero area; normalize with stable norm.

Plane section uses `n·(p-o)=0` with normalized nonzero n. Compute signed distances in local coordinates; explicit plane tolerance in units. Handle crossing triangle (segment), tangent vertex (point), edge on plane (segment), coplanar triangle (polygon or explicit unsupported/coplanar collection; core returns coplanar faces separately). Merge coincident section segments only by ID or explicitly chosen geometric welding, reconstruct loops only when graph degree and closure support it. Report open chains, branch points, coplanar regions; no area from arbitrary open contours. Map section into orthonormal in-plane basis (right-handed w.r.t. n) with saved origin and basis. Cube midplane expected closed square; if triangles introduce extra collinear nodes, area invariant. 3D viewing projects meshes; screen picking uses the same camera transforms, selection is not a distance measurement unless unprojected and checked. 3D mesh boolean extension explicitly requires solid backend and verifies topology and volume identities for supported operands; surface intersection is not solid intersection. No physics response or solver coupling inside core.

### 4.6 Evidence and scientific result semantics

`status` is execution outcome (`ok`, `invalid_input`, `degenerate`, `unsupported`, `numerical_failure`, `budget_exceeded`, `cancelled`); `quality` is independent evidence classification (`exact_predicate`, `analytic_constructed`, `validated_numeric`, `approximate`, `unverified`, `not_applicable`). A result can be `ok` and `approximate`; it can never be called exact merely because it rendered. Validation fields specify checks, tolerance, actual residual, coverage (`exhaustive`, `sampled`, `not_run`), source backend and independent oracle if any. No circular verification via the same adapter alone. Use original inputs and compare structural invariants, not only reported success flags. Scientific uncertainty from measurement, precision rounding and backend algorithm uncertainty are separate. A failed gate does not produce a published normal result; save a diagnostic run, not fabricated geometry. Model canonicalization may reorder components, but preserve semantic IDs and source mapping. For serialization compare canonical data/hash where stable; cross-version and cross-OS float results compare with tolerances, not assumed bitwise identity.

## 5. Data contracts, API and operational semantics

### 5.1 Portable project model

Use JSON Schema 2020-12 as the committed transport contract, generated or cross-checked against the typed Python models. `additionalProperties: false` for normative objects; versioned extension namespace for non-authoritative metadata. IDs are strings, unique within the relevant collection, length ≤128, immutable once assigned; human labels need not be unique. JSON keys are UTF-8, numeric values finite, integer indices validated before allocation, booleans not accepted as integers. Reject unknown schema major versions. Migrations work on a copy, preserve source hash and report any loss; atomic commit only after validation. A project bundle is a directory or explicitly imported ZIP with manifest and relative paths; absolute paths, `..`, symlinks, archive bombs, executable attachments and external URLs are rejected. File data can be loaded explicitly by user action through a bounded import interface. No arbitrary path in a browser request; import via upload and export through a scoped download or explicitly approved destination in CLI.

Normative model families:

| Model | Required fields and invariants |
|---|---|
| `ProjectV1` | `schema_version`, `project_id`, `revision`, `name`, `space`, `objects`, `constructions`, `experiments`, `scenes`, `metadata`; unique object and experiment IDs; references resolve within revision |
| `CoordinateSpace` | `dimension` ∈ {2,3}, `kind=cartesian`, `unit`, `scale_to_si` if physical, `origin_note`; no implicit CRS conversion |
| `GeometryObject` | `id`, `kind`, `space_id` or project space, `data`, `source`, `attributes`; discriminated variants for point, segment, infinite line, circle, point_set, polyline, polygon, collection, triangle_mesh, section |
| `PointSet` | parallel `site_ids` and coordinates or explicit pairs; duplicates remain distinct until algorithm mapping |
| `TriangleMesh` | stable vertex and face IDs, coordinates/indices, optional attributes with defined vertex/face association; explicit asset hashes for external arrays |
| `ConstructionNode` | `id`, versioned `op`, `inputs`, `parameters`, `branch_policy`; acyclic dependency graph |
| `OperationRequest` | `op`, `op_version`, `input_ids`, `parameters`, `numeric_policy`, `budget`, `seed` when stochastic, `revision` |
| `OperationResult` | `run_id`, `input_hash`, `revision`, `status`, `quality`, `output`, `diagnostics`, `validation`, `backend`, `timings`, `artifacts` |
| `Scene` | `scene_id`, referenced object/run IDs, 2D camera extent or 3D camera, layer order, theme, annotation list, labels and optional frame-keyed timeline |
| `Experiment` | frozen requests, source object IDs/hashes, parameter sweep, seeds, expected invariants, scene references |
| `ArtifactManifest` | paths, MIME types, byte sizes, SHA-256, producing run and schema, source license, frame/fps where relevant |

Example valid shape for core project, with illustrative inline assets (implementation must produce a schema and test this example):

```json
{
  "schema_version":"1.0", "project_id":"geometry-demo", "revision":0,
  "name":"Square with a hole", "space":{"dimension":2,"kind":"cartesian","unit":"m","scale_to_si":1.0,"origin_note":"local origin"},
  "objects":[{"id":"p","kind":"polygon","data":{"exterior":[[0,0],[4,0],[4,4],[0,4]],"holes":[[[1,1],[1,3],[3,3],[3,1]]]},"source":{"kind":"synthetic","reference":"analytic fixture","license":"project example"},"attributes":{}}],
  "constructions":[],"experiments":[],"scenes":[],"metadata":{}
}
```

Arrays beyond a documented inline cap can be stored in non-pickle NPZ or NPY with manifest; validate dtype, shape, byte count and hash before memory allocation. CSV columns declare headers, delimiter, decimal separator and units, not guess locale; row IDs and explicit missing values preserved; malformed line gives row-number diagnostic. WKT/WKB are planar exchange only with explicit units and size caps. GeoJSON-like local shapes are not automatically RFC 7946 geographic objects; use native Cartesian JSON instead, and export actual geographic GeoJSON only through Atlas adapter with known CRS84 mapping. OBJ/STL imports require explicit unit selection, binary STL and ASCII STL validated, no external material/textures loaded without opt-in. JSON export of unbounded objects uses tagged line/ray types. Unsupported formats are rejected rather than lossy silently. Stable canonical JSON for hashes: UTF-8, sorted object keys, compact separators, finite numbers, documented treatment of `-0.0` and float normalization; semantic hashes are versioned, separate raw artifact SHA-256; do not claim RFC 8785 compatibility unless implemented and tested.

### 5.2 SDK and CLI contract

Public Python entrypoints (names frozen for v1 except documented compatibility changes):

```python
from aethergeometry import Project, NumericPolicy, OperationRequest, GeometryEngine
engine = GeometryEngine()
project = Project.load("example.geom.json")
result = engine.run(project, OperationRequest(op="polygon.measure", input_ids=["p"], revision=project.revision))
assert result.status == "ok"
print(result.output["area"])
```

`GeometryEngine.run` may return diagnostic results for domain errors; malformed programmer requests raise typed `ValidationError`, filesystem and cancellation errors documented. No global mutable singleton. SDK exposes typed functions `orient2d`, `intersect_segments`, `convex_hull`, `delaunay`, `voronoi_clipped`, `nearest`, `polygon_overlay`, `mesh_inspect`, `mesh_section` with shared validation. Input arrays are copied or treated immutable. Do not overload generic `distance` with implicit metric changes. Expose operation list and capability descriptor including backend versions, supported geometry kinds, limits and optional extras. `Project.load/save`, `Project.apply_edit(expected_revision, edit)`, `engine.render`, and `export_run` preserve revision identity. Support synchronous SDK plus explicit job handle for UI; no background daemon required for SDK.

Natural commands (implement these, then test actual installed wheel rather than only module import):

```bash
aethergeometry doctor
aethergeometry list-operations --json
aethergeometry new demo --template polygon-hole
aethergeometry validate demo/project.geom.json
aethergeometry run demo/project.geom.json --op polygon.measure --input p --out runs/measure.json
aethergeometry run demo/project.geom.json --experiment hole-overlay --out runs/overlay
aethergeometry render demo/project.geom.json --scene main --format svg --out figure.svg
aethergeometry animate demo/project.geom.json --scene main --fps 30 --frames 180 --out frames/
aethergeometry video demo/project.geom.json --scene main --fps 30 --frames 180 --out demo.mp4
aethergeometry import points.csv --format csv --unit mm --out points.geom.json
aethergeometry export runs/overlay --format npz --out geometry.npz
aethergeometry serve --workspace demo --port 0
aethergeometry benchmark --suite smoke --out evidence/benchmark.json
```

Port 0 chooses an available loopback port and prints actual URL; if explicit port conflicts, error or explicit alternative, not silent binding to public interface. Exit codes: 0 success, 2 usage/schema, 3 unsupported/invalid/degenerate operation if no valid diagnostic-only result requested, 4 I/O, 5 computation failure or budget, 6 verification failure, 130 user interrupt. Document each mapping; machine output JSON only with logs on stderr. No implicit overwrite except explicit `--replace`; new file writes temporary sibling then atomic rename, fsync where supported, previous manifest intact on failure. Long jobs expose progress by measured stage or completed items, never fake percentage. `doctor` checks Python and dependencies, optional backend availability and FFmpeg/ffprobe, confirms no GPU requirement and shows paths and versions without uploading data.

### 5.3 Local API and lifecycle

Prefix `/api/v1`. `GET /capabilities`, `GET /health`, `GET /ready`, `GET /projects/{id}`, `POST /projects` (create from template or validated JSON), `PATCH /projects/{id}` with expected revision, `POST /projects/{id}/imports`, `POST /projects/{id}/runs`, `GET /runs/{run_id}`, `POST /runs/{run_id}/cancel`, `POST /projects/{id}/renders`, `GET /artifacts/{artifact_id}`. Errors structured `{code,message,details,request_id}`, 400 malformed, 409 revision conflict, 413 budget/upload size, 422 invalid domain, 503 unavailable capability. Job endpoint 202 accepted with real job ID; no claim complete until committed. Validation responses preserve affected object IDs. Health = process alive, ready = workspace accessible and mandatory backend checks pass. No database or Redis necessary; atomic workspace manifests and bounded job registry. Use Origin and Host allowlist, per-session unpredictable token for writes, loopback bind by default, no permissive CORS; browser cannot access arbitrary local files or execute code. Cap request and output size, static CSP, no external scripts, sanitize labels and imported SVG metadata, escape text, no innerHTML with user data. Offline operation does not imply all local inputs trustworthy. No account system or multi-tenant infrastructure; this is a single-user local workstation. Tests must simulate cross-origin requests, malicious archive paths, malformed meshes and resource limits.

## 6. Interactive studio and visualization specification

### 6.1 Workbench design

Design a high-quality scientific instrument rather than a generic CRUD app. Desktop 1440×900 default: top toolbar with open/save/import, mode, run/cancel, undo/redo and export; left 260 px object/construction tree and operations palette; center responsive 2D/3D viewport with aspect-correct grid, axes, rulers, zoom/pan, fit and selection; right 320 px contextual inspector with exact/approximate status, input/output IDs, numeric fields, tolerance and backend; bottom collapsible diagnostics, data table, trace and timeline. On 1024×768 panels collapse without hiding essential controls; keyboard-only editing and labels. Do not require touch-only gestures or mouse wheel. Provide light and dark themes with accessible contrast; not every item a rounded card. Scientific mode favors neutral ivory/slate and distinct semantic colors: original geometry graphite, active selection blue, derived geometry teal, construction dependencies muted, invalid orange/red with symbols and text. Do not encode semantics solely by color. Show units in axes, consistent precision of displayed coordinates, full precision on copy, mathematical symbols with local fonts. Color palettes include color-vision-safe sequential/diverging ramps and a categorical palette; scientific legends state quantity, normalization and clipping.

2D interaction: pointer coordinates are converted via inverse view transform; snap-to-grid is opt-in and labeled as input edit, not display-only. Hit tests operate in screen tolerance without merging geometry. Drag preview updates affected DAG nodes at bounded cadence; committing pointer-up creates one undoable edit, and expensive operations queue instead of blocking. Layer locking only prevents UI edits, not a security guarantee. Undo/redo stores validated commands and revisions, not replayed unvalidated code. Every derived object references source and operation; selecting it highlights input and output, reports conditions and allows re-run. Show degeneracy markers (zero length, collinear, invalid ring), don't silently hide them. A side-by-side compare view freezes separate runs so differences are not confused with parameter changes. Data table virtualized or paginated, with stable IDs and row selection synced to viewport. 3D initial viewer may use CPU orthographic/projection wireframe and shaded triangle rendering, with orbit/pan/fit and near-plane clipping, perspective optional; depth and occlusion limitations documented. Section plane controls normal and offset, section overlay and 2D linked pane. A 3D browser preview using locally packaged WebGL is optional, not the reference export. Avoid full 3D CAD UI and time-consuming custom rendering architecture.

### 6.2 Publication and animation

Use a common scene contract for interactive preview and headless rendering; renderer need not share pixels with browser but must preserve geometric positions, layer semantics, labels, camera extent and source links. CPU reference Matplotlib Agg/SVG renderer. Equal x/y scale for geometric figures, axis-off only when appropriate and scale indicator present. Export defaults 1600×900 PNG, 1920×1080 video, 1080×1920 portrait, SVG vector for 2D lines/polygons/text and documented rasterization for complex 3D. Anti-aliasing and font fallback recorded, text sanitized; prohibit external href and script in export. Preserve closed rings/hole fill rules and geometry collections. Visually distinguish input dots, hull vertices and algorithm traces; line widths in display units not scientific lengths. Clipped Voronoi cells colored consistently by site ID; true vs clipped edges distinct. Show triangle circumcircles selectively, not thousands of overlapping marks. Mesh inspection: boundary edges orange dashed, nonmanifold edges red with labels, normals sparse with explicit scale; translucent overlay must not conceal defect. For distance or intersection show dimensioned annotations with declared units and labels. Plot error or residual versus tolerance on appropriate scale, including zero and undefined handled explicitly. No legend claims exactness unless result quality supports it.

Timeline integer frame domain `[0,N-1]`, fps rational or positive integer supported core (24/30/60); timestamp `frame/fps`; keyframes store frame ID and camera/parameter values. Discrete construction or topology events step, camera/continuous visual properties may interpolate. Do not interpolate two topologically distinct triangulations and call intermediate edges valid; either recompute at each parameter frame under budget or label cross-fade presentation-only. Educational monotone chain trace records actual push/pop steps and original point IDs, with explicit event index; Qhull/GEOS adapters that do not expose internal trace must use final-result reveal labeled presentation, never invent algorithm iterations. Event stream includes skipped/decimated events and count. Support playback, step, scrub, frame export, duration. Export numbered PNG frames atomically then FFmpeg with explicit frame rate, no network inputs, controlled arguments and ffprobe check frame count, dimensions and duration tolerance ≤ one frame. Missing FFmpeg: return explicit unsupported, retain frames and static exports. Cancelled render never publishes final MP4 as complete. Frame manifests record scene revision, camera, run hashes, renderer versions, fps and output hash. Avoid cross-platform bitwise pixel requirement; compare geometric anchors and visual regression under pinned fonts and renderer version, with documented perceptual thresholds and human inspection on actual outputs.

### 6.3 Editable experiment gallery

Every experiment contains input parameters, generated or bundled licensed source data, deterministic seed if used, actual operation calls, expected invariants, explanatory labels and a scene/timeline. No pre-rendered substitute. Include at least these twelve A–F examples:

| ID | Experiment | Editable parameters / check |
|---|---|---|
| EX01 | Orientation and near-collinearity | drag c; exact sign and magnitude distinction |
| EX02 | Triangle centers | vertices; circumcenter residual, incenter distances |
| EX03 | Line/circle intersection | radius, line angle; tangent/none/two states |
| EX04 | Polygon with hole | ring positions; area 12 and centroid (2,2) baseline |
| EX05 | Overlap and set operations | translation; areas and mixed-dimensional boundary contacts |
| EX06 | Convex hull trace | seeded points; every point covered, hull convex |
| EX07 | Delaunay and cocircularity | sites; valid alternative diagonals, sum area |
| EX08 | Clipped Voronoi partition | sites and box; coverage, site inclusion |
| EX09 | Nearest-neighbor search | query and k; brute force comparison |
| EX10 | Invalid polygon and explicit repair | bow-tie vertex edits; source preservation |
| EX11 | Tetrahedron and cube inspection | scale; area and signed volume analytic values |
| EX12 | Plane slices through cube | plane offset; central section area 1, outside empty |

G–L add at least one actual editable experiment per major algorithm family, named in work packages. Demonstrations use original synthetic datasets where feasible; imported third-party examples require source/version/license/hash and explicit rights for redistribution. Do not present synthetic spatial data as measured data. Scientific validation scene must be linked to numerical result, not a manually drawn illustration.

## 7. Campaign execution discipline

Each subcampaign below is a mandatory implementation work package, including expansion packages that are not in initial release. `Dependencies` are direct prerequisites, not a suggested reading order; transitive closure is implied. A–F can only depend on A–F. Within each campaign follow topological order; parallel work only on isolated files with conflict plan. For each package create or update an evidence ledger entry: requirements, affected files, acceptance tests, actual execution commands and statuses, revisions, residual limitations and artifacts. A–F release requires all 30 packages accepted; G–L requires all prior applicable packages plus all 30 expansions. Every listed gate is a future implementation obligation unless explicitly identified as executed reference calculation in section 10. Tests must exercise production paths; no asserting a fixture constant in lieu of computing a result. Use small independent oracle checks, deterministic test seeds, adversarial fixtures, and differential tests with backend lineage. Acceptance tolerances refer to section 4 and may be tightened based on domain evidence, never weakened merely to pass. If a capability cannot be supported, preserve the requirement and mark it blocked or seek explicitly authorized scope change. Optional acceleration is optional to install but its advertised supported lane must actually pass its own tests before being marked complete.

### Campaign A — Foundation and scientific contracts

Initial release.

#### A1 — Repository and dependency admission

**Dependencies:** None.

**Implementation requirements:** Establish package entrypoints, stable core/studio dependency groups, Python compatibility, wheel lock strategy and dependency capability probes. Inspect actual HEAD and instructions; preserve existing functionality and license. Use NumPy/SciPy/Shapely/trimesh rather than implementing full native backends.

**Deliverables:** pyproject, capability registry, ADR stack selection, third-party inventory, smoke test.

**Measurable acceptance:** Clean venv imports kernel without browser/FFmpeg; list operations reports actual versions; absent optional extra yields unsupported, not an import crash; lock resolution on both target platforms is demonstrated in F1.

#### A2 — Typed geometry and numeric contracts

**Dependencies:** A1.

**Implementation requirements:** Implement strict discriminated object kinds, Cartesian unit scale, stable IDs, finite float and index checks, immutable array ownership and coordinate-size budgets. Define typed result status and independent quality tags. Reject unsupported coordinate-space conversions.

**Deliverables:** contracts package, JSON Schema v1, valid and invalid examples.

**Measurable acceptance:** Round-trip all core object kinds; reject NaN, infinity, bool-as-index, duplicate IDs, index overflow, ambiguous units and oversized input before allocation; mutate caller array after construction and prove snapshot unchanged.

#### A3 — Predicate and numeric policy foundation

**Dependencies:** A2.

**Implementation requirements:** Implement exact binary64-to-rational orientation, bounded exact determinant helpers, translated scale-aware norm/area routines and dimensionful tolerance diagnostics. Keep near-degeneracy warning independent of exact sign; specify fast approximation as noncertified unless proven.

**Deliverables:** kernel/predicates.py, numeric policy, rational fixtures.

**Measurable acceptance:** Exhaust all triples on 3×3 integer grid against integer determinant; reversal flips sign, translation by exactly representable offset preserves it; cancellation witness distinguishes float estimate from exact classification; excessive rational workload is rejected.

#### A4 — Operation registry and shared SDK

**Dependencies:** A2,A3.

**Implementation requirements:** Implement versioned operation specifications, validated input resolution, resource estimates, typed dispatch and results. Expose synchronous Python API and CLI foundations; unsupported operations cannot pretend to succeed. Separate numerical core from rendering and HTTP imports.

**Deliverables:** operations registry, SDK exports, CLI parser, typed errors.

**Measurable acceptance:** Discover each registered method and schema; unknown op/version errors deterministic; run orient2d through SDK and CLI on same project with equivalent semantic output; dependency import test shows kernel does not require server or renderer.

#### A5 — Project revisions, manifests and execution lifecycle

**Dependencies:** A2,A4.

**Implementation requirements:** Build canonical serialization, immutable object revisions, atomic save/load and migrations, source/asset hashing, bounded spawn-safe jobs and stale-result prevention. Reject path traversal and archive abuse. Use per-run staging and append evidence only after validation.

**Deliverables:** project storage, job state machine, manifests, recovery tests.

**Measurable acceptance:** Round-trip example project; concurrent edits with same expected revision yield exactly one success; injected write failure leaves old file intact; stale job cannot publish current result; malicious ZIP and over-budget arrays rejected; cancel and reap child on Windows and Ubuntu in F3.


### Campaign B — Planar primitives, construction and Boolean geometry

Initial release.

#### B1 — Primitive relations and intersections

**Dependencies:** A3,A4.

**Implementation requirements:** Implement point/segment/line types, exact segment intersection classification and rounded rational point construction, point projection and distances. Distinguish finite segment, infinite line, zero-length point, overlap and infinite solutions.

**Deliverables:** kernel primitives, result variants, test cases.

**Measurable acceptance:** All integer-grid segment pairs in bounded fixture compared to rational oracle; crossing, shared endpoint, overlap, disjoint, zero-length, parallel and coincident cases correct; every constructed point satisfies original segment residual and range checks; no tolerance changes exact classification.

#### B2 — Circle and triangle constructions

**Dependencies:** B1.

**Implementation requirements:** Implement midpoint, perpendicular bisector, circles, line-circle/circle-circle intersections, barycentrics, circumcenter and incenter. Stable root calculation and branch IDs; distinguish none, tangent, two and coincident, guard ill-conditioned constructions.

**Deliverables:** construction operations and analytic examples EX01–03.

**Measurable acceptance:** 3-4-5 triangle center/radius fixtures; tangent and coincident circles, radius zero and collinear triangle tested; barycentric reconstruction and sum checked; near tangent classification does not silently clamp unsupported radicand; branch repeatability on save/reopen.

#### B3 — Construction DAG and transformations

**Dependencies:** A5,B2.

**Implementation requirements:** Validate dependency DAG and operation signatures, incremental recomputation with explicit stale/blocked states, affine transforms with unit conversion and determinant diagnostics. Store stable branch selection; immutable edit transactions and inverse edits.

**Deliverables:** construction service, transform module, edit commands.

**Measurable acceptance:** Reject cycles and missing references; diamond DAG recomputes affected nodes once and unrelated nodes zero times; drag through collinearity blocks descendants then recovers; reflection reverses orientation; singular transform explicit; undo/redo restores semantic object values and unique monotone revision.

#### B4 — Polygon validation and measures

**Dependencies:** A3,A4,B1.

**Implementation requirements:** Implement strict ring validation, geometry collections, GEOS validity reasons, area/perimeter/centroid, contains/covers and distance with empty semantics. Compare independent shoelace and hole subtraction on bounded fixtures; handle local units and closure.

**Deliverables:** planar adapters, diagnostics, EX04 and EX10 inputs.

**Measurable acceptance:** Square-hole area 12 and centroid (2,2), boundary point covered not contained; bow-tie rejected, holes outside rejected, empty distance undefined; translations preserve area within tolerance; ring order reversal does not change unsigned measure; concave centroid may be outside.

#### B5 — Boolean overlay, buffering and explicit repair

**Dependencies:** B4,A5.

**Implementation requirements:** Expose union, intersection, difference, symmetric difference, buffer, explicit make-valid and precision snapping. Preserve lower-dimensional results, input source hashes, grid policy and topology-change report. No auto repair, no hidden snap or buffer(0).

**Deliverables:** planar overlay registry, repair diagnostics, EX05/EX10.

**Measurable acceptance:** Rectangle overlap identity and edge/point touch; empty result typed; snap-collapse logged with changed dimension, invalid input rejected unless repair explicit; check valid outputs and sampled interior membership against original operands; buffer approximation resolution reported and compared to analytic circle tolerance.


### Campaign C — Point sets, triangulation and spatial indexing

Initial release.

#### C1 — Point cloud and convex hull

**Dependencies:** A3,A4,B1.

**Implementation requirements:** Build stable site IDs, exact duplicate alias mapping and rank classification; implement bounded monotone-chain hull with actual push/pop trace, optional Qhull production adapter. Preserve collinear boundary points as separate source markers.

**Deliverables:** spatial point-set/hull, EX06.

**Measurable acceptance:** Empty/singleton/collinear/all duplicates produce correct dimension; exhaustive subsets of 3×3 grid verify containment and convexity; hull vertices subset input; shuffled IDs yield equivalent geometry, stable alias map; trace replays final hull without invented steps.

#### C2 — Delaunay triangulation

**Dependencies:** C1,A3.

**Implementation requirements:** Wrap SciPy Delaunay with explicit options, unique-site mapping, orientation-normalized faces and neighbor incidence. Guard rank, omitted sites and Qhull errors; no automatic joggle. Validate hull area, simplex overlap on small inputs, empty open circumdisk using rational signs.

**Deliverables:** triangulation adapter, incidence validation, EX07.

**Measurable acceptance:** Triangle, square cocircular, collinear, duplicate and near-degenerate cases; allow either valid square diagonal; every accepted face positive and all unique sites used under core domain; compare rational incircle for bounded fixtures; backend failure not mapped to empty success.

#### C3 — Clipped Voronoi laboratory

**Dependencies:** C1,B4.

**Implementation requirements:** Implement bounded half-plane clip of rectangular window using translated bisector, duplicate aliases and explicit cap; optionally derive candidates from SciPy only if coverage still validated. Distinguish window boundaries and site membership.

**Deliverables:** Voronoi cells, provenance, EX08.

**Measurable acceptance:** One site fills window; two sites split symmetric box equally; collinear and boundary sites valid; duplicate mapping preserved; sum cell area equals window and pairwise interior overlap negligible; every vertex satisfies nearest-site inequalities; outside window rejected by initial contract.

#### C4 — KD-tree and spatial index

**Dependencies:** A4,B4,C1.

**Implementation requirements:** Wrap cKDTree and STRtree over immutable snapshots, nearest/k/radius and bbox candidates plus exact predicates. Define inclusive boundary, tie collection and stable IDs, index rebuild after edits. Keep integer indices private.

**Deliverables:** spatial index, query result schema, EX09.

**Measurable acceptance:** Brute force agreement for 100 seeded point clouds and queries including duplicate/equidistant sites, empty and k>n; radius zero exact duplicates returned; STRtree bbox false positive removed by exact filter; mutation of source array cannot change frozen result.

#### C5 — Spatial experiments and algorithm comparison

**Dependencies:** C1,C2,C3,C4,A5.

**Implementation requirements:** Build seeded synthetic cloud generators, frozen comparison runs and operation-level statistics; preserve seed, site mapping, backend/version and validation coverage. Report observed counts/time, not implied asymptotic improvement.

**Deliverables:** experiment templates, validation tables, EX06–09.

**Measurable acceptance:** Replay same generator and seed within pinned environment; compare independent hull and triangulation invariants; parameter sweep yields stable run IDs/order; failed degeneracy retained as diagnostic, not omitted; export data reproduces displayed counts and coordinates.


### Campaign D — Triangular meshes and scientific renderer

Initial release.

#### D1 — Strict triangular mesh ingestion

**Dependencies:** A2,A4,A5.

**Implementation requirements:** Implement bounded OBJ/STL ingestion, explicit units, vertex/face mapping and triangle-only validation. Use trimesh without silent processing, preserve raw bytes/hash. Explicit weld operation for STL duplicate vertices, report count and topology changes.

**Deliverables:** mesh IO, OBJ/STL fixtures, import reports.

**Measurable acceptance:** Import tetrahedron OBJ and ASCII/binary STL; reject invalid indices, NaN, zero area, huge counts and unsupported faces; raw STL topology differs from exact-weld result as documented; export preserves supported topology or declares loss; source never overwritten.

#### D2 — Mesh topology and scientific measures

**Dependencies:** D1,A3.

**Implementation requirements:** Compute edge incidence, vertex-link classification, winding, connected components, Euler characteristic, face/surface area and raw signed volume. Distinguish algebraic volume, verified embedded shell and unverified solid; do not infer solid from watertightness.

**Deliverables:** mesh inspector, topology result, EX11.

**Measurable acceptance:** Tetrahedron V=4 E=6 F=4 χ=2, area and volume analytic; open face boundary edges, reversed face winding, three-face edge and bow-tie vertex detected; translation of closed shell preserves raw volume; unverified solid never exported as certified physical volume.

#### D3 — Plane–mesh section

**Dependencies:** D2,B1.

**Implementation requirements:** Implement signed distance and triangle-plane intersections, typed point/segment/coplanar face results, explicit in-plane basis and optional deterministic exact/declared weld of section vertices. Identify closed loops, open chains and branch nodes.

**Deliverables:** mesh section, 2D section result, EX12.

**Measurable acceptance:** Unit cube center plane gives square area 1 after valid loop assembly; outside plane empty; tangent vertex and coplanar face explicit; open mesh yields open chain not area; orientation and basis orthogonality residual checked; section coordinates reconstruct original points.

#### D4 — Scientific display specification and CPU render

**Dependencies:** B3,B5,C5,D3.

**Implementation requirements:** Implement immutable scene model, 2D equal scale viewport, polygon holes, points, segments, collections, mesh projections, layers, semantic styles, measured labels and linked diagnostics. Matplotlib Agg/SVG rendering with safe metadata, no external scripts.

**Deliverables:** render package, themes, scene schema, static exports.

**Measurable acceptance:** Export twelve scenes PNG and SVG; coordinate anchor test verifies equal scale and correct units; hole visibly unfilled and boundary errors distinguishable; SVG parsed, no executable elements; 3D projection has documented depth semantics and same mesh IDs.

#### D5 — Timeline and video pipeline

**Dependencies:** D4,C5,A5.

**Implementation requirements:** Add integer frame timeline, real monotone-chain events, parameter recomputation and presentation-only result reveal for nontracing backends. Headless frames and optional FFmpeg encode via argument list, manifest with hashes and ffprobe checks.

**Deliverables:** timeline renderer, animation commands, frame/MP4 samples.

**Measurable acceptance:** Render first/middle/last frames of EX06 and EX08 with deterministic frame state; trace replay final hull; topology event never interpolated as valid geometry; missing FFmpeg leaves frame export usable; interrupted export never publishes complete MP4; ffprobe verifies count/dimensions/duration.


### Campaign E — Interactive workstation and publishing

Initial release.

#### E1 — Local API and shell

**Dependencies:** A5,D4.

**Implementation requirements:** Expose loopback API, capability discovery, project and job endpoints, static local assets; implement app layout, health/readiness and secure upload/export scopes. No external CDN or public binding.

**Deliverables:** studio server, HTML/CSS/JS shell, API tests.

**Measurable acceptance:** Open UI in network-disabled browser, project loads, capability list genuine; reject foreign Origin/Host and missing write token, path traversal, oversized upload; stale revision 409; no raw path exposed; missing optional renderer not reported as full readiness failure unless required.

#### E2 — 2D construction and polygon editor

**Dependencies:** E1,B3,B5.

**Implementation requirements:** Interactive point creation and dragging, construction tree, polygon rings and holes, selection, zoom/pan, undo/redo, operation inspector. Debounce preview without stale commit; keyboard equivalents and units.

**Deliverables:** 2D viewport/editor, object tree, browser tests.

**Measurable acceptance:** Create triangle, construct circumcenter, drag through collinearity then recover; add/edit hole and run intersection; save/reopen and undo/redo preserve stable IDs and actual computation; keyboard-only editing path; no fake local-only values accepted as saved state.

#### E3 — Spatial and mesh laboratory panels

**Dependencies:** E1,C5,D3.

**Implementation requirements:** Add point import/generation, hull/Delaunay/Voronoi/index operations, linked data/viewport selection, mesh upload and section plane controls, diagnostics and job cancellation. Use CPU mesh viewer reference, optional browser acceleration only if supported.

**Deliverables:** spatial panel, mesh panel, job progress, inspector.

**Measurable acceptance:** Import point cloud and execute all four spatial methods via real API; select site highlights correct cell; import cube, change plane and verify section area; cancel long job and confirm no stale output; table pagination maintains selection IDs; resize to 1024×768.

#### E4 — Scientific publishing UI and timeline

**Dependencies:** E2,E3,D5.

**Implementation requirements:** Implement theme/layout editor, labels and scientific legends, playback/scrubbing, export dialog, accessible error messages and preview vs publication distinction. All exports invoke shared scene/render pipeline.

**Deliverables:** publish panel, timeline, artifact downloads, snapshots.

**Measurable acceptance:** User creates SVG, PNG, scientific JSON and frames via studio, checks same run hash as SDK; optional MP4 actual FFmpeg artifact; trace versus presentation labels visible; dark/light contrast and no clipped essential labels at tested resolutions.

#### E5 — Gallery and reproducible project workflows

**Dependencies:** E2,E3,E4,C5,A5.

**Implementation requirements:** Package all twelve editable examples, local source rights manifest, template creation, import/export project bundle and comparison workflow. Include concise tutorial, source diagnostics and reproducibility manifest.

**Deliverables:** examples, tutorial, project replay tests.

**Measurable acceptance:** Every gallery item opens and runs real computation; edit at least one parameter each and verify output changes or diagnostic; export/reopen bundle preserves hashes and IDs; offline e2e from blank workspace to publication; failed run visible, no canned result images.


### Campaign F — Initial release qualification

Initial release.

#### F1 — Installation, wheel and dependency qualification

**Dependencies:** A1,E1.

**Implementation requirements:** Provide PowerShell/bash installers, venv entrypoints, offline wheelhouse workflow and optional FFmpeg probe. Lock platform-specific transitive dependencies with hashes; license notices and SBOM; no admin requirement beyond user-selected system dependency installation.

**Deliverables:** install scripts, locks, wheel CI, notices.

**Measurable acceptance:** Fresh Windows and Ubuntu installation from supported Python; wheel installed outside source tree includes schemas/assets/gallery; offline wheelhouse install without network after preparation; missing FFmpeg diagnostic; license scan of actual artifacts; failed install does not falsely mark ready.

#### F2 — Headless API, interchange and documentation

**Dependencies:** A4,A5,D5,E5.

**Implementation requirements:** Complete SDK/CLI commands, CSV/JSON/NPZ/OBJ/STL/WKT import/export, neutral geometry/evidence bundles, documentation and examples. Prototype integration via contract fixtures, not imaginary neighboring API.

**Deliverables:** CLI docs, SDK examples, neutral schema, round-trip tests.

**Measurable acceptance:** Run all documented natural commands from clean cwd; semantic parity SDK/CLI/UI; archive hashes and units preserved; unsupported metadata losses rejected/reported; safe import of synthetic Atlas/Graph/Scholar-neutral fixture; native adapter remains unverified until actual consumer exercised.

#### F3 — Cross-platform functional verification

**Dependencies:** F1,F2,E5.

**Implementation requirements:** Run Windows/Ubuntu actual browser, worker and packaging integration; test offline runtime, cancellation, revision conflicts, corrupt project recovery and optional absence. Capture actual artifacts, logs and environment.

**Deliverables:** CI workflows, integration reports, screenshots, videos.

**Measurable acceptance:** Matrix for Python 3.11/3.12 across both OS families green on same revision; tested no-network mode; worker spawn/reap and interruption verified; browser evidence shows real operation output; no skipped mandatory gate counted as PASS.

#### F4 — Numerical assurance and performance baseline

**Dependencies:** B5,C5,D3,F2.

**Implementation requirements:** Execute independent reference suite, seeded property tests, fuzz malformed schemas, adversarial geometry and benchmark honest comparisons. Compare output semantics before timing, distinguish exhaustive and sampled validation.

**Deliverables:** reference runner, test reports, raw benchmark samples.

**Measurable acceptance:** All section 10 applicable core fixtures pass via actual kernel; at least 100 seeded adversaries per major family; no unexplained failures; publish timing/memory metadata for small and medium workloads; missed performance target disclosed and release blocked if mandatory budget violated.

#### F5 — Initial release evidence closure

**Dependencies:** F1,F2,F3,F4,E5.

**Implementation requirements:** Audit 30 initial packages, requirement and claim ledger, verify exact final revision, docs/install, packaging, licenses, release notes and residual limitations. Full CI only on integrated revision or targeted necessity during development.

**Deliverables:** release candidate, gate ledger, reproducibility bundle.

**Measurable acceptance:** All A1–F5 gate evidence observed and linked, no placeholder methods or hard failures; full matrix green at candidate hash; actual artifacts inspected; distinguish rc from tagged release and obtain authority for merge/tag/publish; G–L remain unimplemented unless separately authorized.


### Campaign G — Robust predicates and precision engineering

Advanced expansion; preserve A–F functionality.

#### G1 — Adaptive exact-sign backend

**Dependencies:** F5,A3.

**Implementation requirements:** Qualify Shewchuk-style robust orientation/incircle and optional 3D orientation/insphere via native wheel or safe wrapper, preserving sign conventions. Prove filter conditions or delegate to established implementation; no fast-math violating rounding assumptions.

**Deliverables:** optional native adapter, license record, exact oracle suite.

**Measurable acceptance:** Compare 10,000 seeded difficult bounded cases to exact Fraction determinant, including cancellation, permutation and near degeneracy; explicit exact sign labels only for supported numeric domain; native unavailable does not break CPU reference; test actual Windows and Ubuntu binaries if advertised.

#### G2 — Robust constructions and interval diagnostics

**Dependencies:** G1,B2.

**Implementation requirements:** Add exact rational line intersection result representation for bounded inputs, rational-to-float error bounds and conditioning metrics for circle/triangle constructions. Distinguish exact algebraic predicates from approximate irrational coordinates.

**Deliverables:** exact construction extension, conditioning report, examples.

**Measurable acceptance:** Exact line intersection at 1/3 represented as numerator/denominator and rounded with bounded residual; singular/near-singular cases labeled; no general exact irrational claim; compare 100 rational examples with independent symbolic formulas; serialize round-trip without loss.

#### G3 — Precision policy and topology change explorer

**Dependencies:** G1,B5.

**Implementation requirements:** Add snap-grid comparison experiment, topology-change visualization, overlay residual/area uncertainty reporting and explicitly configurable repair policies. Never silently choose precision to rescue a failed operation.

**Deliverables:** precision sweep, overlay comparison, topology change log.

**Measurable acceptance:** Thin rectangle collapse at coarse grid reported; grid 0 preserves ordinary float semantics; precision change never replaces input; repeated explicit snap idempotent on supported valid input; compare components/holes and area delta, not claim universal topology preservation.

#### G4 — Curve approximation and geometric error

**Dependencies:** G2,B3.

**Implementation requirements:** Support polylines from analytic circles/arcs and quadratic/cubic Bézier curves with adaptive subdivision and explicit chordal error contract. No full NURBS CAD; bound recursion and resource cost.

**Deliverables:** curve sampler, curve export, editable approximation demo.

**Measurable acceptance:** For circular arc compare maximum sagitta analytically; Bézier subdivision error uses documented conservative control polygon bound; tolerance monotonic refinement checked on fixtures; zero-length and cusp cases finite; budget exhaustion reported with achieved bound, not success at requested tolerance.

#### G5 — Robust kernel qualification

**Dependencies:** G1,G2,G3,G4,F4.

**Implementation requirements:** Integrate numerical improvements with existing core schemas and run compatibility, fuzz and metamorphic tests; benchmark exact fallback versus native only on equivalent signs. Preserve rejected cases and precision decisions.

**Deliverables:** G evidence ledger, comparative raw runs, docs.

**Measurable acceptance:** All G gates and core regression pass; 10k exact sign comparisons documented; failure reproduction and minimized witnesses retained; no claim exact construction beyond typed cases; optional native wheel qualification observed or capability blocked.


### Campaign H — Constrained planar meshing and computational geometry

Advanced expansion; preserve A–F functionality.

#### H1 — Constrained planar triangulation

**Dependencies:** G5,C2,B5.

**Implementation requirements:** Add constrained Delaunay polygon triangulation using Shapely/GEOS capability or licensed alternative; holes, boundary constraints and site inclusion policy explicit. Do not equate unconstrained Delaunay filtered by centroid to valid constrained triangulation.

**Deliverables:** CDT adapter, polygon mesh schema, hole demo.

**Measurable acceptance:** Square-hole triangulation covers area 12 without crossing hole; union symmetric difference below area tolerance; every required segment recovered as edge chain; triangle interior disjoint; reject invalid polygon and backend absence; no Steiner points unless explicitly reported.

#### H2 — Triangle quality and controlled refinement

**Dependencies:** H1,G4.

**Implementation requirements:** Compute min/max angle, aspect ratio with defined formula, edge length, circumradius ratio and quality histogram; add bounded refinement via approved mesher or deterministic conforming split with propagation. Stop on budget/quality limit, no impossible guarantee.

**Deliverables:** quality module, refinement controls, diagnostics.

**Measurable acceptance:** Equilateral triangle quality known, near-collinear triangle flagged; refinement preserves domain and constraint coverage, no hanging edges in conforming mode; verify quality metrics independent formula; unattainable target reports unmet quality with actual stats.

#### H3 — Polygon offset and geometric morphology

**Dependencies:** G3,B5.

**Implementation requirements:** Expose positive/negative offsets with join/cap and mitre limits, erosion/dilation sequence, approximate Minkowski sum for restricted convex polygons (vertex sums then hull) and explicit unsupported nonconvex cases.

**Deliverables:** offset/morphology operations, convex Minkowski demo.

**Measurable acceptance:** Unit squares Minkowski sum has area 4; translation covariance, commutativity for convex sum; negative offset may collapse; compare round buffer convergence against circle formula; report topology changes and approximation parameters, no hidden repair.

#### H4 — Visibility graph and geometric routing

**Dependencies:** H1,C4.

**Implementation requirements:** Build point/obstacle visibility graph with explicit closed/free boundary policy and segment clearance test. Use AetherGraph neutral exchange and standard shortest-path adapter rather than duplicate graph research; cap quadratic pair enumeration.

**Deliverables:** visibility graph exporter, route demo, geometric verification.

**Measurable acceptance:** Rectangle obstacle route length checked against corner path formula under permitted boundary-contact policy; blocked endpoints rejected; every segment verified against obstacle interiors; disconnected returns unreachable; edge weights declared Euclidean and IDs stable; no claim global path optimum outside polygonal visibility assumptions.

#### H5 — Planar meshing qualification and interchange

**Dependencies:** H1,H2,H3,H4,F2.

**Implementation requirements:** Export planar triangulations, regions, boundary IDs, units and optional tags via neutral scientific mesh schema. Test mesh domain verification and geometric graph contract; optional Gmsh adapter only after legal/build review.

**Deliverables:** mesh packet, adapter capability, H qualification report.

**Measurable acceptance:** Round trip triangle indices, boundary chains and region labels; no missing constraints; consumer-neutral graph fixture passes; Gmsh not silently required; all H fixtures, core regression and resource caps pass on supported platforms.


### Campaign I — Advanced meshes and solid geometry

Advanced expansion; preserve A–F functionality.

#### I1 — Advanced surface topology and repair proposals

**Dependencies:** G5,D2.

**Implementation requirements:** Detect vertex-link nonmanifold cases, component orientation, duplicate/degenerate faces and broad-phase self-intersection candidates with explicit narrow-phase limitations. Add reversible repair preview for exact duplicates and orientation propagation, no reconstruction guarantee.

**Deliverables:** topology diagnostics, edit diff and provenance.

**Measurable acceptance:** Nonmanifold vertex and crossing triangles fixtures flagged or explicitly unsupported; repaired duplicate removal maps all source IDs; invalid solid remains unverified; compare topology before/after, undo exact; no automatic filling holes or normal flipping without request.

#### I2 — Mesh measures and nearest surface queries

**Dependencies:** I1,C4.

**Implementation requirements:** Implement nearest triangle/point queries via acceleration structures with brute-force reference; signed distance only for supported validated closed surfaces under declared convention. Add surface/volume centroid and inertia for qualified uniform-density fixtures.

**Deliverables:** mesh proximity, measures, unit fixtures.

**Measurable acceptance:** Nearest point on triangle/edge/vertex compared to independent projection; unit cube centroid (0.5,0.5,0.5), inertia per declared reference; negative/positive sign convention tested inside/outside/boundary; open mesh signed distance undefined, no arbitrary sign.

#### I3 — Optional manifold solid Boolean engine

**Dependencies:** I1,I2,G3.

**Implementation requirements:** Integrate explicit Manifold3D backend, validate finite embedded manifold assumptions as far as supported and preserve input mapping/provenance; refuse ambiguous or unsupported solids. No Blender fallback. Verify output shell and set-volume relations on qualified cases.

**Deliverables:** solid adapter, capabilities, overlapping-cube example.

**Measurable acceptance:** Unit cubes translated by 0.5 along x: union 1.5, intersection 0.5, difference 0.5; disjoint and identical solids, tangent faces and empty output typed; reject open/nonmanifold input; output topology and volume residual checked; actual optional wheel CI required.

#### I4 — Mesh simplification and geometric fidelity

**Dependencies:** I1,I2.

**Implementation requirements:** Offer optional mature mesh decimation with target face count, explicit error sampling and topology safeguards; preserve original and attribute mapping where supported. Add mesh-to-mesh comparison with sampled Hausdorff estimate labeled lower bound unless certified.

**Deliverables:** simplification adapter, error visualization, provenance.

**Measurable acceptance:** Simple planar/cube fixtures remain within specified sampled distance; unsupported topology/attribute losses explicit; report actual face count, not guarantee exact target; compare bidirectional distances; reject if required boundary constraints violated; original bytes unchanged.

#### I5 — Scientific mesh export and solid qualification

**Dependencies:** I2,I3,I4,H5.

**Implementation requirements:** Add meshio formats with strict supported triangle/tetra types and field association, unit metadata sidecar; qualify mesh Boolean and repair families. Prepare optional CAD-neutral exports without claiming CAD fidelity.

**Deliverables:** mesh exchange, round-trip fixtures, I evidence ledger.

**Measurable acceptance:** Round-trip supported VTK/PLY or selected meshio format with indices/fields/units preserved; unsupported element types rejected; all I3 analytic solid tests pass if backend advertised; no mandatory Blender or GPU; independent verification limitations in report.


### Campaign J — Three-dimensional and dynamic geometry

Advanced expansion; preserve A–F functionality.

#### J1 — Three-dimensional point clouds and hulls

**Dependencies:** G5,C1,I2.

**Implementation requirements:** Add 3D rank classification, convex hull and hull surface meshes using SciPy/Qhull. Handle planar/linear degenerate clouds with explicit affine-subspace projection, preserve site mappings, validate half-space containment.

**Deliverables:** 3D hull service, rank diagnostics, cube cloud demo.

**Measurable acceptance:** Eight unit cube corners give hull volume 1 and area 6, all points inside; planar cloud returns dimension 2 not fake 3D volume; duplicate aliases retained; permutation invariance of geometry; no hidden joggle or invented faces.

#### J2 — Tetrahedral Delaunay and alpha complexes

**Dependencies:** J1,G1.

**Implementation requirements:** Wrap 3D Delaunay with original-coordinate orientation and incidence checks; alpha-complex experiment includes simplices according to documented filtration rule, optionally reuse GUDHI under license. No arbitrary reconstruction claim.

**Deliverables:** tetra adapter, alpha experiment, schema.

**Measurable acceptance:** One tetra has volume 1/6 and no extra sites; sum tetra volumes equals hull volume for small valid sets; cospherical alternatives permitted; filtration nested for increasing alpha under fixed convention; rank-degenerate case explicit; verify all small exact insphere signs.

#### J3 — Dynamic spatial indices and broad phase

**Dependencies:** C4,I2,G5.

**Implementation requirements:** Add versioned index rebuild/refit policy for moving points and bounding boxes, broad-phase collision candidates and optional hierarchical acceleration. Guarantee no false negatives in documented conservative bbox query domain, narrow-phase separate.

**Deliverables:** dynamic index, broad-phase API, moving cloud demo.

**Measurable acceptance:** Compare 100 seeded update/query traces to brute force for inclusive boxes; no false negatives; stale index version rejected; deletion and insertion round-trip; record rebuild cost and memory; no claim physics collision response.

#### J4 — 3D Voronoi and bounded cells

**Dependencies:** J1,J2,C3.

**Implementation requirements:** Expose bounded 3D Voronoi cell construction for small clouds using half-space intersections or qualified backend; require finite convex clip volume and robust interior-point feasibility, report lower-dimensional/empty cells.

**Deliverables:** 3D cell adapter, cell mesh, partition demo.

**Measurable acceptance:** Two sites in unit cube split volume 0.5 each; single fills domain; vertices satisfy nearest-site half-spaces; total volume coverage within tolerance, overlap sampled/checked by scope; failure to find interior point explicit rather than arbitrary cell.

#### J5 — Advanced geometry performance and correctness

**Dependencies:** J1,J2,J3,J4,I5.

**Implementation requirements:** Qualify 3D and dynamic methods with independent small oracles, stress degenerate clouds, versioned updates and memory limits. Compare native backend only on semantically matched outputs.

**Deliverables:** J verification, benchmark suite, docs.

**Measurable acceptance:** All J analytic fixtures and 100 seeded adversarial traces pass; coverage of alpha semantics documented; optional dependencies probe; no unbounded all-pairs allocation; exactness claim constrained to verified predicates; full core regression.


### Campaign K — Scientific experiments and publication authoring

Advanced expansion; preserve A–F functionality.

#### K1 — Scientific geometry parameter studies

**Dependencies:** F5,G4,H5,J5.

**Implementation requirements:** Implement deterministic sweeps of geometry parameters and seeds, reusable experimental grid manifest, results table with units/status and failed sample retention. Integrate with AetherGrid only via verified neutral packet or inspected API.

**Deliverables:** sweep runner, table export, editable study.

**Measurable acceptance:** Repeat fixed parameter sequence and seeds, same semantic results within tolerance; every failed/degenerate case preserved; cancellation retains completed immutable runs; export table references per-run hashes; no mandatory Grid service.

#### K2 — Advanced multi-panel scientific authoring

**Dependencies:** D5,E4,K1.

**Implementation requirements:** Add linked multi-panel views of input, geometry, residual and data; inset camera/section, annotation anchors tied to object IDs and units, reproducible layout and publication presets. No general video editor.

**Deliverables:** multi-panel scene schema, figure templates.

**Measurable acceptance:** Render before/after precision sweep, Delaunay/Voronoi comparison and mesh/section layout to SVG/PNG; all anchors correct after resize; legends show quality and units; deleted object anchor diagnostic; compare headless and studio scene state.

#### K3 — Parametric animation and trace composition

**Dependencies:** K2,G4,J3.

**Implementation requirements:** Extend timelines with parameter tracks, event-driven recompute, discrete topology state, comparison traces and explicitly visual camera interpolation. Freeze run cache keys by input hash and frame policy.

**Deliverables:** advanced timeline, trace composition, video examples.

**Measurable acceptance:** Scrub forward/back same frame state; moving-point topology transition has recomputed geometry or labeled crossfade; cached result invalidated on revision change; render 120-frame scientific comparison, ffprobe and event manifest pass; no invented backend trace.

#### K4 — Geometry evidence packages for research

**Dependencies:** K1,K2,F2.

**Implementation requirements:** Export research packet with geometry request, numeric policy, outputs, validation coverage, source locators, figures and reproducibility recipe. AetherScholar integration consumes evidence as experiment artifacts, never fabricates literature or verification claims.

**Deliverables:** evidence schema, report generator, Scholar-neutral fixture.

**Measurable acceptance:** Generate report from actual run; every metric links result hash and units; missing oracle labeled not_run; tampered artifact hash rejected; round trip neutral evidence fixture; actual Scholar adapter only after inspected schema and successful import.

#### K5 — Teaching and scientific gallery expansion

**Dependencies:** K2,K3,K4.

**Implementation requirements:** Package advanced editable examples for robustness, constrained meshing, morphology, visibility routing, mesh solid/repair, 3D hull/tetra/Voronoi, dynamic indices and parameter studies. Include limitations and actual measured diagnostics.

**Deliverables:** advanced templates and documentation, gallery qualification.

**Measurable acceptance:** At least ten expansion experiments, each executable/editable or explicitly optional capability-gated; edit parameters and compare actual result; no canned assets masquerading as engine; every example has license/provenance and diagnostic explanation.


### Campaign L — Ecosystem services, scale and research qualification

Advanced expansion; preserve A–F functionality.

#### L1 — Aether ecosystem interoperability adapters

**Dependencies:** K4,H5,I5,J5.

**Implementation requirements:** Define neutral geometry, mesh, point set, graph and scene packets with version, coordinates/units, source mapping, checksums and validation. Inspect neighboring repositories before native adapters; avoid mandatory imports and circular dependencies.

**Deliverables:** adapter registry, schemas, contract tests.

**Measurable acceptance:** Round trip each neutral packet; units conversion exact or residual checked; reject unknown major and unsupported geometry; actual native integration PASS only if consumer successfully reads and produces expected result; unresolved 404 recorded, no fake integration claim.

#### L2 — Reusable geometry service and extension API

**Dependencies:** L1,A4.

**Implementation requirements:** Stabilize operation registry capabilities, bounded batch API and developer-installed plugins behind explicit allowlist; separate trusted SDK callbacks from untrusted project data. Provide compatibility and version migration policy.

**Deliverables:** SDK docs, plugin protocol, batch examples.

**Measurable acceptance:** External test package calls kernel without UI, batch results correspond to individual runs; unknown operation version rejected; plugin not imported from project-supplied path; deprecation test preserves v1 behavior; no arbitrary remote execution.

#### L3 — Scalability and optional acceleration

**Dependencies:** J5,L2.

**Implementation requirements:** Profile real workloads; optimize array layout, vectorized GEOS queries, chunked point/mesh calculations and index reuse only when semantic equivalence proven. Optional GPU for batched distance/visual processing where measured justified; CPU remains reference, no GPU required.

**Deliverables:** profiling traces, optional accelerator, raw comparison results.

**Measurable acceptance:** Compare exact IDs and tolerance-bounded numerical results on same inputs, including ties and degenerate cases; no dense O(n²) allocation beyond budget; benchmark cold/warm, transfers and memory; unavailable GPU reports unsupported; no speedup claim without observed CI/hardware evidence.

#### L4 — Resumable experiments and reproducibility hardening

**Dependencies:** K3,K4,L3.

**Implementation requirements:** Implement immutable checkpoint manifests for sweeps and frame batches, content-addressed completed outputs, corruption detection and restart without stale reuse. Store numeric/environment fingerprint, reject incompatible resume.

**Deliverables:** checkpoint schema, resume CLI, fault injection tests.

**Measurable acceptance:** Interrupt at multiple commit points; resume exactly remaining units with matching hashes, detect tampered chunk and recompute or fail explicitly; changing policy or backend invalidates cache; no partial MP4 publication; verify bounded disk cleanup preserves referenced artifacts.

#### L5 — Research edition integrated qualification

**Dependencies:** L1,L2,L3,L4,K5,F5.

**Implementation requirements:** Run all 60 package gates, complete release CI and optional capability matrix, evidence audit, license/SBOM, install/offline and advanced documentation. Record actual performance and limitations, preserve prior release behavior.

**Deliverables:** research candidate, complete ledger, release notes, artifact manifest.

**Measurable acceptance:** All applicable hard gates on final revision verified, optional lanes explicitly PASS/blocked with no false availability; core install no mandatory native/GPU/Blender; tests on Windows and Ubuntu; no unresolved regression; release operation requires authorized scope; no unsupported exactness or superiority claims.


## 8. Verification, adversarial engineering and performance

### 8.1 Test strategy and independent evidence

A unit test is necessary but not sufficient. For critical calculations, use at least two of (a) closed-form fixture, (b) independent small exact oracle, (c) differential comparison to a genuinely different implementation, (d) metamorphic invariant, (e) structural validation of the original request/result. Comparing two calls to GEOS through different Python wrappers is not independent. For near-degenerate input compare exact sign against represented binary64 points rather than expecting arbitrary decimal arithmetic. For cocircular or tied cases compare invariant properties or a documented tie policy rather than exact backend array ordering. Generate reproducible random input with explicit PCG64 seed and record the actual minimized failure. Use Hypothesis or equivalent for property tests with examples recorded in the repository; CI must not silently skip the property suite. A one-time successful case does not establish a general theorem.

| Test layer | Mandatory checks |
|---|---|
| Schema and ownership | Required fields, unique IDs, references, units, nonfinite, bounds, array mutation, round-trip |
| Numerical kernel | Section 10 fixtures, exact orientation, segment classification, triangle residuals, polygon invariants, hull containment |
| Spatial algorithms | Brute force queries, duplicate maps, Delaunay local/exhaustive small checks, clipped cell partition, index version |
| Mesh | Incidence, orientation, vertex link, signed volume, open and coplanar slice states, supported input loss mapping |
| Adversarial | Near-collinear cancellation, duplicate points, self-crossing ring, holes, nested shells, NaN, huge sizes, corrupt archive, invalid backend outputs |
| Integration | SDK/CLI/UI same requests/results, project migration, saved revision, exports and offline run |
| UI | Real browser computation, keyboard path, diagnostics, viewport coordinate invariants, non-stale drag and cancel |
| Publication | Parse SVG, check source/scene manifest, visual review actual PNGs, ffprobe frame count/duration |
| Operational | Fresh install from wheel, Windows spawn, signals, atomic write fault injection, resource limits, license review |

Adversarial case registry must preserve exact inputs and expected behavior. Particularly important: (1) determinant whose approximate value loses the exact sign; (2) coincident points with different IDs; (3) zero-length segments; (4) collinear and cocircular data; (5) hull of empty input; (6) GEOS mixed-dimensional intersection; (7) holes touching the exterior; (8) precision-induced collapse; (9) Qhull omitted point; (10) zero-radius circle; (11) a mesh with two faces per edge but a disconnected vertex link; (12) open mesh with nonzero algebraic volume; (13) duplicate STL vertices; (14) plane through a mesh vertex or face; (15) incompatible dimension/units; (16) nearest tie; (17) stale index; (18) revision change during worker operation; (19) ZIP traversal and path escape; (20) a malformed result claiming exactness despite absent check coverage. Include randomized translations, reflections, permutations and uniform scales under representability constraints; use original-coordinate comparisons and dimensionally scaled tolerances. For every defect preserve counterexample, causal diagnosis, earliest invalidated package, changed code and dependent re-verification. Do not retry unchanged failing gate; after repeated same-cause failure, report BLOCKED. No skipped required test masquerades as PASS.

### 8.2 Benchmark methodology and target envelope

These are engineering targets, not measured claims, for a reference ordinary four-core x86-64 CPU, 16 GB RAM, single worker with controlled thread count, SSD, supported Python and locked libraries. Record the actual CPU, OS, Python, wheel versions, GEOS/Qhull provenance, thread settings, dataset hashes, seed, warmup, sample count and peak process RSS (including child where appropriate). Pin workload semantics, including validation scope and output conversion. Report wall time, median and p95 from at least 20 repeated short-run samples after warmup where feasible; long runs use at least five repeats with individual times and range, and explain sample limitation. Measure cold import/index build separately from warm query. Report failed and cancelled jobs separately, not omit them. Compare direct library baseline including equivalent preparation and output where possible; isolate wrapper overhead rather than claiming library speedups. No timing assertion from shared CI unless noise characterized; require correctness and resource caps in CI, maintain measured baselines and separately investigate regression. Do not claim SOTA from a single workload or from comparing different precision models.

| Workload | Target, not observed | Measurement details |
|---|---|---|
| Load 10k 2D points | <1 s | JSON decode + validation + snapshot, excluding disk cold-cache variability separately |
| Exact educational orientation | 1k bounded calls <1 s | Exact signs including Fraction cost; native G1 optional |
| GEOS overlay | two valid 1k-vertex synthetic polygons <1 s | Report complexity and output vertex count; worst-case intersections can grow quadratically |
| Hull | 10k ordinary 2D points <2 s | Include source alias and validation; trace mode separate and capped |
| Delaunay | 10k ordinary 2D points <3 s | Local/sampled validation clearly scoped, not exhaustive quadratic test |
| Clipped Voronoi | 100 sites <5 s | Full partition validation; cap 256 initial, record actual memory |
| cKDTree | 100k sites build <3 s; 1k random queries <2 s | Build and query separately; tie policy included; worst-case behavior not advertised as logarithmic guarantee |
| Mesh topology | 50k triangles <5 s | Incidence, winding and measures; exclude optional exhaustive self-intersection and label scope |
| Static figure | 1600×900 typical 1k primitives <3 s | Full render and disk write, font initialization cold separately |
| Video | 180-frame 1080p example <120 s | CPU rendering + encoder; report frame timing and export sizes |
| UI editing | cheap 2D drag update p95 <100 ms on reference machine | Measure interaction latency, expensive work queued with status |
| Resource caps | worker default estimate 1 GiB, input default 64 MiB | Limits configurable explicitly; fail closed before allocation where predictable, parent observes RSS for long jobs |

Targets may be recalibrated only through documented owner-approved design decisions where hard requirements change. For optional GPU use only operations with demonstrably large batched workloads; compare host transfers, startup, precision and end-to-end wall time, not kernel time alone. CPU output and supported deterministic behavior remain the release baseline. GPU acceleration never silently replaces GEOS exact-topology semantics or rational predicate checks.

## 9. Installation and operational qualification

Provide `install.ps1` and `install.sh`, both create `.venv` within project unless explicit path, select supported Python and refuse unsupported versions with actionable explanation. Pin stable versions after cross-platform resolution; do not copy this container's Python 3.13 environment as release policy. Build a wheel with all schemas, static assets and examples included. The installer uses a verified lockfile and hash-checked wheelhouse where requested; editable development mode separate from user installation. Windows users invoke `powershell -ExecutionPolicy Bypass -File .\install.ps1` for the process only, then `.\geometry.ps1 doctor` and `.\geometry.ps1 serve --workspace demo --port 0`. Ubuntu users invoke `bash install.sh`, then `bash geometry.sh doctor` and `bash geometry.sh serve --workspace demo --port 0`. Wrappers pass all arguments exactly, preserve exit status and work with paths containing spaces/non-ASCII. Provide an `--offline` mode or platform equivalent that uses only prepared local wheels with `--no-index`. First installation may need network and venv support; runtime never needs it. External FFmpeg/ffprobe are optional, not silently downloaded; guide users to trusted packages and allow explicit executable path. No privilege elevation unless user independently installs system tools. Uninstall by deleting venv only; preserve projects and exports. Project migration, backup and recovery documented. Default local port chosen without conflicting with other Aether apps. Logs local and bounded, no telemetry or file content upload.

CI layers: scoped lint/type/unit jobs during development; actual final matrix on `windows-latest` and `ubuntu-22.04`/`ubuntu-latest` as supported, Python 3.11 and 3.12, plus wheel installation, browser E2E, video artifact, offline simulation and license checks. OS runner names alone do not prove all Windows/Ubuntu variants; report exact tested versions. Install scripts must be executed, not merely syntax checked. Test wheel from unrelated directory, no editable path leakage. For research extras define optional matrix, backend/version and capability requirements. If wheels unavailable, do not silently substitute algorithm or declare optional method supported. Release package and hashes tied to actual candidate SHA. No automatic merge/tag/deploy merely because the handoff says release qualification. Preserve old versions and publish only with authorization.

## 10. Executed numerical reference calculations and future implementation fixtures

**Evidence scope:** The following reference harness was executed locally while preparing this handoff. It evaluates exact arithmetic, analytic expected values, and selected installed library methods. It is not AetherGeometry code, does not verify its future API, and does not qualify Windows/Ubuntu or optional advanced backends. Reference IDs RF01–RF30 are distinct from requirement IDs R01–R14. Independent arithmetic and brute-force comparisons are separate from library-backed comparisons; tests using one library are not independent certification of that library. The implementation session must port the expected values into tests invoking the actual public kernel, with independently derived reference logic kept out of production code where possible.

Executed environment: `python=3.13.5`, `platform=Linux-6.18.64-x86_64-with-glibc2.41`, `numpy=2.3.5`, `scipy=1.17.0`, `shapely=2.1.2`, `geos=3.13.1`, `trimesh=4.11.1`.

| Reference | Observed | Expected | Outcome |
|---|---|---|---|
| RF01 orientation | `6` | `6` | PASS |
| RF02 cancellation witness | `-1` | `-1` | PASS |
| RF03 collinear | `0` | `0` | PASS |
| RF04 exact grid triples | `729` | `729` | PASS |
| RF05 segment crossing | `(1.0, 1.0)` | `(1, 1)` | PASS |
| RF06 segment overlap length | `2.0` | `2` | PASS |
| RF07 circumcenter | `[1.5 2. ]` | `[1.5, 2.0]` | PASS |
| RF08 circumradius | `2.5` | `2.5` | PASS |
| RF09 incenter | `[1. 1.]` | `[1, 1]` | PASS |
| RF10 polygon hole area | `12.0` | `12` | PASS |
| RF11 polygon centroid | `(2.0, 2.0)` | `[2, 2]` | PASS |
| RF12 hole perimeter | `24.0` | `24` | PASS |
| RF13 covers not contains boundary | `True` | `True` | PASS |
| RF14 hole point excluded | `False` | `False` | PASS |
| RF15 planar Boolean areas | `[6.0, 2.0, 2.0, 4.0]` | `[6, 2, 2, 4]` | PASS |
| RF16 boundary-only intersection | `LineString` | `LineString` | PASS |
| RF17 bow-tie invalid | `False` | `False` | PASS |
| RF18 snap collapse | `True` | `True` | PASS |
| RF19 hull area and perimeter | `[1.0, 4.0]` | `[1, 4]` | PASS |
| RF20 Delaunay count/area | `[4, np.float64(1.0)]` | `[4, 1]` | PASS |
| RF21 two-site Voronoi areas | `[2.0, 2.0]` | `[2, 2]` | PASS |
| RF22 nearest brute comparisons | `100` | `100` | PASS |
| RF23 STRtree bbox vs predicate | `[1, 0]` | `[1, 0]` | PASS |
| RF24 tetra Euler | `2` | `2` | PASS |
| RF25 tetra surface | `2.3660254037844384` | `2.3660254037844384` | PASS |
| RF26 tetra signed volume | `0.16666666666666666` | `0.16666666666666666` | PASS |
| RF27 open mesh not watertight | `False` | `False` | PASS |
| RF28 cube hull area/volume | `[6.0, 1.0]` | `[6, 1]` | PASS |
| RF29 cube section area | `1.0` | `1` | PASS |
| RF30 constrained hole triangulation area | `12.0` | `12` | PASS |

30/30 checks passed. RF04 covered all 729 ordered triples on the integer grid; RF22 covered 100 seeded random nearest-neighbor comparisons. The constrained Delaunay calculation uses installed GEOS 3.13.1; the future version lock must separately qualify this API. Manifold3D and Hypothesis were not installed in the reference environment.

### 10.1 Executable reference harness

Save the following as `fixtures/reference_handoff.py` if useful. It is a standalone reference harness, not a substitute for kernel-level tests. The printed labels `Rxx` map to `RFxx` in the table.

```python
import math, itertools, json, platform
from fractions import Fraction as F
import numpy as np
import scipy
from scipy.spatial import ConvexHull,Delaunay,cKDTree
import shapely
from shapely.geometry import Polygon, Point, box, LineString
from shapely.strtree import STRtree
import trimesh
checks=[]
def check(name, actual, expected, ok=None):
    if ok is None: ok=bool(np.allclose(actual,expected,rtol=1e-10,atol=1e-12)) if not isinstance(actual,(str,bool)) else actual==expected
    checks.append((name,str(actual),str(expected),bool(ok)))
    assert ok, (name,actual,expected)
def orient(a,b,c):
    a,b,c=[tuple(F(x) for x in v) for v in (a,b,c)]
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
check('R01 orientation', orient((0,0),(2,0),(1,3)),6)
check('R02 cancellation witness',orient((0,0),(134217729,134217728),(134217728,134217727)),-1)
check('R03 collinear',orient((0,0),(2,2),(4,4)),0)
grid=list(itertools.product(range(-1,2),repeat=2)); n=0
for a,b,c in itertools.product(grid,repeat=3):
    assert orient(a,b,c)==(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); n+=1
check('R04 exact grid triples',n,729)
check('R05 segment crossing',list(LineString([(0,0),(2,2)]).intersection(LineString([(0,2),(2,0)])).coords)[0],(1,1))
check('R06 segment overlap length',LineString([(0,0),(3,0)]).intersection(LineString([(1,0),(4,0)])).length,2)
tri=np.array([[0.,0.],[3.,0.],[0.,4.]])
cc=np.linalg.solve(2*(tri[1:]-tri[0]),np.sum(tri[1:]**2,axis=1)-np.sum(tri[0]**2))
check('R07 circumcenter',cc,[1.5,2.0]); check('R08 circumradius',np.linalg.norm(cc-tri[0]),2.5)
lengths=np.array([5,4,3]); check('R09 incenter',lengths@tri/sum(lengths),[1,1])
poly=Polygon([(0,0),(4,0),(4,4),(0,4)],holes=[[(1,1),(1,3),(3,3),(3,1)]])
check('R10 polygon hole area',poly.area,12); check('R11 polygon centroid',list(poly.centroid.coords)[0],[2,2]); check('R12 hole perimeter',poly.length,24)
check('R13 covers not contains boundary',poly.covers(Point(0,0)) and not poly.contains(Point(0,0)),True)
check('R14 hole point excluded',poly.covers(Point(2,2)),False)
a,b=box(0,0,2,2),box(1,0,3,2)
check('R15 planar Boolean areas',[a.union(b).area,a.intersection(b).area,a.difference(b).area,a.symmetric_difference(b).area],[6,2,2,4])
check('R16 boundary-only intersection',a.intersection(box(2,0,3,2)).geom_type,'LineString')
check('R17 bow-tie invalid',Polygon([(0,0),(2,2),(0,2),(2,0)]).is_valid,False)
check('R18 snap collapse',shapely.set_precision(box(0,0,.1,2),1).is_empty,True)
pts=np.array([[0,0],[1,0],[1,1],[0,1],[.5,.5]])
check('R19 hull area and perimeter',[ConvexHull(pts).volume,ConvexHull(pts).area],[1,4])
d=Delaunay(pts); areas=[abs(np.linalg.det(np.array([pts[t[1]]-pts[t[0]],pts[t[2]]-pts[t[0]]])))/2 for t in d.simplices]
check('R20 Delaunay count/area',[len(areas),sum(areas)],[4,1])
# independent two-cell clipping: split at x=0, window [-1,1]^2
check('R21 two-site Voronoi areas',[box(-1,-1,0,1).area,box(0,-1,1,1).area],[2,2])
rng=np.random.default_rng(42); m=0
for _ in range(100):
    cloud=rng.normal(size=(30,2)); q=rng.normal(size=2); ds,idx=cKDTree(cloud).query(q); brute=np.linalg.norm(cloud-q,axis=1); assert np.isclose(ds,brute.min()) and idx==brute.argmin(); m+=1
check('R22 nearest brute comparisons',m,100)
# bbox candidate false positive using concave L
l=Polygon([(0,0),(2,0),(2,.5),(.5,.5),(.5,2),(0,2)]); tree=STRtree([l]); q=Point(1,1)
check('R23 STRtree bbox vs predicate',[len(tree.query(q)),len(tree.query(q,predicate='intersects'))],[1,0])
v=np.array([[0.,0,0],[1,0,0],[0,1,0],[0,0,1]]); faces=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
mesh=trimesh.Trimesh(vertices=v,faces=faces,process=False)
edges={tuple(sorted(e)) for f in faces for e in zip(f,np.roll(f,-1))}
check('R24 tetra Euler',len(v)-len(edges)+len(faces),2)
check('R25 tetra surface',mesh.area,(3+math.sqrt(3))/2)
check('R26 tetra signed volume',mesh.volume,1/6)
check('R27 open mesh not watertight',trimesh.Trimesh(vertices=v,faces=faces[:-1],process=False).is_watertight,False)
cube=trimesh.creation.box(extents=[1,1,1]); check('R28 cube hull area/volume',[ConvexHull(cube.vertices).area,ConvexHull(cube.vertices).volume],[6,1])
section=cube.section(plane_origin=[0,0,0],plane_normal=[0,0,1]); xy=section.discrete[0][:,:2]; check('R29 cube section area',Polygon(xy).area,1)
check('R30 constrained hole triangulation area',sum(x.area for x in shapely.constrained_delaunay_triangles(poly).geoms),12)
print(json.dumps({'environment':{'python':platform.python_version(),'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,'shapely':shapely.__version__,'geos':shapely.geos_version_string,'trimesh':trimesh.__version__},'checks':checks},indent=2))
```

### 10.2 Additional future analytic cases (not executed here)

| Fixture | Expected scientific result and acceptance |
|---|---|
| Circle intersections | Unit circle and line y=0 yield (-1,0),(1,0); line y=1 tangent; line y=2 no intersection; same circle infinite intersections. Check original equations. |
| Barycentric | Triangle (0,0),(2,0),(0,2), p=(0.5,0.5) gives weights (0.5,0.25,0.25); sum/reconstruction. |
| Exact construction | Lines y=x and y=1-2x meet at (1/3,1/3); rational representation and correct rounding. |
| Curves | Unit circle chord spanning 60° has sagitta 1-cos(π/6); compare reported error bound to analytic value. |
| Convex Minkowski | [0,1]² + [0,1]²=[0,2]²; area 4; translation covariance. |
| Visibility routing | Start (-1,0.5), end (2,0.5), obstacle [0,1]²; boundary permitted, shortest corner route length 1+√5. Verify path segments, reject if boundary disallowed without new policy. |
| Cube inertia | Uniform unit cube mass 1, centroid (0.5,0.5,0.5), diagonal centroidal inertia 1/6 and off-diagonal zero. |
| Solid Boolean | Two unit cubes offset by 0.5 on x; volume union 1.5, intersection 0.5, difference 0.5. Requires qualified solid backend; not yet executed. |
| Tetra Delaunay | Four points at origin and unit coordinate axes form one tetra, volume 1/6; positive orientation convention. |
| 3D Voronoi | Sites (0.25,0.5,0.5), (0.75,0.5,0.5), unit cube; plane x=0.5, volumes 0.5 each. |
| Dynamic index | Insert, update, delete point and query each revision; brute force exact set agreement; stale revision rejection. |
| Resume | Interrupt after committed chunks; resume same inputs and policy; manifest matches uninterrupted reference; change policy invalidates cache. |

The planned additional cases are necessary but not exhaustive; every advanced work package has specific acceptance gates. Verify domain conditions of analytic fixtures before comparing outputs. In particular visibility route assumes contact along obstacle boundary permitted; cube inertia is centroidal and assumes uniform density. Do not generalize fixture coverage to arbitrary nonmanifold solids or all floating point input.

## 11. Complete repository agent instructions

Create the following files with these contents, adapting only actual commands/paths after repository inspection and preserving requirements. These instructions are subordinate to current user authority and platform safety. They do not authorize actions beyond implementation scope.

### AGENTS.md

```markdown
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
```

### CLAUDE.md

```markdown
# AetherGeometry — implementation guidance

Read AGENTS.md first; it is the shared engineering contract. Read the attached Master Implementation Handoff or its repository copy for active campaign, mathematical domains, schemas and measurable acceptance. Current user instructions take precedence. Do not re-read entire unrelated repositories or old conversation archives; inspect only evidence necessary to resolve the current task. Preserve token budget through scoped retrieval and concise checkpoints, not by skipping verification.

- Before implementation: inspect HEAD/status, branch, manifests, active package ledger, tests and target instructions. Reconcile divergences; never assume a prior green run belongs to current revision.
- Plan direct dependencies and files for active subcampaigns. Work forward in topological order; avoid parallel edits to the same module. Build complete numerical paths before adding UI. Do not create placeholder backends or mock success responses.
- Use exact rational reference predicates on small cases; library-backed geometry must preserve source IDs, units, topology semantics and status. Handle degeneracy and unsupported domains explicitly. Use approved backends and original-coordinate validation; no automatic joggle or repair. Preserve independent oracle lineage.
- Keep runtime offline and CPU-first, with native Windows/Ubuntu installation. No mandatory paid API, Blender or GPU. Optional extras report actual capability status.
- Run focused tests after each package, then integrated matrix when release candidate ready. Verify actual wheel and documented commands. If tool, CI or backend is unavailable, state UNVERIFIED, not PASS. A numerical reference fixture in the handoff is not evidence that the implementation passes.
- On failure save minimal reproducer, diagnose root cause, repair earliest affected contract, and rerun downstream tests. No test weakening, fabricated benchmarks or unsupported scientific claims.
- Preserve repository license and unrelated branches. No edits to neighboring Aether repos; native integration requires inspection and actual compatibility evidence. Do not merge, tag, deploy or publish without authorization.
- End with concise checkpoint: current revision, packages closed, tests actually executed and results, evidence paths, blockers, next package and unresolved assumptions. On resumed session validate checkpoint against current repository rather than blindly trusting it.
```

## 12. Implementation session prompts

### Initial A–F execution prompt

```text
Execute the attached AetherGeometry Master Implementation Handoff end to end.

Activate Trillion Protocol.

Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository:
https://github.com/SaridakisStamatisChristos/AetherGeometry

Inspect the actual repository, current branch, existing code, instructions and CI. Implement Campaigns A–F in full, covering A1–F5, all 30 initial subcampaigns. Use core-code-first engineering. Reuse mature computational libraries. Deliver a genuinely usable local-first, offline, CPU-capable computational geometry workstation with native Windows and Ubuntu compatibility, Python SDK, CLI, editable experiments and exceptional scientific visualization.

Preserve all mathematical, numerical, geometric topology, provenance, unit, reproducibility and rendering contracts. Strictly distinguish exact predicates, approximate constructions, explicit precision changes and verified numerical results. No silent snapping, welding, perturbation or repair. Never infer a valid solid from watertightness alone.

Use scoped verification during development and reserve the complete CI matrix for final integrated qualification and necessary cross-platform checks. Execute independent reference fixtures, adversarial, regression and property tests through production APIs. Record evidence and actual artifacts. Make autonomous engineering decisions. No placeholders, fabricated benchmarks, superficial functionality or weakened verification gates. Complete initial release gates before declaring v1.0 qualified; preserve G–L for subsequent expansion. Do not modify neighboring repositories.
```

### Advanced G–L execution prompt

```text
Continue AetherGeometry using the attached Master Implementation Handoff. Activate Trillion Protocol. Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository:
https://github.com/SaridakisStamatisChristos/AetherGeometry

Reconcile actual HEAD, existing branches, A–F acceptance ledger and observed CI. Close any remaining initial-release hard gates before expanding. Implement G–L in dependency order, all 30 subcampaigns G1–L5. Preserve core CPU/offline behavior, schemas, API compatibility and verified release functionality. Use mature optional geometry/mesh libraries with verified licensing and actual capability tests; no Blender or mandatory GPU. Inspect neighboring repositories before any native adapter and do not modify them. Neutral packet compatibility is not proof of native integration.

Run scoped tests during development, full integrated release matrix at final qualification. Use independent exact/analytic references, adversarial and property checks. Verify optional backends on each advertised platform and record unsupported capabilities rather than fabricate passes. Preserve actual benchmark samples and evidence ledger. No weakened gates, fabricated traces or unsupported exactness/solid validity claims. Deliver research edition only when its required evidence closes; otherwise provide honest partial status and next action.
```

## 13. Handoff assurance disposition

R7-style contract and evidence closure are applied to the specification; Trillion Developer++ architecture and handoff discipline, Algorithm Foundry reference/benchmark principles, Cognitive Expansion conceptual refinement, OmO bounded decomposition, Aether Synthesis provenance and common-cause separation, Adversarial Reviewer and Assurance Kernel principles are used as complementary planning and review lenses. They are not represented as independently executing external agents or separately attested provider roots. Real OmO runtime was not exposed in the earlier program context; native planning fallback is appropriate. No synthesis uplift or independent-provider certification is claimed. The structural audit below is executed against the actual written artifact. Numerical reference harness ran in the stated local environment. Implementation, native integrations, advanced optional backend support, Windows/Ubuntu install, actual UI and release CI remain OPEN. The two-day sprint is a target, not a guarantee. AetherGeometry target and multiple neighbor README requests returned 404; use actual repository inspection as implementation precondition. None were modified. Decisions taken without explicit specification: Python stack and version targets, browser architecture, exact Fraction fallback for small predicates, bounded half-plane Voronoi, conservative mesh volume policy, optional Manifold3D and staged expansion; all are documented and testable, subject to owner-approved changes if evidence warrants.

### Structural audit — executed

- Exactly 60 unique subcampaigns in 12 campaigns, five per campaign, A1–L5 in order.
- Each has a nonempty dependency field, implementation requirements, deliverables and measurable acceptance.
- 168 direct dependency relationships; all reference existing predecessors, so the graph is acyclic. No A–F dependency on G–L.
- F5 transitively covers all 29 earlier initial packages; L5 covers all 59 earlier packages.
- Reference execution: 30/30 PASS in section 10; optional advanced cases explicitly not executed.
- Manual contract review addressed exact vs approximate, mixed-dimensional geometry, topology vs solid validity, dimensional tolerances, backend absence, stale results and source-preserving precision changes. This is specification review, not formal verification or separate-agent certification.
- Status: specification structure VERIFIED; reference calculations VERIFIED within stated environment; product requirements and CI OPEN pending implementation.
- Audit harness first rejected a valid one-dependency field (`A1.`) due to an overstrict character-count check; corrected the checker to require nonempty fields and validated all dependency IDs separately. No specification gate was weakened.
