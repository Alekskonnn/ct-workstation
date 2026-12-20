"""Slice extraction and window/level display conversion for the CT viewer."""


def slice_pixels(volume, plane, index, window_center, window_width,
                 spacing=(1.0, 1.0, 1.0), max_side=512):
    import numpy as np

    volume = np.asarray(volume)
    if volume.ndim != 3:
        raise ValueError("Expected a 3D CT volume")
    z, y, x = volume.shape
    if plane == "AXIAL":
        image = volume[int(np.clip(index, 0, z - 1)), :, :]
        pixel_size = (spacing[1], spacing[2])
    elif plane == "CORONAL":
        image = volume[:, int(np.clip(index, 0, y - 1)), :]
        pixel_size = (spacing[0], spacing[2])
    elif plane == "SAGITTAL":
        image = volume[:, :, int(np.clip(index, 0, x - 1))]
        pixel_size = (spacing[0], spacing[1])
    else:
        raise ValueError(f"Unknown CT plane {plane}")
    image = np.asarray(image, dtype=np.float32)
    h, w = image.shape
    physical_h = h * float(pixel_size[0])
    physical_w = w * float(pixel_size[1])
    scale = max_side / max(physical_h, physical_w)
    nh, nw = max(1, int(round(physical_h * scale))), max(1, int(round(physical_w * scale)))
    yi = np.linspace(0, h - 1, nh).astype(int)
    xi = np.linspace(0, w - 1, nw).astype(int)
    image = image[np.ix_(yi, xi)]
    low = float(window_center) - max(float(window_width), 1.0) / 2
    high = float(window_center) + max(float(window_width), 1.0) / 2
    image = np.clip((image - low) / max(high - low, 1e-6), 0, 1)
    return image
