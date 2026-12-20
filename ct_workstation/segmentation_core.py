def threshold(volume, low, high):
    import numpy as np
    return (volume >= low) & (volume <= high)


def keep_largest(mask):
    import numpy as np
    from scipy import ndimage
    labels, count = ndimage.label(mask)
    if count == 0:
        return mask
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    return labels == int(sizes.argmax())


def connect_vessel_mask_to_aorta(vessel_mask, aorta_mask, spacing=(1, 1, 1), max_gap_mm=8.0):
    """Bridge a short mask gap from a branch to the nearest aorta surface.

    Existing segmentation voxels are preserved. Added voxels are restricted to
    a tube around the shortest physical-space path between the masks, with a
    radius estimated from the branch mask and capped to avoid a broad blob.
    Returns (repaired_mask, added_voxel_count, gap_mm). If the gap exceeds the
    limit or either mask is empty, the branch is returned unchanged.
    """
    import numpy as np
    from scipy import ndimage

    branch = np.asarray(vessel_mask, dtype=bool)
    aorta = np.asarray(aorta_mask, dtype=bool)
    if branch.shape != aorta.shape or branch.ndim != 3:
        raise ValueError("Branch and aorta masks must share the same 3D geometry")
    if not np.any(branch) or not np.any(aorta) or max_gap_mm <= 0:
        return branch.copy(), 0, None
    spacing = tuple(float(v) for v in spacing)
    if len(spacing) != 3 or any(v <= 0 for v in spacing):
        raise ValueError("Invalid voxel spacing")

    # Distance from every voxel to aorta, retaining nearest aorta coordinates.
    distance, nearest = ndimage.distance_transform_edt(~aorta, sampling=spacing, return_indices=True)
    branch_points = np.argwhere(branch)
    dvals = distance[tuple(branch_points.T)]
    nearest_index = int(np.argmin(dvals))
    gap_mm = float(dvals[nearest_index])
    if gap_mm <= 0 or gap_mm > float(max_gap_mm):
        return branch.copy(), 0, gap_mm

    start = branch_points[nearest_index].astype(float)
    end = nearest[(slice(None),) + tuple(branch_points[nearest_index])].astype(float)
    # Convert physical-length sampling into voxel-axis coordinates.
    physical_delta = (end - start) * np.asarray(spacing)
    length = float(np.linalg.norm(physical_delta))
    if length > 0:
        # Extend slightly into the aorta mask so later surface smoothing cannot
        # leave a hairline gap where the two surfaces merely touch.
        end += physical_delta / length * (1.0 / np.asarray(spacing))
        physical_delta = (end - start) * np.asarray(spacing)
        length = float(np.linalg.norm(physical_delta))
    samples = max(2, int(np.ceil(length / (min(spacing) * 0.5))) + 1)
    coords = np.linspace(start, end, samples)

    # Estimate branch caliber close to its endpoint and build a narrow tube.
    inside_distance = ndimage.distance_transform_edt(branch, sampling=spacing)
    near_endpoint = dvals <= gap_mm + 3.0
    endpoint_points = branch_points[near_endpoint]
    endpoint_region = inside_distance[tuple(endpoint_points.T)] if endpoint_points.size else np.asarray([])
    radius_mm = float(np.percentile(endpoint_region, 75)) if endpoint_region.size else min(spacing)
    radius_mm = min(max(radius_mm * 1.25, 1.0), 3.0)
    # Work only in the bridge's local bounding box; allocating coordinate
    # grids for a whole CT here can consume several gigabytes.
    spacing_array = np.asarray(spacing, dtype=float)
    padding = np.ceil(radius_mm / spacing_array).astype(int) + 1
    lower = np.maximum(0, np.floor(np.minimum(start, end)).astype(int) - padding)
    upper = np.minimum(np.asarray(branch.shape), np.ceil(np.maximum(start, end)).astype(int) + padding + 1)
    slices = tuple(slice(int(lo), int(hi)) for lo, hi in zip(lower, upper))
    local_axes = [np.arange(lo, hi, dtype=np.float32) for lo, hi in zip(lower, upper)]
    grid = np.meshgrid(*local_axes, indexing="ij", sparse=True)
    bridge = np.zeros(tuple(int(hi - lo) for lo, hi in zip(lower, upper)), dtype=bool)
    for point in coords:
        squared = np.zeros(bridge.shape, dtype=np.float32)
        for axis in range(3):
            squared += ((grid[axis] - point[axis]) * spacing[axis]) ** 2
        bridge |= squared <= radius_mm ** 2
    repaired = branch.copy()
    # Include the original mask explicitly and update only the local block.
    repaired[slices] |= bridge
    added = int(np.count_nonzero(repaired) - np.count_nonzero(branch))
    return repaired, added, gap_mm


