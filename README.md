# AetherGeometry

**Wave III · Computational geometry laboratory** — development version 0.1.0, not qualified v1.0.

A CPU-first, local scientific workstation and reusable geometry SDK. It preserves original input coordinates and reports exact signs separately from rounded numerical constructions.

| Laboratory | Implemented path |
|---|---|
| Planar construction | Rational orientation/intersection classification, triangle and circle constructions, dependency evaluation |
| Polygon analysis | GEOS validity, measures, set operations, explicit precision and repair |
| Spatial algorithms | Exact-sign convex hull trace, Qhull Delaunay, bounded Voronoi, KD-tree and STRtree |
| Mesh inspection | Strict triangle-only import, edge and vertex topology, algebraic volume, sections |
| Publication | CPU SVG/PNG, numbered frames, optional verified MP4 |
| Workstation | Local browser, editable project data, operation inspector, job cancellation and gallery |

## Start locally

Python 3.11 or 3.12. First installation may need network; normal runtime does not.

```bash
bash install.sh
bash geometry.sh doctor
bash geometry.sh serve --workspace workspace --port 0
```

On Windows use PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\geometry.ps1 doctor
.\geometry.ps1 serve --workspace workspace --port 0
```

Open the loopback URL printed by the server. No browser server is required for SDK use.

```python
from aethergeometry import GeometryEngine, OperationRequest, Project
from aethergeometry.experiments import new_project
project = new_project("polygon-hole")
result = GeometryEngine().run(project, OperationRequest(op="polygon.measure", input_ids=["p"], revision=project.revision))
print(result.output["area"])
```

The exact predicate classifies the represented binary64 numbers, not unknown true measurements. Approximate GEOS/Qhull constructions do not become exact because a numerical check passed. No automatic snap, repair, welding or Qhull joggle. Watertight mesh topology does not establish physical solid volume.

See [the full master handoff](docs/Master-Implementation-Handoff.md), [stack and limitations](docs/STACK.md), and [acceptance ledger](docs/ACCEPTANCE.md). Research campaigns G–L remain unimplemented. Release qualification is open.
