bl_info = {
    "name": "CT Workstation",
    "author": "Aleksandr Belyaev",
    "version": (0, 16, 3),
    "blender": (5, 2, 0),
    "location": "View3D > Sidebar > CT Workstation",
    "description": "Slicer-like CT import, segmentation and aorta inference tools",
    "category": "Import-Export",
}

def register():
    import site
    import sys
    from pathlib import Path
    package_dir = Path(__file__).resolve().parent.parent / "ct_workstation_pydeps"
    if package_dir.is_dir() and str(package_dir) not in sys.path:
        sys.path.insert(0, str(package_dir))
    user_site = site.getusersitepackages()
    if user_site and user_site not in sys.path and Path(user_site).is_dir():
        sys.path.append(user_site)
    from . import properties, operators, panels
    properties.register()
    operators.register()
    panels.register()


def unregister():
    from . import properties, operators, panels
    panels.unregister()
    operators.unregister()
    properties.unregister()

