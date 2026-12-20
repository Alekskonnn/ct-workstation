import ast
import json
import os
import tempfile
import subprocess
import site
import sys
import threading
import uuid
from pathlib import Path
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
from . import dicom_io, segmentation_core, mesh_pipeline
from . import viewer as ct_viewer
from .license_status import local_license_home

_ACTIVE_AORTA_PROCESS = None
_INSTALL_PROCESS = None


def _study_dir(study):
    """Keep derived data in Blender's writable user-data area, never in source DICOM."""
    if os.name == 'nt' and os.environ.get('LOCALAPPDATA'):
        root = Path(os.environ['LOCALAPPDATA']) / "CTWorkstation"
    else:
        root = Path(bpy.utils.user_resource('CONFIG')) / "ct_workstation"
    identity = study.series_uid or study.source_directory or "unassigned-study"
    import hashlib
    key = hashlib.sha256(identity.encode("utf-8", errors="replace")).hexdigest()[:16]
    return root / key


class CT_OT_import_dicom(bpy.types.Operator):
    bl_idname = "ct.import_dicom"
    bl_label = "Import DICOM Series"
    directory: StringProperty(subtype='DIR_PATH')

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        study = context.scene.ct_study
        try:
            data = dicom_io.load_series(self.directory)
            if study.series_uid and study.series_uid != data['series_uid']:
                study.segments.clear()
                study.segment_index = 0
                study.generated_mesh = None
            study.source_directory = self.directory
            study.series_uid = data['series_uid']
            study.patient_name = data['patient_name']
            study.dimensions = str(data['dimensions'])
            study.spacing = str(data['spacing'])
            study.orientation = str(data['orientation'])
            study.voxel_to_patient = repr(data['voxel_to_patient'])
            out = _study_dir(study)
            out.mkdir(parents=True, exist_ok=True)
            import numpy as np
            # Existing slice viewers may still have the preceding volume open
            # via NumPy memory mapping. On Windows, overwriting that same file
            # can fail or invalidate the mapping. Store each import separately.
            volume_path = out / f"volume_{uuid.uuid4().hex}.npy"
            np.save(volume_path, data['volume'])
            study.volume_npz = str(volume_path)
            study.loaded = True
            study.inference_status = "Imported"
            study.slice_index = data['dimensions'][0] // 2
            study.coronal_index = data['dimensions'][1] // 2
            study.sagittal_index = data['dimensions'][2] // 2
            _update_viewer_image(study)
            self.report({'INFO'}, "DICOM series imported")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def _update_viewer_image(study, planes=None, volume=None):
    import numpy as np
    if volume is None:
        volume = np.load(study.volume_npz, mmap_mode='r')
    panes = (
        ("AXIAL", study.slice_index, "axial_image_name"),
        ("CORONAL", study.coronal_index, "coronal_image_name"),
        ("SAGITTAL", study.sagittal_index, "sagittal_image_name"),
    )
    for plane, index, property_name in panes:
        if planes is not None and plane not in planes:
            continue
        spacing = _parse_spacing(study.spacing)
        pixels = ct_viewer.slice_pixels(volume, plane, index, study.window_center, study.window_width, spacing)
        height, width = pixels.shape
        rgba = np.empty((height, width, 4), dtype=np.float32)
        rgba[..., :3] = pixels[..., None]
        rgba[..., 3] = 1.0
        image_name = f"CT {plane.title()}"
        image = bpy.data.images.get(image_name)
        if image is None:
            image = bpy.data.images.new(image_name, width=width, height=height, alpha=True, float_buffer=False)
        elif tuple(image.size) != (width, height):
            image.scale(width, height)
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        setattr(study, property_name, image.name)
    study.viewer_image_name = study.axial_image_name


def _set_plane_images(screen, study):
    images = {
        "CT Axial": study.axial_image_name,
        "CT Coronal": study.coronal_image_name,
        "CT Sagittal": study.sagittal_image_name,
    }
    for area in screen.areas:
        if area.type == 'IMAGE_EDITOR':
            image = images.get(area.spaces.active.image.name if area.spaces.active.image else "")
            if image:
                area.spaces.active.image = bpy.data.images.get(image)


class CT_OT_show_four_view(bpy.types.Operator):
    bl_idname = "ct.show_four_view"
    bl_label = "Show Four-View CT"
    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a DICOM series first")
            return {'CANCELLED'}
        try:
            _update_viewer_image(study)
            self.report({'INFO'}, "CT slice images refreshed. Open the four-pane layout to view them side by side.")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_ct_four_pane_layout(bpy.types.Operator):
    bl_idname = "ct.open_four_pane_layout"
    bl_label = "Open Four-Pane CT Layout"
    bl_description = "Open axial, coronal, sagittal and 3D panes in a dedicated workspace"
    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a DICOM series first")
            return {'CANCELLED'}
        try:
            _update_viewer_image(study)
            window = context.window
            existing = next((ws for ws in bpy.data.workspaces
                             if ws.get('ct_four_pane_workspace')), None)
            if existing:
                window.workspace = existing
                self.report({'INFO'}, "Opened 4-paned view workspace")
                return {'FINISHED'}
            previous = window.workspace
            result = bpy.ops.workspace.duplicate()
            if 'FINISHED' not in result:
                raise RuntimeError("Blender could not duplicate the current workspace")
            bpy.app.timers.register(lambda: _finish_workspace_duplicate(window, previous), first_interval=0.3)
        except Exception as exc:
            self.report({'ERROR'}, f"Could not split the editor area: {exc}")
            return {'CANCELLED'}
        self.report({'INFO'}, "Building 4-paned view workspace")
        return {'FINISHED'}


def _finish_workspace_duplicate(window, previous, attempts=0):
    workspace = window.workspace
    if workspace == previous:
        if attempts < 15:
            bpy.app.timers.register(lambda: _finish_workspace_duplicate(window, previous, attempts + 1), first_interval=0.2)
        else:
            print("CT Workstation layout failed: Blender did not activate the new workspace")
        return None
    workspace.name = "4-paned view"
    _start_four_pane_workspace(window, workspace)
    return None


