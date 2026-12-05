# Stack and numerical boundaries

The initial implementation uses Python 3.11–3.12, NumPy, SciPy/Qhull, Shapely/GEOS, trimesh as an admitted mesh dependency, and bounded Fraction arithmetic for exact represented-coordinate predicates. The strict mesh importer reads triangle-only OBJ and raw STL facets directly so that implicit welding or external material loading cannot change the input. CPU figures use Matplotlib; the optional studio uses FastAPI and native browser SVG. No external service, GPU, Blender, or Node runtime is required.

The Qhull path has fixed options without QJ. Voronoi uses bounded exact rational half-plane clipping followed by rounded cell verification. GEOS operations are numerical topology, not exact proof. Mesh topology and algebraic volume are not evidence of an embedded solid. Unsupported geometry types and metadata are rejected rather than silently discarded.

Dependency ranges are development admission ranges, not qualified locks. Platform-specific wheel hashes, distribution licensing and SBOM remain hard F1 obligations. No repository license has been selected because the normative handoff reserves this decision to the owner.
