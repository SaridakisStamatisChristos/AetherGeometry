# Stack and numerical boundaries

The initial implementation uses Python 3.11–3.12, NumPy, SciPy/Qhull, Shapely/GEOS, trimesh as an admitted mesh dependency, and bounded Fraction arithmetic for exact represented-coordinate predicates. The strict mesh importer reads triangle-only OBJ and raw STL facets directly so that implicit welding or external material loading cannot change the input. CPU figures use Matplotlib; the optional studio uses FastAPI and native browser SVG. No external service, GPU, Blender, or Node runtime is required.

The Qhull path has fixed options without QJ. Voronoi uses bounded exact rational half-plane clipping followed by rounded cell verification. GEOS operations are numerical topology, not exact proof. Mesh topology and algebraic volume are not evidence of an embedded solid. Unsupported geometry types and metadata are rejected rather than silently discarded.

Target wheel hashes are committed for Windows and Ubuntu Python 3.11/3.12. MIT was selected under the owner's explicit licensing request. The qualification matrix records actual wheel license metadata, embedded notices and an SBOM; legal redistribution review of any repackaged native libraries remains separate.
