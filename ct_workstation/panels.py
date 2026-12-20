import bpy
from .license_status import has_saved_license


class CT_PT_workstation(bpy.types.Panel):
    bl_label = "CT Workstation"
    bl_idname = "CT_PT_workstation"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'CT Workstation'

    def draw(self, context):
        layout = self.layout
        study = context.scene.ct_study
        layout.label(text="Research / visualization use only", icon='ERROR')
        try:
            import pydicom  # noqa: F401
            dependencies_ready = True
        except ImportError:
            dependencies_ready = False
        if not dependencies_ready:
            layout.label(text="DICOM dependency missing: pydicom", icon='ERROR')
            layout.operator("ct.enable_user_packages", text="Enable Blender User Packages")
        layout.operator("ct.import_dicom", text="Import DICOM Series", icon='FILE_FOLDER')
        layout.label(text="First step: choose the folder containing one CT series.", icon='INFO')
        layout.separator()
        if study.loaded:
            box = layout.box()
            box.label(text="Study")
            box.label(text=f"Patient: {study.patient_name or 'Unknown'}")
            box.label(text=f"Dimensions: {study.dimensions}")
            box.label(text=f"Spacing: {study.spacing}")
            layout.prop(study, "window_center", text="Window Center")
            layout.prop(study, "window_width", text="Window Width")
            layout.label(text="Separate slice panes")
            layout.prop(study, "slice_index", text="Axial slice")
            layout.prop(study, "coronal_index", text="Coronal slice")
            layout.prop(study, "sagittal_index", text="Sagittal slice")
            layout.operator("ct.show_four_view", text="Refresh CT Slices", icon='FILE_REFRESH')
            layout.operator("ct.open_four_pane_layout", text="Open 4-Pane CT Layout", icon='WINDOW')
            layout.operator("ct.auto_aorta", icon='MOD_BUILD')
            curve_box = layout.box()
            curve_box.label(text="Arterial Curve")
            curve_box.operator("ct.generate_centerline", text="Create Arterial Curve", icon='CURVE_DATA')
            curve_box.prop(study, "centerline_spacing_mm", text="Point spacing")
            layout.label(text="For branches, use arterial-phase CTA")
            layout.operator("ct.import_vessel_mask", icon='IMPORT')
            training = layout.box()
            training.label(text="Build a reviewed training set")
            training.prop(study, "training_dataset_dir", text="Data root")
            training.prop(study, "training_dataset_name", text="Dataset name")
            training.operator("ct.export_labeling_case", icon='EXPORT')
            training.operator("ct.export_training_case", icon='CHECKMARK')
            if study.inference_pid:
                progress = layout.box()
                progress.label(text=study.inference_status, icon='TIME')
                fraction = study.inference_progress
                progress.progress(factor=max(0.0, fraction), type='BAR',
                                  text=f"{fraction:.0%}" if fraction >= 0 else "")
                progress.label(text=study.inference_eta or "Estimating stage time…")
                if study.inference_run_eta:
                    progress.label(text=study.inference_run_eta)
                progress.operator("ct.cancel_aorta", icon='CANCEL')
            layout.prop(study, "totalsegmentator_path", text="AI executable")
            layout.operator("ct.install_totalsegmentator", icon='IMPORT')
            renal_license = layout.box()
            key_configured = has_saved_license()
            renal_license.label(
                text="Key saved on this computer" if key_configured else "No local academic key saved",
                icon='CHECKMARK' if key_configured else 'KEY_HLT',
            )
            renal_license.label(text="Saved status does not confirm validity", icon='INFO')
            renal_license.operator("ct.set_totalsegmentator_license", text="Set Academic License Key", icon='KEY_HLT')
            if not study.inference_pid:
                layout.label(text=study.inference_status)
            layout.label(text=f"Compute: {study.inference_device}")
            layout.operator("ct.add_segment", icon='ADD')
            for i, seg in enumerate(study.segments):
                row = layout.row(align=True)
                row.prop(seg, "name", text="")
                row.prop(seg, "minimum_hu", text="Min")
                row.prop(seg, "maximum_hu", text="Max")
                if i == study.segment_index:
                    row.label(text="*")
            layout.prop(study, "segment_index", text="Segment")
            layout.prop(study, "hollow_vessels", text="Proportional vessel wall")
            if study.hollow_vessels:
                layout.prop(study, "vessel_wall_fraction", text="Wall / radius")
            layout.operator("ct.generate_mesh", icon='MESH_DATA')
            layout.label(text="Mesh smoothing is in the dialog and Surface Tools.", icon='INFO')
        if context.object and hasattr(context.object, 'ct_surface_tools'):
            tools = context.object.ct_surface_tools
            box = layout.box()
            box.label(text="Surface Tools")
            box.prop(tools, "smoothing")
            box.prop(tools, "use_laplacian")
            box.prop(tools, "laplacian_iterations")
            box.prop(tools, "use_remesh")
            if tools.use_remesh:
                box.prop(tools, "remesh_voxel_size")
            box.prop(tools, "use_decimate")
            box.prop(tools, "decimate_ratio")
            box.operator("ct.update_surface_tools", icon='MODIFIER')
            box.operator("ct.apply_surface_tools", icon='CHECKMARK')
            box.operator("ct.export_surface", icon='EXPORT')


class CT_PT_four_view(bpy.types.Panel):
    bl_label = "CT Four-View"
    bl_idname = "CT_PT_four_view"
    bl_space_type = 'IMAGE_EDITOR'
    bl_region_type = 'UI'
    bl_category = 'CT Workstation'

    def draw(self, context):
        layout = self.layout
        study = context.scene.ct_study
        layout.label(text="Hover a plane and use the wheel")
        layout.prop(study, "window_center", text="Window Center")
        layout.prop(study, "window_width", text="Window Width")
        layout.prop(study, "slice_index", text="Axial")
        layout.prop(study, "coronal_index", text="Coronal")
        layout.prop(study, "sagittal_index", text="Sagittal")
        layout.operator("ct.toggle_slice_scrolling", text="Disable Scrolling" if context.window_manager.ct_slice_scroll_enabled else "Enable Scrolling", icon='EVENT_W')
        layout.label(text="Shortcut: Ctrl+Shift+S")
        layout.operator("ct.show_four_view", text="Refresh All Slices", icon='FILE_REFRESH')


classes = (CT_PT_workstation, CT_PT_four_view)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

