import bpy
from bpy.props import BoolProperty, CollectionProperty, FloatProperty, IntProperty, StringProperty


class CTSegment(bpy.types.PropertyGroup):
    name: StringProperty(default="Segment")
    color: bpy.props.FloatVectorProperty(size=4, subtype='COLOR', default=(0.8, 0.15, 0.1, 1.0))
    minimum_hu: FloatProperty(default=150.0)
    maximum_hu: FloatProperty(default=3000.0)
    visible: BoolProperty(default=True)
    source_method: StringProperty(default="manual")
    mesh_object: StringProperty(default="")
    labelmap_path: StringProperty(default="")


class CTStudy(bpy.types.PropertyGroup):
    source_directory: StringProperty(subtype='DIR_PATH')
    series_uid: StringProperty()
    patient_name: StringProperty()
    dimensions: StringProperty()
    spacing: StringProperty()
    orientation: StringProperty()
    voxel_to_patient: StringProperty(default="")
    loaded: BoolProperty(default=False)
    volume_npz: StringProperty()
    labelmap_npz: StringProperty()
    slice_index: IntProperty(default=0, min=0)
    coronal_index: IntProperty(default=0, min=0)
    sagittal_index: IntProperty(default=0, min=0)
    viewer_image_name: StringProperty(default="")
    axial_image_name: StringProperty(default="")
    coronal_image_name: StringProperty(default="")
    sagittal_image_name: StringProperty(default="")
    window_center: FloatProperty(default=40.0)
    window_width: FloatProperty(default=400.0, min=1.0)
    segment_index: IntProperty(default=0, min=0)
    inference_status: StringProperty(default="Not run")
    inference_device: StringProperty(name="Inference device", default="Not checked", options={'SKIP_SAVE'})
    totalsegmentator_path: StringProperty(default="", subtype='FILE_PATH')
    inference_pid: IntProperty(default=0)
    inference_progress: FloatProperty(default=-1.0, min=-1.0, max=1.0, options={'SKIP_SAVE'})
    inference_eta: StringProperty(default="", options={'SKIP_SAVE'})
    inference_run_eta: StringProperty(default="", options={'SKIP_SAVE'})
    inference_output_dir: StringProperty(default="")
    generated_mesh: bpy.props.PointerProperty(type=bpy.types.Object)
    hollow_vessels: BoolProperty(name="Proportional vessel wall", default=False, description="Generate a hollow vessel shell with wall thickness proportional to local vessel radius")
    vessel_wall_fraction: FloatProperty(name="Wall / radius", default=0.18, min=0.05, max=0.5, subtype='FACTOR', description="Wall thickness as a fraction of each vessel's local radius")
    centerline_spacing_mm: FloatProperty(name="Centerline point spacing (mm)", default=1.0, min=0.25, max=5.0)
    training_dataset_name: StringProperty(name="Training dataset", default="Dataset501_CTVessels")
    training_dataset_dir: StringProperty(name="Training data folder", subtype='DIR_PATH')
    segments: CollectionProperty(type=CTSegment)


class CTSurfaceTools(bpy.types.PropertyGroup):
    """Non-destructive SurfaceTool-style controls stored on generated meshes."""
    smoothing: FloatProperty(default=0.35, min=0.0, max=1.0)
    remesh_voxel_size: FloatProperty(name="Remesh voxel size (mm)", default=0.3, min=0.01)
    decimate_ratio: FloatProperty(default=1.0, min=0.01, max=1.0)
    use_remesh: BoolProperty(name="Smooth blocky surface (voxel remesh)", default=False)
    use_decimate: BoolProperty(default=False)
    use_laplacian: BoolProperty(default=True)
    laplacian_iterations: IntProperty(default=3, min=1, max=50)


classes = (CTSegment, CTStudy, CTSurfaceTools)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.ct_study = bpy.props.PointerProperty(type=CTStudy)
    bpy.types.Object.ct_surface_tools = bpy.props.PointerProperty(type=CTSurfaceTools)
    bpy.types.WindowManager.ct_slice_scroll_enabled = BoolProperty(default=False)


def unregister():
    del bpy.types.Scene.ct_study
    del bpy.types.Object.ct_surface_tools
    del bpy.types.WindowManager.ct_slice_scroll_enabled
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

