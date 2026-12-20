import numpy as np

from ct_workstation.dicom_io import _series_geometry, _slice_projection
from ct_workstation.segmentation_core import lps_affine_to_ras, patient_mesh_vertices


class Instance:
    def __init__(self, position, instance, orientation=(1, 0, 0, 0, 1, 0)):
        self.ImagePositionPatient = position
        self.InstanceNumber = instance
        self.ImageOrientationPatient = orientation
        self.PixelSpacing = (0.7, 0.8)
        self.SliceThickness = 1.0


def test_geometry_uses_patient_normal_and_pixel_spacing():
    items = [(None, Instance((0, 0, z), i)) for i, z in enumerate((2.0, 4.5, 7.0))]
    affine, spacing = _series_geometry(items, np)
    assert spacing == (2.5, 0.7, 0.8)
    assert np.allclose(affine[:3, 0], (0, 0, 2.5))
    assert np.allclose(affine[:3, 1], (0, 0.7, 0))
    assert np.allclose(affine[:3, 2], (0.8, 0, 0))
    assert np.allclose(affine[:3, 3], (0, 0, 2.0))


def test_slice_projection_handles_oblique_series():
    instance = Instance((10, 0, 0), 1, orientation=(0, 1, 0, 0, 0, 1))
    assert _slice_projection(instance, np) == 0.0


def test_mesh_vertices_apply_spacing_once_and_origin_once():
    affine = np.array([
        [0.0, 0.0, 0.8, 4.0],
        [0.0, 0.7, 0.0, 5.0],
        [2.5, 0.0, 0.0, 12.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    input_vertices = np.array([[2.5, 0.7, 0.8], [5.0, 1.4, 1.6]])
    result = patient_mesh_vertices(input_vertices, affine)
    assert np.allclose(result, [[-4.64, -5.0, 14.5], [-5.28, -5.0, 17.0]])


def test_lps_to_ras_affine_conversion():
    lps = np.array([
        [0.0, 0.0, 0.8, 4.0],
        [0.0, 0.7, 0.0, 5.0],
        [2.5, 0.0, 0.0, 12.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    ras = lps_affine_to_ras(lps)
    assert np.allclose(ras[:3, 3], (-4.0, -5.0, 12.0))
    assert np.allclose(ras[:3, :3], [[0, 0, -0.8], [0, -0.7, 0], [2.5, 0, 0]])
