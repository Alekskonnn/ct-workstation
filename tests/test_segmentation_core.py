import numpy as np

from ct_workstation.segmentation_core import threshold


def test_threshold_inclusive_bounds():
    volume = np.array([-10, 0, 100, 150, 300], dtype=np.float32)
    assert threshold(volume, 0, 150).tolist() == [False, True, True, True, False]


def test_empty_threshold_is_empty():
    volume = np.zeros((3, 3, 3), dtype=np.float32)
    assert not threshold(volume, 100, 200).any()