def _start_four_pane_workspace(window, workspace):
    try:
        if window.workspace != workspace:
            return None
        screen = window.screen
        original = max((a for a in screen.areas if a.type == 'VIEW_3D'),
                       key=lambda a: a.width * a.height, default=None)
        if original is None:
            raise RuntimeError("The new workspace has no 3D View")
        bounds = (original.x, original.y, original.x + original.width, original.y + original.height)
        region = next(r for r in original.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, screen=screen, area=original, region=region):
            bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
        bpy.app.timers.register(lambda: _split_four_view_stage_two(window, workspace, bounds), first_interval=0.3)
    except Exception as exc:
        print(f"CT Workstation layout split failed: {exc}")
    return None


def _areas_in_bounds(screen, bounds, area_type='VIEW_3D'):
    x1, y1, x2, y2 = bounds
    return [a for a in screen.areas if a.type == area_type and
            x1 - 2 <= a.x and y1 - 2 <= a.y and
            a.x + a.width <= x2 + 2 and a.y + a.height <= y2 + 2]


def _split_four_view_stage_two(window, workspace, bounds):
    try:
        if window.workspace != workspace:
            return None
        screen = window.screen
        columns = sorted(_areas_in_bounds(screen, bounds), key=lambda a: a.x)
        if len(columns) != 2:
            raise RuntimeError(f"Expected two split columns, found {len(columns)}")
        for area in columns:
            region = next((r for r in area.regions if r.type == 'WINDOW'), None)
            if region:
                with bpy.context.temp_override(window=window, screen=screen, area=area, region=region):
                    bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.5)
        bpy.app.timers.register(lambda: _configure_four_view_areas(window, workspace, bounds), first_interval=0.3)
    except Exception as exc:
        print(f"CT Workstation layout split failed: {exc}")
    return None


def _configure_four_view_areas(window, workspace, bounds):
    if window.workspace != workspace:
        return None
    screen = window.screen
    scene = window.scene
    study = scene.ct_study
    panes = sorted(_areas_in_bounds(screen, bounds), key=lambda a: (a.x, -a.y))
    if len(panes) != 4:
        print(f"CT Workstation layout failed: expected four panes, found {len(panes)}")
        return None
    images = (study.axial_image_name, study.coronal_image_name, study.sagittal_image_name)
    for area, name in zip(panes[:3], images):
        area.type = 'IMAGE_EDITOR'
        area.spaces.active.image = bpy.data.images.get(name)
        area.spaces.active.ui_mode = 'VIEW'
    # Keep one viewport for 3D anatomy. Hide default overlays for a cleaner empty CT scene.
    panes[3].spaces.active.show_region_ui = True
    workspace['ct_four_pane_workspace'] = True
    return None