def mask_to_mesh(mask, spacing=(1, 1, 1), smoothing=0.35):
    import numpy as np
    try:
        from skimage.measure import marching_cubes
    except ImportError as exc:
        raise RuntimeError("Mesh generation requires scikit-image") from exc
    solid = np.asarray(mask, dtype=bool)
    if not np.any(solid):
        raise RuntimeError("The segment mask is empty")
    # Mild physical-space smoothing removes voxel stair steps for the display
    # mesh while leaving the editable source labelmap untouched.
    if smoothing and smoothing > 0:
        from scipy import ndimage
        sigma = tuple(float(smoothing) / float(axis_spacing) for axis_spacing in spacing)
        field = ndimage.gaussian_filter(solid.astype(np.float32), sigma=sigma)
        verts, faces, _, _ = marching_cubes(field, level=0.5, spacing=spacing)
    else:
        verts, faces, _, _ = marching_cubes(solid.astype(np.float32), level=0.5, spacing=spacing)
    return verts, faces


def proportional_vessel_wall(mask, spacing=(1, 1, 1), wall_fraction=0.18):
    """Create a proportional shell from a vessel mask using local distance radii.

    Each vessel voxel is retained in the wall when its distance to the exterior
    is within wall_fraction of its local inscribed radius. This makes the wall
    follow caliber changes rather than applying a fixed physical thickness.
    """
    import numpy as np
    from scipy import ndimage

    if not 0.01 <= wall_fraction <= 0.9:
        raise ValueError("Wall fraction must be between 1% and 90%")
    solid = np.asarray(mask, dtype=bool)
    if not np.any(solid):
        raise ValueError("The vessel mask is empty")
    # EDT honors anisotropic CT voxel spacing (array axes are z, y, x).
    distance = ndimage.distance_transform_edt(solid, sampling=spacing)
    # Smooth the distance field to estimate local caliber, then erode each
    # cross-section by a radius-relative amount. A softly varying threshold
    # avoids abrupt steps where branches meet.
    radius = ndimage.gaussian_filter(distance, sigma=2.0)
    inner = solid & (distance < radius * (1.0 - wall_fraction))
    shell = solid & ~inner
    # Preserve a sealed outer envelope so the resulting wall has inner and
    # outer surfaces with closed ends suitable for visualization/printing.
    return shell


def vessel_centerline(mask, spacing=(1, 1, 1), stride_mm=1.0):
    """Extract a voxel skeleton and estimate local diameters in millimeters."""
    import numpy as np
    from scipy import ndimage
    try:
        from skimage.morphology import skeletonize_3d
        skeletonize_mask = skeletonize_3d
    except ImportError:
        from skimage.morphology import skeletonize
        skeletonize_mask = lambda data: skeletonize(data, method="lee")

    solid = np.asarray(mask, dtype=bool)
    if solid.ndim != 3 or not np.any(solid):
        raise ValueError("The vessel mask is empty or not 3D")
    spacing = tuple(float(v) for v in spacing)
    if len(spacing) != 3 or any(v <= 0 for v in spacing):
        raise ValueError("Invalid voxel spacing")
    distance = ndimage.distance_transform_edt(solid, sampling=spacing)
    skeleton = skeletonize_mask(solid)
    if not np.any(skeleton):
        raise ValueError("Could not extract a centerline from this mask")
    # Split disconnected anatomy so each centerline curve stays anatomically local.
    labels, count = ndimage.label(skeleton, structure=np.ones((3, 3, 3), dtype=bool))
    result = []
    for label in range(1, count + 1):
        component = np.argwhere(labels == label)
        if len(component) < 2:
            continue
        # Split the skeleton graph into ordered polylines at endpoints and
        # junctions. This avoids DFS backtracking jumps across branch points.
        coords = {tuple(int(x) for x in p) for p in component}
        adjacency = {}
        for p in coords:
            neighbors = []
            for dz in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        q = (p[0]+dz, p[1]+dy, p[2]+dx)
                        if q in coords and q != p:
                            neighbors.append(q)
            adjacency[p] = neighbors
        junctions = {p for p, n in adjacency.items() if len(n) != 2}
        visited_edges = set()
        chains = []
        for node in sorted(junctions):
            for neighbor in sorted(adjacency[node]):
                edge = tuple(sorted((node, neighbor)))
                if edge in visited_edges:
                    continue
                chain = [node, neighbor]
                visited_edges.add(edge)
                previous, current = node, neighbor
                while current not in junctions:
                    options = [p for p in adjacency[current] if p != previous]
                    if not options:
                        break
                    nxt = options[0]
                    edge = tuple(sorted((current, nxt)))
                    if edge in visited_edges:
                        break
                    visited_edges.add(edge)
                    chain.append(nxt)
                    previous, current = current, nxt
                if len(chain) >= 2:
                    chains.append(chain)
        for p in sorted(coords):
            for q in adjacency[p]:
                edge = tuple(sorted((p, q)))
                if edge in visited_edges:
                    continue
                chain = [p, q]
                visited_edges.add(edge)
                previous, current = p, q
                while current != p:
                    options = [n for n in adjacency[current] if n != previous]
                    if not options:
                        break
                    nxt = options[0]
                    edge = tuple(sorted((current, nxt)))
                    if edge in visited_edges:
                        break
                    visited_edges.add(edge)
                    chain.append(nxt)
                    previous, current = current, nxt
                if len(chain) >= 2:
                    chains.append(chain)
        for chain in chains:
            ijk = np.asarray(chain, dtype=float)
            xyz_mm = ijk * np.asarray(spacing)
            radii = np.asarray([distance[tuple(p)] for p in chain], dtype=float)
            lengths = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xyz_mm, axis=0), axis=1))]
            keep = np.r_[True, np.diff(lengths) > 1e-6]
            xyz_mm, radii, lengths = xyz_mm[keep], radii[keep], lengths[keep]
            if len(lengths) < 2:
                continue
            samples = np.arange(0, lengths[-1], max(0.25, float(stride_mm)))
            if len(samples) == 0 or samples[-1] < lengths[-1]:
                samples = np.r_[samples, lengths[-1]]
            sampled = np.column_stack([np.interp(samples, lengths, xyz_mm[:, a]) for a in range(3)])
            diameter = 2.0 * np.interp(samples, lengths, radii)
            result.append((sampled, diameter))
    if not result:
        raise ValueError("No usable centerline paths were found")
    return result


