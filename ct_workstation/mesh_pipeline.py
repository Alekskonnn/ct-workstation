import bpy


def create_mesh_object(name, verts, faces, color, obj=None):
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.ct_surface_tools.smoothing = 0.35
    else:
        previous = obj.data
        obj.data = mesh
        obj.name = name
        if not previous.users:
            bpy.data.meshes.remove(previous)
    mat = bpy.data.materials.get(name + " Material") or bpy.data.materials.new(name + " Material")
    mat.diffuse_color = color
    obj.data.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj


def configure_surface_tools(obj):
    """Create the non-destructive Blender modifier stack used by generated anatomy."""
    # Rebuild only this add-on's modifier stack so regenerated meshes always
    # keep the intended remesh -> smooth -> decimate order.
    for modifier in list(obj.modifiers):
        if modifier.name.startswith("SurfaceTools"):
            obj.modifiers.remove(modifier)
    # Remesh before smoothing so the remesh modifier's voxel surface is softened.
    if obj.ct_surface_tools.use_remesh:
        remesh = obj.modifiers.new("SurfaceTools Remesh", 'REMESH')
        remesh.mode = 'VOXEL'
        # Mesh coordinates are meters; this property is documented in mm in
        # our UI, so convert the user-facing value before setting Blender's BU.
        remesh.voxel_size = obj.ct_surface_tools.remesh_voxel_size * 0.001
    smooth = obj.modifiers.new("SurfaceTools Smooth", 'SMOOTH')
    smooth.factor = obj.ct_surface_tools.smoothing
    smooth.iterations = 3
    if obj.ct_surface_tools.use_laplacian:
        lap = obj.modifiers.new("SurfaceTools Laplacian", 'LAPLACIANSMOOTH')
        lap.iterations = obj.ct_surface_tools.laplacian_iterations
        lap.lambda_factor = min(0.5, max(0.01, obj.ct_surface_tools.smoothing))
    if obj.ct_surface_tools.use_decimate:
        dec = obj.modifiers.new("SurfaceTools Decimate", 'DECIMATE')
        dec.ratio = obj.ct_surface_tools.decimate_ratio
    return obj