class CT_OT_toggle_slice_scrolling(bpy.types.Operator):
    bl_idname = "ct.toggle_slice_scrolling"
    bl_label = "Toggle CT Slice Scrolling"
    bl_description = "Toggle hover-to-scroll navigation for all CT slice panes"

    def invoke(self, context, event):
        wm = context.window_manager
        if wm.ct_slice_scroll_enabled:
            wm.ct_slice_scroll_enabled = False
            self.report({'INFO'}, "CT slice scrolling disabled")
            return {'CANCELLED'}
        if not context.scene.ct_study.loaded:
            self.report({'ERROR'}, "Import a CT series first")
            return {'CANCELLED'}
        wm.ct_slice_scroll_enabled = True
        self._volume_path = context.scene.ct_study.volume_npz
        self._volume = None
        wm.modal_handler_add(self)
        self.report({'INFO'}, "CT scrolling enabled. Hover a slice pane and use the wheel. Ctrl+Shift+S toggles scrolling.")
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        import numpy as np
        wm = context.window_manager
        if not wm.ct_slice_scroll_enabled or event.type == 'ESC':
            wm.ct_slice_scroll_enabled = False
            return {'CANCELLED'}
        if event.type not in {'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
            return {'PASS_THROUGH'}
        screen = context.window.screen
        x, y = event.mouse_x, event.mouse_y
        area = next((a for a in screen.areas if a.x <= x < a.x + a.width and a.y <= y < a.y + a.height), None)
        if not area or area.type != 'IMAGE_EDITOR' or not area.spaces.active.image:
            return {'PASS_THROUGH'}
        plane = {"CT Axial": "AXIAL", "CT Coronal": "CORONAL", "CT Sagittal": "SAGITTAL"}.get(area.spaces.active.image.name)
        if not plane:
            return {'PASS_THROUGH'}
        study = context.scene.ct_study
        if self._volume is None or self._volume_path != study.volume_npz:
            self._volume = np.load(study.volume_npz, mmap_mode='r')
            self._volume_path = study.volume_npz
        volume = self._volume
        prop, dimension = {
            "AXIAL": ("slice_index", 0),
            "CORONAL": ("coronal_index", 1),
            "SAGITTAL": ("sagittal_index", 2),
        }[plane]
        delta = 1 if event.type == 'WHEELUPMOUSE' else -1
        previous = getattr(study, prop)
        current = int(np.clip(previous + delta, 0, volume.shape[dimension] - 1))
        if current != previous:
            setattr(study, prop, current)
            _update_viewer_image(study, planes={plane}, volume=volume)
        return {'RUNNING_MODAL'}


class CT_OT_enable_user_packages(bpy.types.Operator):
    bl_idname = "ct.enable_user_packages"
    bl_label = "Enable Blender User Packages"
    def execute(self, context):
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            sys.path.append(user_site)
        try:
            import pydicom  # noqa: F401
        except ImportError:
            self.report({'ERROR'}, f"pydicom is still unavailable in {user_site}. Restart Blender and check that folder.")
            return {'CANCELLED'}
        self.report({'INFO'}, "Blender user packages enabled. Restart Blender if a dependency was just installed.")
        return {'FINISHED'}


class CT_OT_install_totalsegmentator(bpy.types.Operator):
    bl_idname = "ct.install_totalsegmentator"
    bl_label = "Install TotalSegmentator"
    bl_description = "Install TotalSegmentator into Blender's Python environment"
    def execute(self, context):
        global _INSTALL_PROCESS
        if _INSTALL_PROCESS and _INSTALL_PROCESS.poll() is None:
            self.report({'WARNING'}, "TotalSegmentator installation is already running")
            return {'CANCELLED'}
        python = sys.executable
        command = [python, "-m", "pip", "install", "--user", "TotalSegmentator"]
        try:
            output_dir = _study_dir(context.scene.ct_study)
            output_dir.mkdir(parents=True, exist_ok=True)
            log = open(output_dir / "totalsegmentator_install.log", "w", encoding="utf-8")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            _INSTALL_PROCESS = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
            context.scene.ct_study.inference_status = "Installing TotalSegmentator in Blender Python. Restart Blender when finished."
            self.report({'INFO'}, f"Installation started. Log: {output_dir / 'totalsegmentator_install.log'}")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_set_totalsegmentator_license(bpy.types.Operator):
    bl_idname = "ct.set_totalsegmentator_license"
    bl_label = "Set Academic License Key"
    bl_description = "Save a TotalSegmentator academic key locally for the renal artery task"
    license_key: StringProperty(name="Academic key", subtype='PASSWORD', options={'SKIP_SAVE'})

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.prop(self, "license_key", text="Key")
        self.layout.label(text="Stored in your local TotalSegmentator config, not in the .blend")

    def execute(self, context):
        key = self.license_key.strip()
        if not key:
            self.report({'ERROR'}, "Enter the academic key first")
            return {'CANCELLED'}
        license_home = local_license_home()
        previous_home = os.environ.get("TOTALSEG_HOME_DIR")
        try:
            license_home.mkdir(parents=True, exist_ok=True)
            os.environ["TOTALSEG_HOME_DIR"] = str(license_home)
            from totalsegmentator.config import setup_totalseg, set_license_number, get_license_number
            setup_totalseg()
            set_license_number(key)
            if get_license_number() != key:
                raise RuntimeError("TotalSegmentator did not save the key; check the key and connection")
            self.report({'INFO'}, "Academic key saved locally; validity is checked by TotalSegmentator")
        except SystemExit:
            self.report({'ERROR'}, "TotalSegmentator rejected the key. Check it and try again.")
            return {'CANCELLED'}
        except Exception as exc:
            self.report({'ERROR'}, f"Could not configure TotalSegmentator: {exc}")
            return {'CANCELLED'}
        finally:
            if previous_home is None:
                os.environ.pop("TOTALSEG_HOME_DIR", None)
            else:
                os.environ["TOTALSEG_HOME_DIR"] = previous_home
        return {'FINISHED'}


class CT_OT_add_segment(bpy.types.Operator):
    bl_idname = "ct.add_segment"
    bl_label = "Add Segment"
    def execute(self, context):
        seg = context.scene.ct_study.segments.add()
        seg.name = "Aorta" if len(context.scene.ct_study.segments) == 1 else f"Segment {len(context.scene.ct_study.segments)}"
        return {'FINISHED'}


class CT_OT_generate_mesh(bpy.types.Operator):
    bl_idname = "ct.generate_mesh"
    bl_label = "Generate Segment Mesh"
    bl_options = {'REGISTER', 'UNDO'}
    mesh_source: EnumProperty(
        name="Mesh to generate",
        default='VESSELS',
        items=[
            ('AORTA', "Aorta only", "Use the saved aorta labelmap"),
            ('VESSELS', "All segmented vessels", "Combine aorta, iliac, and abdominal branch labelmaps into one mesh"),
            ('THRESHOLD', "Whole CT threshold", "Use the selected segment's HU limits across the scan"),
        ],
    )
    voxel_remesh: BoolProperty(
        name="Smooth blocky surface (voxel remesh)", default=False,
        description="Add a non-destructive voxel remesh modifier; keep disabled if thin sections disappear",
    )
    remesh_voxel_size: FloatProperty(
        name="Remesh voxel size (mm)", default=0.3, min=0.15, max=3.0,
        description="Smaller values preserve narrow branches but take more memory; larger values smooth more and may erase small vessels",
    )
    connect_renal_to_aorta: BoolProperty(
        name="Bridge renal mask to aorta", default=True,
        description="For the combined vessel mesh, add a narrow connection from disconnected renal mask components to the aorta",
    )
    renal_bridge_limit_mm: FloatProperty(
        name="Maximum bridge gap (mm)", default=20.0, min=1.0, max=40.0,
        description="Largest renal-mask gap that will be bridged; inspect added connections against the CT",
    )

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.prop(self, "mesh_source", expand=True)
        if self.mesh_source in {'AORTA', 'VESSELS'}:
            self.layout.prop(self, "voxel_remesh")
            if self.voxel_remesh:
                self.layout.prop(self, "remesh_voxel_size")
            if self.mesh_source == 'VESSELS':
                self.layout.prop(self, "connect_renal_to_aorta")
                if self.connect_renal_to_aorta:
                    self.layout.prop(self, "renal_bridge_limit_mm")
            self.layout.prop(context.scene.ct_study, "hollow_vessels")
            if context.scene.ct_study.hollow_vessels:
                self.layout.prop(context.scene.ct_study, "vessel_wall_fraction")

    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        try:
            import numpy as np
            volume = np.load(study.volume_npz, mmap_mode='r')
            if self.mesh_source == 'THRESHOLD':
                if study.segment_index >= len(study.segments):
                    raise ValueError("Add or select a segment to set the HU limits")
                segment = study.segments[study.segment_index]
                name = "Whole CT Threshold"
                mask = segmentation_core.threshold(volume, segment.minimum_hu, segment.maximum_hu)
            else:
                aorta = study.segments.get("Aorta")
                segments = [aorta] if self.mesh_source == 'AORTA' else list(study.segments)
                paths = [seg.labelmap_path for seg in segments if seg and seg.labelmap_path]
                if not paths:
                    if study.inference_pid:
                        raise ValueError("Segmentation is running. Wait for the masks to be saved.")
                    raise ValueError(f"No saved masks. Study status: {study.inference_status}")
                name = "Aorta" if self.mesh_source == 'AORTA' else "Segmented Vessels"
                mask = np.zeros(volume.shape, dtype=bool)
                aorta_mask = None
                renal_mask = None
                for path in paths:
                    labelmap = np.load(path, mmap_mode='r')
                    if labelmap.shape != mask.shape:
                        raise ValueError(f"Mask grid does not match the CT: {Path(path).name}")
                    np.logical_or(mask, labelmap, out=mask)
                if self.mesh_source == 'VESSELS' and self.connect_renal_to_aorta:
                    aorta_segment = study.segments.get("Aorta")
                    renal_segment = study.segments.get("Renal Arteries")
                    if aorta_segment and aorta_segment.labelmap_path and renal_segment and renal_segment.labelmap_path:
                        aorta_mask = np.load(aorta_segment.labelmap_path, mmap_mode='r')
                        renal_mask = np.load(renal_segment.labelmap_path, mmap_mode='r')
                        if aorta_mask.shape != mask.shape or renal_mask.shape != mask.shape:
                            raise ValueError("Aorta or renal mask geometry does not match the CT volume")
                        from scipy import ndimage
                        component_labels, component_count = ndimage.label(
                            renal_mask, structure=np.ones((3, 3, 3), dtype=bool)
                        )
                        changed_voxels = 0
                        bridged_gaps = []
                        skipped_gaps = []
                        spacing = _parse_spacing(study.spacing)
                        for component_id in range(1, int(component_count) + 1):
                            component = component_labels == component_id
                            if np.count_nonzero(component) < 2:
                                continue
                            repaired, added, gap_mm = segmentation_core.connect_vessel_mask_to_aorta(
                                component, aorta_mask, spacing, max_gap_mm=self.renal_bridge_limit_mm
                            )
                            if added:
                                mask |= repaired
                                changed_voxels += added
                                bridged_gaps.append(gap_mm)
                            elif gap_mm is not None and gap_mm > self.renal_bridge_limit_mm:
                                skipped_gaps.append(gap_mm)
                        if changed_voxels:
                            study.inference_status = (
                                f"Mesh-only renal bridge added across {max(bridged_gaps):.1f} mm "
                                f"({changed_voxels:,} voxels). Review against CT."
                            )
                        elif skipped_gaps:
                            study.inference_status = (
                                f"Renal mask still separate: nearest gap {min(skipped_gaps):.1f} mm "
                                f"exceeds {self.renal_bridge_limit_mm:.1f} mm bridge limit."
                            )
                if study.hollow_vessels:
                    mask = segmentation_core.proportional_vessel_wall(
                        mask, _parse_spacing(study.spacing), study.vessel_wall_fraction
                    )
            verts, faces = segmentation_core.mask_to_mesh(mask, _parse_spacing(study.spacing))
            affine = ast.literal_eval(study.voxel_to_patient)
            verts = segmentation_core.patient_mesh_vertices(verts, affine, volume.shape)
            obj = study.generated_mesh
            if obj is None:
                old_aorta = study.segments.get("Aorta")
                if old_aorta and old_aorta.source_method == "TotalSegmentator":
                    obj = context.scene.objects.get(old_aorta.mesh_object)
                    if obj and not obj.modifiers.get("SurfaceTools Smooth"):
                        obj = None
            obj = mesh_pipeline.create_mesh_object(name, verts, faces, (0.8, 0.08, 0.04, 1.0), obj)
            obj.ct_surface_tools.use_remesh = self.voxel_remesh if self.mesh_source in {'AORTA', 'VESSELS'} else False
            if self.mesh_source in {'AORTA', 'VESSELS'}:
                obj.ct_surface_tools.remesh_voxel_size = self.remesh_voxel_size
            mesh_pipeline.configure_surface_tools(obj)
            study.generated_mesh = obj
            if context.view_layer.objects.get(obj.name):
                context.view_layer.objects.active = obj
                obj.select_set(True)
            self.report({'INFO'}, f"Created {obj.name}")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_generate_centerline(bpy.types.Operator):
    bl_idname = "ct.generate_centerline"
    bl_label = "Create Arterial Curve"
    bl_options = {'REGISTER', 'UNDO'}
    bl_description = "Create a vertex path through segmented vessels with local diameter_mm data on every vertex"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        try:
            import numpy as np
            volume = np.load(study.volume_npz, mmap_mode='r')
            masks = [s for s in study.segments if s.labelmap_path and Path(s.labelmap_path).is_file()]
            if not masks:
                raise ValueError("Run segmentation or import vessel masks first")
            combined = np.zeros(volume.shape, dtype=bool)
            for segment in masks:
                mask = np.load(segment.labelmap_path, mmap_mode='r')
                if mask.shape != combined.shape:
                    raise ValueError(f"Mask grid does not match the CT: {Path(segment.labelmap_path).name}")
                np.logical_or(combined, mask, out=combined)
            paths = segmentation_core.vessel_centerline(
                combined, _parse_spacing(study.spacing), study.centerline_spacing_mm
            )
            affine = ast.literal_eval(study.voxel_to_patient)
            vertices, diameters, edges = [], [], []
            vertex_by_position = {}
            for points_zyx_mm, local_diameters in paths:
                points = segmentation_core.patient_mesh_vertices(points_zyx_mm, affine, volume.shape)
                path_indices = []
                for point, diameter in zip(points, local_diameters):
                    key = tuple(round(float(value), 4) for value in point)
                    index = vertex_by_position.get(key)
                    if index is None:
                        index = len(vertices)
                        vertex_by_position[key] = index
                        vertices.append(point.tolist())
                        diameters.append(float(diameter))
                    else:
                        # At shared junctions, keep the larger local estimate.
                        diameters[index] = max(diameters[index], float(diameter))
                    path_indices.append(index)
                edges.extend((a, b) for a, b in zip(path_indices, path_indices[1:]) if a != b)
            edges = list(dict.fromkeys(tuple(sorted(edge)) for edge in edges))
            mesh = bpy.data.meshes.new("Vessel Centerline Data")
            mesh.from_pydata(vertices, edges, [])
            mesh.update()
            attribute = mesh.attributes.new(name="diameter_mm", type='FLOAT', domain='POINT')
            attribute.data.foreach_set("value", diameters)
            degree = [0] * len(vertices)
            for a, b in edges:
                degree[a] += 1
                degree[b] += 1
            junctions = mesh.attributes.new(name="branch_junction", type='BOOLEAN', domain='POINT')
            junctions.data.foreach_set("value", [value > 2 for value in degree])
            old = context.scene.objects.get("Arterial Curve")
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            obj = bpy.data.objects.new("Arterial Curve", mesh)
            obj["ct_geometry_type"] = "ARTERIAL_CURVE"
            obj["ct_geometry_version"] = 1
            obj["description"] = "Branching mesh graph; point attributes: diameter_mm, branch_junction"
            context.scene.collection.objects.link(obj)
            context.view_layer.objects.active = obj
            obj.select_set(True)
            self.report({'INFO'}, f"Created branched centerline: {len(vertices)} vertices, {sum(value > 2 for value in degree)} junctions")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def _save_vessel_mask(study, name, mask_path, method):
    segment = study.segments.get(name)
    if segment is None:
        segment = study.segments.add()
    segment.name = name
    segment.source_method = method
    segment.labelmap_path = str(mask_path)


class CT_OT_import_vessel_mask(bpy.types.Operator):
    bl_idname = "ct.import_vessel_mask"
    bl_label = "Import Vessel Mask"
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default="*.nii;*.nii.gz;*.nrrd", options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        try:
            import numpy as np
            path = Path(self.filepath)
            source_shape = np.load(study.volume_npz, mmap_mode='r').shape
            affine = ast.literal_eval(study.voxel_to_patient)
            mask = segmentation_core.read_vessel_mask(path, source_shape, affine)
            folder = _study_dir(study) / "imported_masks"
            folder.mkdir(parents=True, exist_ok=True)
            name = "Imported " + path.name.split(".")[0]
            with tempfile.NamedTemporaryFile(dir=folder, suffix=".npy", delete=False) as output:
                np.save(output, mask)
            _save_vessel_mask(study, name, output.name, "Imported vessel mask")
            self.report({'INFO'}, f"{name} is ready. Generate All segmented vessels to include it.")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_export_training_case(bpy.types.Operator):
    bl_idname = "ct.export_training_case"
    bl_label = "Export Reviewed Training Case"
    bl_description = "Add the selected, manually reviewed vessel labelmap and CT to an nnU-Net training dataset"
    bl_options = {'REGISTER', 'UNDO'}

    reviewed: BoolProperty(name="I manually reviewed/corrected this mask", default=False)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        study = context.scene.ct_study
        layout = self.layout
        layout.label(text=f"Selected segment: {study.segments[study.segment_index].name if study.segment_index < len(study.segments) else 'None'}")
        layout.prop(self, "reviewed")
        layout.label(text="Use only a mask you corrected against the CT.", icon='INFO')

    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        if not self.reviewed:
            self.report({'ERROR'}, "Confirm manual review/correction before exporting a training label")
            return {'CANCELLED'}
        if study.segment_index >= len(study.segments):
            self.report({'ERROR'}, "Select a corrected vessel segment first")
            return {'CANCELLED'}
        segment = study.segments[study.segment_index]
        if not segment.labelmap_path or not Path(segment.labelmap_path).is_file():
            self.report({'ERROR'}, "The selected segment has no saved labelmap")
            return {'CANCELLED'}
        dataset_name = study.training_dataset_name.strip()
        if not dataset_name.startswith("Dataset501_") or any(c in dataset_name for c in "\\/:*?\"<>|"):
            self.report({'ERROR'}, "Dataset name must start with Dataset501_ and contain no path characters")
            return {'CANCELLED'}
        if not study.training_dataset_dir:
            self.report({'ERROR'}, "Choose a writable Training data folder")
            return {'CANCELLED'}
        try:
            import numpy as np
            import nibabel as nib
            volume = np.load(study.volume_npz, mmap_mode='r')
            mask = np.load(segment.labelmap_path, mmap_mode='r')
            if mask.shape != volume.shape:
                raise ValueError("Selected mask grid does not match the CT volume")
            if not np.any(mask):
                raise ValueError("Selected vessel mask is empty")
            affine_lps = np.asarray(ast.literal_eval(study.voxel_to_patient), dtype=float)
            affine = segmentation_core.lps_affine_to_ras(affine_lps)
            root = Path(bpy.path.abspath(study.training_dataset_dir)) / dataset_name
            images_dir, labels_dir = root / "imagesTr", root / "labelsTr"
            images_dir.mkdir(parents=True, exist_ok=True)
            labels_dir.mkdir(parents=True, exist_ok=True)
            dataset_json = root / "dataset.json"
            if dataset_json.exists():
                metadata = json.loads(dataset_json.read_text(encoding="utf-8"))
                if metadata.get("labels") != {"background": 0, "vessels": 1} or metadata.get("channel_names") != {"0": "CT"}:
                    raise ValueError("This folder contains a dataset with incompatible labels or channels")
            else:
                metadata = {
                    "name": dataset_name.removeprefix("Dataset501_"),
                    "description": "Manually reviewed CT vessel masks collected with CT Workstation",
                    "channel_names": {"0": "CT"},
                    "labels": {"background": 0, "vessels": 1},
                    "numTraining": 0,
                    "file_ending": ".nii.gz",
                }
            case_id = "ctw_" + uuid.uuid4().hex[:12]
            image_path = images_dir / f"{case_id}_0000.nii.gz"
            label_path = labels_dir / f"{case_id}.nii.gz"
            image = nib.Nifti1Image(np.asarray(volume), affine)
            image.set_qform(affine, code=1)
            image.set_sform(affine, code=1)
            label = nib.Nifti1Image(np.asarray(mask, dtype=np.uint8), affine)
            label.set_qform(affine, code=1)
            label.set_sform(affine, code=1)
            nib.save(image, str(image_path))
            nib.save(label, str(label_path))
            metadata["numTraining"] = len(list(images_dir.glob("*_0000.nii.gz")))
            temp_json = dataset_json.with_suffix(".json.tmp")
            temp_json.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            temp_json.replace(dataset_json)
            manifest = {
                "case_id": case_id,
                "label_source_segment": segment.name,
                "label_source_method": segment.source_method,
                "manually_reviewed": True,
                "dimensions_zyx": list(volume.shape),
                "voxel_spacing_mm": list(_parse_spacing(study.spacing)),
            }
            (root / "case_manifests").mkdir(exist_ok=True)
            (root / "case_manifests" / f"{case_id}.json").write_text(
                json.dumps(manifest, indent=2), encoding="utf-8",
            )
            study.training_dataset_dir = str(root.parent)
            self.report({'INFO'}, f"Exported reviewed training case {case_id}")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_export_labeling_case(bpy.types.Operator):
    bl_idname = "ct.export_labeling_case"
    bl_label = "Export CT for Manual Labeling"
    bl_description = "Save an anonymized NIfTI CT and optional current vessel-mask seed for correction in 3D Slicer"
    bl_options = {'REGISTER'}

    def execute(self, context):
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        if not study.training_dataset_dir:
            self.report({'ERROR'}, "Choose a Training data root folder first")
            return {'CANCELLED'}
        try:
            import numpy as np
            import nibabel as nib
            volume = np.load(study.volume_npz, mmap_mode='r')
            mask = np.zeros(volume.shape, dtype=np.uint8)
            seed_name = "none"
            if study.segment_index < len(study.segments):
                segment = study.segments[study.segment_index]
                if segment.labelmap_path and Path(segment.labelmap_path).is_file():
                    candidate = np.load(segment.labelmap_path, mmap_mode='r')
                    if candidate.shape != volume.shape:
                        raise ValueError("Selected seed mask grid does not match the CT volume")
                    mask = np.asarray(candidate, dtype=np.uint8)
                    seed_name = segment.name
            affine = segmentation_core.lps_affine_to_ras(
                np.asarray(ast.literal_eval(study.voxel_to_patient), dtype=float)
            )
            root = Path(bpy.path.abspath(study.training_dataset_dir)) / "labeling_cases"
            case_id = "ctw_" + uuid.uuid4().hex[:12]
            case_dir = root / case_id
            case_dir.mkdir(parents=True, exist_ok=False)
            for filename, data in (("ct.nii.gz", volume), ("initial_vessel_mask.nii.gz", mask)):
                image = nib.Nifti1Image(np.asarray(data), affine)
                image.set_qform(affine, code=1)
                image.set_sform(affine, code=1)
                nib.save(image, str(case_dir / filename))
            instructions = (
                "CT Workstation labeling case\n"
                "1. Load ct.nii.gz in 3D Slicer.\n"
                "2. Load initial_vessel_mask.nii.gz as a labelmap/segmentation seed.\n"
                "3. Correct it in Segment Editor, or create the vessel mask manually.\n"
                "4. Export the corrected vessel segment as a binary NIfTI labelmap on the CT geometry.\n"
                "5. Import the corrected mask in Blender with Import Vessel Mask, select that segment,\n"
                "   then use Export Reviewed Training Case.\n"
                "Only include arteries that you personally reviewed against the CT.\n"
            )
            (case_dir / "LABELING_INSTRUCTIONS.txt").write_text(instructions, encoding="utf-8")
            manifest = {
                "case_id": case_id,
                "seed_segment_name": seed_name,
                "dimensions_zyx": list(volume.shape),
                "voxel_spacing_mm": list(_parse_spacing(study.spacing)),
            }
            (case_dir / "case.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            self.report({'INFO'}, f"Created labeling case at {case_dir}")
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class CT_OT_aorta(bpy.types.Operator):
    bl_idname = "ct.auto_aorta"
    bl_label = "Segment Aorta and Branches"
    _timer = None
    _process = None
    _log_handle = None

    def invoke(self, context, event):
        global _ACTIVE_AORTA_PROCESS
        from .inference import TotalSegmentatorBackend
        from .inference.progress import WorkerProgress
        study = context.scene.ct_study
        if not study.loaded:
            self.report({'ERROR'}, "Import a CT study first")
            return {'CANCELLED'}
        if _ACTIVE_AORTA_PROCESS is not None and _ACTIVE_AORTA_PROCESS.poll() is None:
            self.report({'WARNING'}, "Aorta segmentation is already running")
            return {'CANCELLED'}
        try:
            import numpy as np
            import nibabel as nib
            backend = TotalSegmentatorBackend()
            ok, detail = backend.check_installation(study.totalsegmentator_path)
            if not ok:
                raise RuntimeError(detail)
            run_root = _study_dir(study) / "aorta_inference"
            run_root.mkdir(parents=True, exist_ok=True)
            work = Path(tempfile.mkdtemp(prefix="run-", dir=run_root))
            volume = np.load(study.volume_npz)
            spacing = _parse_spacing(study.spacing)
            nii = work / "ct.nii.gz"
            affine = np.asarray(eval(study.voxel_to_patient, {"__builtins__": {}}, {}), dtype=float)
            nifti_affine = segmentation_core.lps_affine_to_ras(affine)
            source_image = nib.Nifti1Image(volume, nifti_affine)
            source_image.set_qform(nifti_affine, code=1)
            source_image.set_sform(nifti_affine, code=1)
            nib.save(source_image, str(nii))
            process, log_path = backend.start(nii, work, task="total", executable=study.totalsegmentator_path)
            self._process = process
            self._timing_file = run_root / "latest_timing.json"
            previous = None
            try:
                timing = json.loads(self._timing_file.read_text(encoding="utf-8"))
                if (isinstance(timing, dict) and timing.get("pipeline") == 4
                        and timing.get("backend") == study.totalsegmentator_path
                        and isinstance(timing.get("seconds"), (int, float)) and 0 < timing["seconds"] < 86400):
                    previous = timing
            except (OSError, ValueError):
                pass
            self._progress = WorkerProgress(log_path, previous)
            _ACTIVE_AORTA_PROCESS = process
            self._log_handle = None
            self._volume_shape = volume.shape
            self._spacing = spacing
            self._work = work
            self._scene = context.scene
            self._input_volume_path = study.volume_npz
            study.inference_pid = process.pid
            study.inference_output_dir = str(work / "output")
            study.inference_status = self._progress.stage
            study.inference_device = "Detecting GPU..."
            study.inference_progress = -1.0
            study.inference_eta = self._progress.eta_text()
            study.inference_run_eta = ""
            self._timer = context.window_manager.event_timer_add(0.5, window=context.window)
            context.window_manager.modal_handler_add(self)
            self.report({'INFO'}, f"Aorta segmentation started. Log: {log_path}")
            return {'RUNNING_MODAL'}
        except Exception as exc:
            study.inference_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    def modal(self, context, event):
        global _ACTIVE_AORTA_PROCESS
        if event.type == 'ESC':
            self.cancel(context)
            return {'CANCELLED'}
        if event.type != 'TIMER':
            return {'PASS_THROUGH'}
        code = self._process.poll()
        study = self._scene.ct_study
        if code is None:
            self._progress.read()
            if self._progress.device:
                study.inference_device = self._progress.device
            stage, fraction, eta = self._progress.stage, self._progress.fraction, self._progress.eta_text()
            run_eta = self._progress.run_eta_text()
            if (study.inference_status, study.inference_progress, study.inference_eta,
                    study.inference_run_eta) != (stage, fraction, eta, run_eta):
                study.inference_status = stage
                study.inference_progress = fraction
                study.inference_eta = eta
                study.inference_run_eta = run_eta
                self._redraw_progress(context)
            return {'RUNNING_MODAL'}
        context.window_manager.event_timer_remove(self._timer)
        self._timer = None
        _ACTIVE_AORTA_PROCESS = None
        study.inference_pid = 0
        self._redraw_progress(context)
        if study.volume_npz != self._input_volume_path:
            study.inference_status = "CT changed. Run segmentation on this study."
            return {'CANCELLED'}
        if code != 0:
            study.inference_status = f"TotalSegmentator failed (exit {code}). See {self._work / 'totalsegmentator.log'}"
            self.report({'ERROR'}, study.inference_status)
            return {'CANCELLED'}
        try:
            self._progress.read()
            if self._progress.device:
                study.inference_device = self._progress.device
            missing = self._import_aorta(context, study)
            study.inference_status = "Masks ready. Generate Segment Mesh → All segmented vessels to include renal and other detected branches."
            output_dir = Path(study.inference_output_dir)
            if (output_dir / "renal_arteries_failed.txt").is_file():
                detail = (output_dir / "renal_arteries_failed.txt").read_text(encoding="utf-8", errors="replace")
                study.inference_status = "Renal artery task failed. See the status details and log."
                self.report({'WARNING'}, f"Renal arteries were not produced: {detail[:180]}")
            elif (output_dir / "arterial_tree_failed.txt").is_file():
                study.inference_status = "Branch model failed. Check the inference log."
                self.report({'WARNING'}, f"Available masks were saved. See {self._work / 'totalsegmentator.log'}")
            elif missing:
                study.inference_status = "Partial segmentation. Review missing vessels."
                self.report({'WARNING'}, "No mask found for " + ", ".join(missing))
            else:
                self._progress.read()
                if self._progress.device and not self._progress.downloaded:
                    try:
                        self._timing_file.write_text(json.dumps({
                            "pipeline": 4,
                            "backend": study.totalsegmentator_path,
                            "device": self._progress.device, "seconds": self._progress.elapsed(),
                        }), encoding="utf-8")
                    except OSError:
                        pass
                self.report({'INFO'}, study.inference_status)
        except Exception as exc:
            study.inference_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    @staticmethod
    def _redraw_progress(context):
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()

    def _import_aorta(self, context, study):
        import numpy as np
        import nibabel as nib
        out_dir = Path(study.inference_output_dir)
        source_image = nib.load(str(self._work / "ct.nii.gz"))
        missing = []
        saved = []
        for key, name, method in (
            ("aorta", "Aorta", "TotalSegmentator"),
            ("iliac_artery_left", "Left Common Iliac Artery", "TotalSegmentator"),
            ("iliac_artery_right", "Right Common Iliac Artery", "TotalSegmentator"),
            ("abdominal_arterial_tree", "Abdominal Arterial Tree", "BVM 2026 Abdominal Arteries"),
            ("celiac_trunk", "Celiac Trunk", "TotalSegmentator renal_arteries"),
            ("superior_mesenteric_artery", "Superior Mesenteric Artery", "TotalSegmentator renal_arteries"),
            ("renal_arteries", "Renal Arteries", "TotalSegmentator renal_arteries"),
        ):
            mask_file = next(out_dir.rglob(f"{key}.nii.gz"), None)
            if mask_file is None:
                missing.append((name, method))
                continue
            mask = segmentation_core.align_vessel_mask(nib.load(mask_file), source_image.shape, source_image.affine)
            if not np.any(mask):
                missing.append((name, method))
                continue
            labelmap_file = self._work / f"{key}_labelmap.npy"
            np.save(labelmap_file, mask)
            saved.append((name, labelmap_file, method))
        if not saved:
            raise RuntimeError("TotalSegmentator returned no nonempty artery masks")
        for name, path, method in saved:
            _save_vessel_mask(study, name, path, method)
        # Repair short segmentation gaps from left/right renal artery masks to
        # the aorta. Keep the original aorta and branch data otherwise intact.
        try:
            import numpy as np
            from scipy import ndimage
            aorta_path = next((path for name, path, _method in saved if name == "Aorta"), None)
            renal_entry = next((entry for entry in saved if entry[0] == "Renal Arteries"), None)
            if aorta_path and renal_entry:
                aorta_mask = np.load(aorta_path, mmap_mode='r')
                renal_name, renal_path, renal_method = renal_entry
                renal_mask = np.load(renal_path, mmap_mode='r')
                left, right = ndimage.label(renal_mask, structure=np.ones((3, 3, 3), dtype=bool))
                components = []
                for component_id in range(1, int(right) + 1):
                    component = left == component_id
                    if np.count_nonzero(component) >= 2:
                        components.append(component)
                spacing = _parse_spacing(study.spacing)
                repairs = []
                for component in components:
                    repaired, added, gap_mm = segmentation_core.connect_vessel_mask_to_aorta(
                        component, aorta_mask, spacing, max_gap_mm=8.0
                    )
                    if added:
                        renal_mask = renal_mask | repaired
                        repairs.append((gap_mm, added))
                if repairs:
                    np.save(renal_path, renal_mask)
                    total_added = sum(added for _gap, added in repairs)
                    max_gap = max(gap for gap, _added in repairs)
                    study.inference_status = (
                        f"Renal mask connected to aorta across up to {max_gap:.1f} mm "
                        f"({total_added:,} voxels added; review this bridge)."
                    )
                elif components:
                    nearest_gaps = []
                    for component in components:
                        _same, _added, gap_mm = segmentation_core.connect_vessel_mask_to_aorta(
                            component, aorta_mask, spacing, max_gap_mm=8.0
                        )
                        if gap_mm is not None:
                            nearest_gaps.append(gap_mm)
                    if nearest_gaps:
                        study.inference_status = (
                            f"Renal arteries remain disconnected: nearest aorta gap "
                            f"{min(nearest_gaps):.1f} mm, above the 8 mm auto-bridge limit. "
                            "Review and correct the mask manually."
                        )
        except Exception as exc:
            # A connection repair is an assistive refinement; do not discard
            # valid model outputs if this refinement cannot run.
            print(f"CT Workstation renal connection refinement skipped: {exc}")
        for name, method in missing:
            segment = study.segments.get(name)
            if segment and segment.source_method == method:
                segment.labelmap_path = ""
        return [name for name, _ in missing]

    def cancel(self, context):
        global _ACTIVE_AORTA_PROCESS
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
        _ACTIVE_AORTA_PROCESS = None
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        context.scene.ct_study.inference_pid = 0
        context.scene.ct_study.inference_status = "Aorta segmentation cancelled"


class CT_OT_update_surface_tools(bpy.types.Operator):
    bl_idname = "ct.update_surface_tools"
    bl_label = "Update Surface Tools"
    def execute(self, context):
        obj = context.object
        if not obj or not hasattr(obj, 'ct_surface_tools'):
            self.report({'ERROR'}, "Select a generated anatomy mesh")
            return {'CANCELLED'}
        mesh_pipeline.configure_surface_tools(obj)
        self.report({'INFO'}, "Surface Tools modifiers updated")
        return {'FINISHED'}


class CT_OT_cancel_aorta(bpy.types.Operator):
    bl_idname = "ct.cancel_aorta"
    bl_label = "Cancel Aorta Segmentation"
    def execute(self, context):
        global _ACTIVE_AORTA_PROCESS
        study = context.scene.ct_study
        process = _ACTIVE_AORTA_PROCESS
        if not process or process.poll() is not None:
            self.report({'WARNING'}, "No aorta inference process is recorded")
            study.inference_pid = 0
            return {'CANCELLED'}
        try:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            _ACTIVE_AORTA_PROCESS = None
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        study.inference_pid = 0
        study.inference_status = "Aorta segmentation cancelled"
        return {'FINISHED'}


class CT_OT_apply_surface_tools(bpy.types.Operator):
    bl_idname = "ct.apply_surface_tools"
    bl_label = "Apply Surface Tools"
    def execute(self, context):
        obj = context.object
        if not obj or not obj.type == 'MESH':
            self.report({'ERROR'}, "Select a generated anatomy mesh")
            return {'CANCELLED'}
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        for modifier in list(obj.modifiers):
            if modifier.name.startswith("SurfaceTools"):
                try:
                    bpy.ops.object.modifier_apply(modifier=modifier.name)
                except RuntimeError as exc:
                    self.report({'ERROR'}, str(exc))
                    return {'CANCELLED'}
        self.report({'INFO'}, "Surface Tools applied to mesh")
        return {'FINISHED'}


class CT_OT_export_surface(bpy.types.Operator):
    bl_idname = "ct.export_surface"
    bl_label = "Export Surface"
    filepath: StringProperty(subtype='FILE_PATH')
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self, context):
        obj = context.object
        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "Select a mesh first")
            return {'CANCELLED'}
        try:
            bpy.ops.wm.stl_export(
                filepath=self.filepath,
                export_selected_objects=True,
                global_scale=1000.0,
                apply_modifiers=True,
            )
        except AttributeError:
            self.report({'ERROR'}, "This Blender version does not expose the STL exporter")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Exported {obj.name}")
        return {'FINISHED'}