def patient_mesh_vertices(vertices_zyx_mm, voxel_to_patient, volume_shape=None):
    """Map voxel-space mm points to centered Blender meters.

    DICOM coordinates are absolute patient millimeters. Blender geometry uses
    meters here, with the center of the CT volume placed at the world origin.
    """
    import numpy as np
    affine = np.asarray(voxel_to_patient, dtype=float)
    basis = affine[:3, :3]
    spacing = np.linalg.norm(basis, axis=0)
    if np.any(spacing <= 0):
        raise ValueError("The source CT affine has invalid voxel spacing")
    directions = basis / spacing[np.newaxis, :]
    points = (directions @ np.asarray(vertices_zyx_mm, dtype=float).T).T
    points += affine[:3, 3]
    points[:, :2] *= -1.0
    if volume_shape is not None:
        center_index = (np.asarray(volume_shape, dtype=float) - 1.0) * 0.5
        center_patient = affine[:3, :3] @ center_index + affine[:3, 3]
        center_patient[:2] *= -1.0
        points -= center_patient
    return points * 0.001


def lps_affine_to_ras(voxel_to_patient_lps):
    """Convert a voxel-to-DICOM-LPS affine to the RAS+ convention used by NIfTI."""
    import numpy as np
    affine = np.asarray(voxel_to_patient_lps, dtype=float)
    lps_to_ras = np.diag((-1.0, -1.0, 1.0, 1.0))
    return lps_to_ras @ affine


def align_vessel_mask(image, shape, ras_affine):
    import numpy as np
    from nibabel.processing import resample_from_to

    if len(image.shape) != 3:
        raise ValueError("Choose a 3D scalar labelmap. Export individual segments as labelmaps first.")
    if image.shape != shape or not np.allclose(image.affine, ras_affine):
        image = resample_from_to(image, (shape, ras_affine), order=0)
    return np.asanyarray(image.dataobj) > 0


def read_vessel_mask(path, shape, voxel_to_patient):
    import nibabel as nib
    import numpy as np

    if path.suffix.lower() == ".nrrd":
        try:
            import SimpleITK as sitk
        except ImportError as exc:
            raise RuntimeError("NRRD requires SimpleITK. You can also import a NIfTI labelmap.") from exc
        nrrd = sitk.ReadImage(str(path))
        if nrrd.GetDimension() != 3 or nrrd.GetNumberOfComponentsPerPixel() != 1:
            raise ValueError("Export a 3D scalar labelmap from Slicer before importing")
        affine = np.eye(4)
        direction = np.asarray(nrrd.GetDirection()).reshape(3, 3)
        affine[:3, :3] = (direction * nrrd.GetSpacing())[:, ::-1]
        affine[:3, 3] = nrrd.GetOrigin()
        image = nib.Nifti1Image(sitk.GetArrayFromImage(nrrd), lps_affine_to_ras(affine))
        del nrrd
    else:
        image = nib.load(str(path))
    mask = align_vessel_mask(image, shape, lps_affine_to_ras(voxel_to_patient))
    if not np.any(mask):
        raise ValueError("The vessel mask is empty on the current CT grid")
    return mask

