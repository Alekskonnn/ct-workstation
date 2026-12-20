"""Optional DICOM reader. The add-on remains installable without pydicom/numpy."""
from pathlib import Path


def _slice_projection(ds, np):
    ipp = getattr(ds, 'ImagePositionPatient', None)
    orient = getattr(ds, 'ImageOrientationPatient', None)
    if ipp is not None and orient is not None and len(ipp) >= 3 and len(orient) >= 6:
        normal = np.cross(np.asarray(orient[:3], dtype=float), np.asarray(orient[3:6], dtype=float))
        return float(np.dot(np.asarray(ipp[:3], dtype=float), normal))
    return float(getattr(ds, 'InstanceNumber', 0))


def _series_geometry(items, np):
    """Return affine and spacing for arrays ordered along the DICOM slice normal."""
    first = items[0][1]
    orient = np.asarray(getattr(first, 'ImageOrientationPatient', [1, 0, 0, 0, 1, 0]), dtype=float)
    column_direction = orient[:3]
    row_direction = orient[3:6]
    pixel_spacing = getattr(first, 'PixelSpacing', [1.0, 1.0])
    positions = [
        np.asarray(getattr(ds, 'ImagePositionPatient', [0, 0, index]), dtype=float)
        for index, (_, ds) in enumerate(items)
    ]
    normal = np.cross(column_direction, row_direction)
    if len(items) > 1:
        slice_vector = np.median(np.diff(np.stack(positions), axis=0), axis=0)
        slice_spacing = float(np.linalg.norm(slice_vector))
        if slice_spacing == 0:
            slice_spacing = float(getattr(first, 'SliceThickness', 1.0))
            slice_vector = normal * slice_spacing
    else:
        slice_spacing = float(getattr(first, 'SpacingBetweenSlices', getattr(first, 'SliceThickness', 1.0)))
        slice_vector = normal * slice_spacing
    affine = np.eye(4, dtype=float)
    # Input array axes are (slice, row, column).
    affine[:3, 0] = slice_vector
    affine[:3, 1] = row_direction * float(pixel_spacing[0])
    affine[:3, 2] = column_direction * float(pixel_spacing[1])
    affine[:3, 3] = positions[0]
    spacing = (slice_spacing, float(pixel_spacing[0]), float(pixel_spacing[1]))
    return affine, spacing


def load_series(folder):
    try:
        import numpy as np
        import pydicom
    except ImportError as exc:
        raise RuntimeError("DICOM import requires numpy and pydicom in Blender's Python environment") from exc

    candidates = []
    for path in Path(folder).rglob('*'):
        if path.is_file():
            try:
                ds = pydicom.dcmread(str(path), stop_before_pixels=True, force=True)
                if hasattr(ds, 'PixelData') or hasattr(ds, 'Rows'):
                    candidates.append((path, ds))
            except Exception:
                continue
    if not candidates:
        raise RuntimeError("No readable DICOM instances found")

    groups = {}
    for path, ds in candidates:
        uid = str(getattr(ds, 'SeriesInstanceUID', 'unknown'))
        groups.setdefault(uid, []).append((path, ds))
    series_uid, items = max(groups.items(), key=lambda item: len(item[1]))
    items.sort(key=lambda item: _slice_projection(item[1], np))
    if len(items) > 1:
        projections = [_slice_projection(ds, np) for _, ds in items]
        gaps = np.diff(projections)
        if np.any(gaps <= 0):
            raise RuntimeError("DICOM slice positions are duplicated or inconsistent")
        median_gap = float(np.median(gaps))
        if not np.allclose(gaps, median_gap, rtol=0.05, atol=0.05):
            raise RuntimeError("DICOM series has nonuniform slice spacing")

    arrays = []
    for path, _ in items:
        ds = pydicom.dcmread(str(path), force=True)
        pixels = ds.pixel_array.astype(np.float32)
        arrays.append(pixels * float(getattr(ds, 'RescaleSlope', 1.0)) + float(getattr(ds, 'RescaleIntercept', 0.0)))
    volume = np.stack(arrays, axis=0)
    first = items[0][1]
    affine, spacing = _series_geometry(items, np)
    return {
        'volume': volume,
        'spacing': spacing,
        'series_uid': series_uid,
        'patient_name': str(getattr(first, 'PatientName', '')),
        'dimensions': tuple(int(v) for v in volume.shape),
        'orientation': tuple(float(v) for v in getattr(first, 'ImageOrientationPatient', [])),
        'voxel_to_patient': tuple(tuple(float(x) for x in row) for row in affine),
    }

