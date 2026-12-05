# Third-party notices

AetherGeometry's original code is MIT-licensed. Its synthetic gallery fixtures are CC0-1.0 as declared in the source metadata. Dependencies and user-provided files are not relicensed by this project.

The project imports NumPy, SciPy (including Qhull), Shapely (including GEOS), trimesh, Pydantic and psutil. Optional rendering and studio dependencies include Matplotlib, Pillow, FastAPI and Uvicorn. Each dependency remains subject to its own terms; the precise binary distributions are identified by the target wheel hashes in requirements-lock/. Wheel archives retain their embedded licenses and notices, including bundled native-library notices. Do not remove these when redistributing a wheelhouse. FFmpeg and ffprobe are external optional executables; their distribution terms depend on the exact build, and the project does not redistribute them.

The qualification workflow produces a per-target CycloneDX inventory and extracts the actual license/notice files from the inspected wheels. These files are evidence of the supplied wheel contents, not a legal opinion or a blanket assertion of compatibility. Before repackaging native libraries separately, inspect their notices and applicable redistribution/source obligations. Imported user data retain their original rights.
