"""Create a tiny two-slice CT DICOM series for local integration testing."""
from pathlib import Path
import sys

import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid


def build_series(output_directory):
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    study_uid = generate_uid()
    series_uid = generate_uid()
    for index, z_value in enumerate((12.0, 14.5), start=1):
        sop_uid = generate_uid()
        meta = FileMetaDataset()
        meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.2"
        meta.MediaStorageSOPInstanceUID = sop_uid
        meta.TransferSyntaxUID = ExplicitVRLittleEndian
        meta.ImplementationClassUID = generate_uid()
        path = output / f"slice_{index:03d}.dcm"
        ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
        ds.SOPClassUID = meta.MediaStorageSOPClassUID
        ds.SOPInstanceUID = sop_uid
        ds.StudyInstanceUID = study_uid
        ds.SeriesInstanceUID = series_uid
        ds.Modality = "CT"
        ds.PatientName = "Synthetic^CT"
        ds.PatientID = "SYNTHETIC"
        ds.Rows = 8
        ds.Columns = 10
        ds.InstanceNumber = index
        ds.ImagePositionPatient = [4.0, 5.0, z_value]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
        ds.PixelSpacing = [0.7, 0.8]
        ds.SliceThickness = 2.5
        ds.RescaleSlope = 2
        ds.RescaleIntercept = -1000
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.BitsAllocated = 16
        ds.BitsStored = 16
        ds.HighBit = 15
        ds.PixelRepresentation = 1
        ds.PixelData = (np.full((8, 10), index * 100, dtype="<i2")).tobytes()
        ds.save_as(path, enforce_file_format=True)
    return output


if __name__ == "__main__":
    print(build_series(sys.argv[1]))
