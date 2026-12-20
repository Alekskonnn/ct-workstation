"""Run the published BVM 2026 abdominal artery model on arterial-phase CT."""
import hashlib
import io
import json
import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path


ARCHIVE_URL = "https://zenodo.org/api/records/18712077/files/BVM2026_Networks.zip/content"
ARCHIVE_SIZE = 14647338594
MODEL_DATASET_MEMBER = "BVM2026_Networks/Dataset522_Abdominal_Artery_Segmentation_final/"
STANDARD_MODEL_MEMBER = MODEL_DATASET_MEMBER + "nnUNetTrainer__nnUNetPlans__3d_fullres"
MODEL_FILES = {
    "dataset.json": "208486b9c0943491fd8e136ff8d44310295e4900478f0611e8a5cf9996af7353",
    "plans.json": "3e814cec4e62055ff8b19035a03a57ebaa923da59bd9786f9c4ab49f02e0acd9",
    "fold_all/checkpoint_final.pth": "b8215e4e575a0078a0040a48d4f62ada7f1a35009e8f3ae0f81ec0cf765f721c",
}


class ModelArchive(io.RawIOBase):
    """Read the ZIP index and one model using HTTP range requests."""

    def __init__(self, session):
        self.session = session
        self.position = 0

    def tell(self):
        return self.position

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, offset, whence=0):
        self.position = (0, self.position, ARCHIVE_SIZE)[whence] + offset
        if self.position < 0:
            raise ValueError("Negative ZIP offset")
        return self.position

    def read(self, size=-1):
        limit = ARCHIVE_SIZE if size < 0 else min(self.position + size, ARCHIVE_SIZE)
        chunks = []
        while self.position < limit:
            start = self.position
            end = min(limit, start + 8 * 1024**2) - 1
            range_value = f"bytes {start}-{end}/{ARCHIVE_SIZE}"
            with self.session.get(
                ARCHIVE_URL, headers={"Range": f"bytes={start}-{end}"},
                params={"range_start": start, "range_end": end}, stream=True, timeout=(15, 90),
            ) as response:
                if response.status_code != 206 or response.headers.get("Content-Range") != range_value:
                    raise OSError(f"Zenodo rejected the model download range (HTTP {response.status_code})")
                data = response.content
            if len(data) != end - start + 1:
                raise OSError("Incomplete model download")
            chunks.append(data)
            self.position += len(data)
        return b"".join(chunks)


def verify_model(model):
    manifest_path = model / "ctw_model_manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected_files = manifest.get("files", {})
    else:
        # Backward compatibility with the older standard-model cache.
        expected_files = MODEL_FILES
    for name, expected in expected_files.items():
        path = model / name
        if not path.is_file():
            raise ValueError(f"Artery model file is missing: {name}")
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                raise ValueError(f"Artery model file failed its checksum: {name}")


def install_model(cache):
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    model = cache / "BVM2026_AbdominalArteries_SkeletonRecall"
    manifest_path = model / "ctw_model_manifest.json"
    if manifest_path.is_file():
        try:
            verify_model(model)
            return model
        except ValueError as exc:
            print(exc, flush=True)
    print("Downloading the Skeleton Recall abdominal artery model (about 230 MB, once).", flush=True)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="arteries-", dir=cache) as temp:
        staged = Path(temp)
        with requests.Session() as session:
            session.mount("https://zenodo.org/", HTTPAdapter(max_retries=Retry(
                total=2, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
            )))
            with zipfile.ZipFile(ModelArchive(session)) as archive:
                checkpoint_suffix = "/fold_all/checkpoint_final.pth"
                candidates = [
                    name[:-len(checkpoint_suffix)]
                    for name in archive.namelist()
                    if name.startswith(MODEL_DATASET_MEMBER)
                    and "SkeletonRecall" in name
                    and name.endswith(checkpoint_suffix)
                ]
                if candidates:
                    model_member = sorted(candidates)[0]
                    print("Using the topology-aware Skeleton Recall vessel model.", flush=True)
                else:
                    model_member = STANDARD_MODEL_MEMBER
                    print("Skeleton Recall checkpoint unavailable; falling back to the standard artery model.", flush=True)
                downloaded_hashes = {}
                for name in MODEL_FILES:
                    item = staged / name
                    item.parent.mkdir(parents=True, exist_ok=True)
                    member = archive.getinfo(f"{model_member}/{name}")
                    with archive.open(member) as source, item.open("wb") as target:
                        if name.endswith(".pth"):
                            started = time.monotonic()
                            written = 0
                            while block := source.read(8 * 1024**2):
                                target.write(block)
                                written += len(block)
                                eta = round((time.monotonic() - started) * (member.file_size - written) / written)
                                print(f"CT_PROGRESS {written} {member.file_size} {eta}", flush=True)
                        else:
                            shutil.copyfileobj(source, target)
                    with item.open("rb") as handle:
                        downloaded_hashes[name] = hashlib.file_digest(handle, "sha256").hexdigest()
                if model_member == STANDARD_MODEL_MEMBER:
                    verify_model(staged)
                else:
                    (staged / "ctw_model_manifest.json").write_text(json.dumps({
                        "model_member": model_member,
                        "files": downloaded_hashes,
                    }, indent=2), encoding="utf-8")
        for name in MODEL_FILES:
            target = model / name
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staged / name, target)
        if (staged / "ctw_model_manifest.json").is_file():
            os.replace(staged / "ctw_model_manifest.json", manifest_path)
    return model