def _parse_spacing(value):
    try:
        return tuple(float(x.strip()) for x in value.strip('()').split(','))
    except Exception:
        return (1.0, 1.0, 1.0)


classes = (CT_OT_import_dicom, CT_OT_show_four_view, CT_OT_ct_four_pane_layout, CT_OT_toggle_slice_scrolling, CT_OT_enable_user_packages, CT_OT_install_totalsegmentator, CT_OT_set_totalsegmentator_license, CT_OT_add_segment, CT_OT_generate_mesh, CT_OT_generate_centerline, CT_OT_import_vessel_mask, CT_OT_export_labeling_case, CT_OT_export_training_case, CT_OT_aorta, CT_OT_cancel_aorta, CT_OT_update_surface_tools, CT_OT_apply_surface_tools, CT_OT_export_surface)

_addon_keymaps = []


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    keyconfig = bpy.context.window_manager.keyconfigs.addon
    if keyconfig:
        keymap = keyconfig.keymaps.new(name='Window', space_type='EMPTY')
        item = keymap.keymap_items.new("ct.toggle_slice_scrolling", type='S', value='PRESS', ctrl=True, shift=True)
        _addon_keymaps.append((keymap, item))


def unregister():
    for keymap, item in _addon_keymaps:
        keymap.keymap_items.remove(item)
    _addon_keymaps.clear()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

