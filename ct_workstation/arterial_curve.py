"""Mesh-backed branching arterial-curve graph format for Blender.

Blender's native Curve datablock stores independent splines and cannot express
shared branching control points. Arterial Curves therefore use an edge-only
Mesh datablock with explicit type metadata and point attributes.
"""

TYPE_TAG = "ARTERIAL_CURVE"
DIAMETER_ATTRIBUTE = "diameter_mm"
JUNCTION_ATTRIBUTE = "branch_junction"


def is_arterial_curve(obj):
    """Return whether a Blender object uses the add-on's branching path format."""
    return bool(obj and obj.type == 'MESH' and obj.get("ct_geometry_type") == TYPE_TAG)


def vertex_diameters(obj):
    """Return per-vertex local diameters in millimeters."""
    if not is_arterial_curve(obj):
        raise TypeError("Object is not a CT Workstation Arterial Curve")
    attribute = obj.data.attributes.get(DIAMETER_ATTRIBUTE)
    if attribute is None or attribute.domain != 'POINT':
        raise ValueError("Arterial Curve is missing its diameter_mm point attribute")
    return [item.value for item in attribute.data]


def branch_vertices(obj):
    """Return vertex indices marked as branch junctions."""
    if not is_arterial_curve(obj):
        raise TypeError("Object is not a CT Workstation Arterial Curve")
    attribute = obj.data.attributes.get(JUNCTION_ATTRIBUTE)
    if attribute is None or attribute.domain != 'POINT':
        return []
    return [index for index, item in enumerate(attribute.data) if item.value]