def segment_arterial_tree(input_path, output_dir, cache):
    print("Preparing abdominal branch model.", flush=True)
    import SimpleITK as sitk
    import torch

    model = install_model(cache)
    for key in ("nnUNet_raw", "nnUNet_preprocessed", "nnUNet_results"):
        os.environ.setdefault(key, str(model))
    # TotalSegmentator registers its bundled custom nnU-Net trainers here,
    # including the Skeleton Recall trainer used by the preferred checkpoint.
    import totalsegmentator.nnunet  # noqa: F401
    from nnunetv2.inference.predict_from_raw_data import nnUNetPredictor

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # Favor inference speed on GPU. The dedicated TotalSegmentator renal task
    # supplies a focused pass for the major abdominal branch origins.
    tile_step = 0.5
    if device.type == "cpu":
        torch.set_num_threads(min(8, os.cpu_count() or 1))

    def make_predictor(target_device):
        predictor = nnUNetPredictor(
            device=target_device,
            perform_everything_on_device=target_device.type == "cuda",
            tile_step_size=tile_step,
            # nnU-Net test-time mirroring improves robustness across acquisition
            # orientation and anatomy at the cost of additional compute.
            use_mirroring=True,
            allow_tqdm=True,
        )
        predictor.initialize_from_trained_model_folder(str(model), use_folds=("all",))
        return predictor

    predictor = make_predictor(device)
    with tempfile.TemporaryDirectory(prefix="arterial-tree-", dir=output_dir) as temp:
        nrrd_ct = Path(temp) / "ct.nrrd"
        nrrd_mask = Path(temp) / "mask.nrrd"
        # SimpleITKIO uses array order directly. Normalize the acquisition axes
        # before prediction and retain the physical geometry for mask import.
        ct = sitk.DICOMOrient(sitk.ReadImage(str(input_path)), "LPS")
        sitk.WriteImage(ct, str(nrrd_ct))
        reader = predictor.plans_manager.image_reader_writer_class()
        image, properties = reader.read_images([str(nrrd_ct)])
        print(
            f"Segmenting the abdominal arterial tree on {device} "
            f"(tile step {tile_step}, GPU={'enabled' if device.type == 'cuda' else 'unavailable'}, test-time mirroring enabled for branch recall).", flush=True,
        )
        try:
            mask = predictor.predict_single_npy_array(image, properties, None, None, False)
        except (RuntimeError, torch.cuda.OutOfMemoryError) as exc:
            if device.type != "cuda" or not (
                isinstance(exc, torch.cuda.OutOfMemoryError)
                or "out of memory" in str(exc).lower()
            ):
                raise
            print("GPU memory was insufficient; retrying branch segmentation on CPU.", flush=True)
            print("CT_DEVICE cpu: branch model ran out of GPU memory", flush=True)
            del predictor
            torch.cuda.empty_cache()
            device = torch.device("cpu")
            torch.set_num_threads(min(8, os.cpu_count() or 1))
            predictor = make_predictor(device)
            print("Predicting abdominal branches on CPU (tile step 0.5, mirroring enabled).", flush=True)
            mask = predictor.predict_single_npy_array(image, properties, None, None, False)
        if not bool(mask.any()):
            raise RuntimeError("The artery model returned an empty branch mask for this CTA")
        print("Saving the abdominal branch mask.", flush=True)
        reader.write_seg(mask, str(nrrd_mask), properties)
        sitk.WriteImage(sitk.ReadImage(str(nrrd_mask)), str(output_dir / "abdominal_arterial_tree.nii.gz"))
