"""Public numerical API, independent of browser and rendering imports."""
from .contracts import NumericPolicy, OperationRequest, OperationResult, CoordinateSpace, GeometryObject
from .project import Project
from .operations import GeometryEngine, capabilities, export_run
from .kernel import orient2d, intersect_segments
from .spatial import convex_hull, delaunay, voronoi_clipped, nearest
from .planar import polygon_overlay
from .mesh import mesh_inspect, mesh_section
__version__="1.0.0rc1"
__all__=["Project","NumericPolicy","OperationRequest","OperationResult","GeometryEngine","CoordinateSpace","GeometryObject","orient2d","intersect_segments","convex_hull","delaunay","voronoi_clipped","nearest","polygon_overlay","mesh_inspect","mesh_section","capabilities","export_run"]
