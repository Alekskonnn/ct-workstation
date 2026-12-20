"""Install this checkout's add-on and start the configured CT workflow.

Run with launch_ct_workstation.bat; this file uses Blender's bundled Python API.
"""
import addon_utils
import os
import shutil
import sys
import time
from pathlib import Path

import bpy


PROJECT_DIR = Path(__file__).resolve().parent
ADDON_SOURCE = PROJECT_DIR / "ct_workstation"
DICOM_DIR = Path.home() / "Downloads" / "ct-abdomen-c4kc-kits-series"
TOTALSEGMENTATOR_EXE = Path(os.environ.get("APPDATA", "")) / "Python" / "Python313" / "Scripts" / "TotalSegmentator.exe"
SESSION_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CTWorkstation" / "Sessions"


def _install_addon():
    if not ADDON_SOURCE.is_dir() or not (ADDON_SOURCE / "__init__.py").is_file():
        raise RuntimeError(f"Add-on source folder is missing: {ADDON_SOURCE}")
    if not DICOM_DIR.is_dir():
        raise RuntimeError(f"DICOM folder is missing: {DICOM_DIR}")
    if not TOTALSEGMENTATOR_EXE.is_file():
        raise RuntimeError(f"TotalSegmentator executable is missing: {TOTALSEGMENTATOR_EXE}")

    # Unregister any copy loaded from the previous install before replacing it.
    try:
        addon_utils.disable("ct_workstation", default_set=False)
    except Exception:
        pass
    for module_name in list(sys.modules):
        if module_name == "ct_workstation" or module_name.startswith("ct_workstation."):
            sys.modules.pop(module_name, None)

    scripts_dir = Path(bpy.utils.user_resource("SCRIPTS", path="addons", create=True))
    target = scripts_dir / "ct_workstation"
    staging = scripts_dir / "ct_workstation_installing"
    backup = scripts_dir / f"ct_workstation_previous_{time.strftime('%Y%m%d_%H%M%S')}"
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(
        ADDON_SOURCE,
        staging,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )
    if target.exists():
        target.rename(backup)
    try:
        staging.rename(target)
    except Exception:
        if backup.exists() and not target.exists():
            backup.rename(target)
        raise

    bpy.utils.refresh_script_paths()
    addon_utils.modules_refresh()
    addon_utils.enable("ct_workstation", default_set=True, persistent=True)
    bpy.ops.wm.save_userpref()

    version = tuple(target_module_version())
    print(f"CT Workstation {version} installed from {ADDON_SOURCE}", flush=True)


def target_module_version():
    import importlib
    importlib.invalidate_caches()
    module = importlib.import_module("ct_workstation")
    return module.bl_info["version"]


def _view3d_context():
    window = bpy.context.window
    if window is None:
        return None
    area = next((item for item in window.screen.areas if item.type == "VIEW_3D"), None)
    if area is None:
        return None
    region = next((item for item in area.regions if item.type == "WINDOW"), None)
    if region is None:
        return None
    return window, window.screen, area, region


def _start_segmentation():
    override = _view3d_context()
    if override is None:
        bpy.app.timers.register(_start_segmentation, first_interval=0.5)
        return None
    window, screen, area, region = override
    with bpy.context.temp_override(window=window, screen=screen, area=area, region=region):
        result = bpy.ops.ct.auto_aorta("INVOKE_DEFAULT")
    if "RUNNING_MODAL" not in result:
        print(f"Automatic segmentation did not start: {result}", flush=True)
    else:
        print("Automatic aorta and branch segmentation started.", flush=True)
    return None


def _open_four_pane_layout():
    override = _view3d_context()
    if override is None:
        bpy.app.timers.register(_open_four_pane_layout, first_interval=0.5)
        return None
    window, screen, area, region = override
    with bpy.context.temp_override(window=window, screen=screen, area=area, region=region):
        bpy.ops.ct.open_four_pane_layout("EXEC_DEFAULT")
    # The add-on splits the editor with Blender timers; give those splits time
    # to finish before starting the modal inference operator.
    bpy.app.timers.register(_start_segmentation, first_interval=2.0)
    return None


def _import_and_start():
    scene = bpy.context.scene
    study = scene.ct_study
    study.totalsegmentator_path = str(TOTALSEGMENTATOR_EXE)
    result = bpy.ops.ct.import_dicom("EXEC_DEFAULT", directory=str(DICOM_DIR) + "\\")
    if "FINISHED" not in result:
        print(f"DICOM import failed: {result}", flush=True)
        return None

    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    session_path = SESSION_DIR / "CTWorkstation_KiTS_Abdomen.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(session_path), check_existing=False)
    print(f"Imported DICOM series from {DICOM_DIR}", flush=True)
    print(f"Session saved to {session_path}", flush=True)
    bpy.app.timers.register(_open_four_pane_layout, first_interval=0.5)
    return None


try:
    _install_addon()
    bpy.app.timers.register(_import_and_start, first_interval=1.5)
except Exception as exc:
    print(f"CT Workstation quick launch failed: {exc}", flush=True)
    raise

