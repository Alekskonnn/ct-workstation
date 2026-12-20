"""Subprocess entry point for TotalSegmentator installed in Blender's Python."""
import sys
import os
import subprocess
import traceback
from pathlib import Path


def segment_renal_arteries(input_path, output_dir, executable="", device="cpu"):
    """Run TotalSegmentator's focused renal-vessel model on an aorta crop."""
    import SimpleITK as sitk

    print("Preparing aorta-centered renal artery crop.", flush=True)
    ct = sitk.DICOMOrient(sitk.ReadImage(str(input_path)), "LPS")
    aorta_path = output_dir / "aorta.nii.gz"
    if not aorta_path.is_file():
        raise RuntimeError("The aorta mask needed to crop the renal artery task is missing")
    aorta = sitk.DICOMOrient(sitk.ReadImage(str(aorta_path)), "LPS")
    if (aorta.GetSize() != ct.GetSize() or aorta.GetOrigin() != ct.GetOrigin()
            or aorta.GetSpacing() != ct.GetSpacing() or aorta.GetDirection() != ct.GetDirection()):
        aorta = sitk.Resample(aorta, ct, sitk.Transform(), sitk.sitkNearestNeighbor, 0, sitk.sitkUInt8)
    labels = sitk.Cast(aorta > 0, sitk.sitkUInt8)
    stats = sitk.LabelShapeStatisticsImageFilter()
    stats.Execute(labels)
    if not stats.HasLabel(1):
        raise RuntimeError("The aorta mask is empty; cannot create the renal artery model crop")
    x, y, z, sx, sy, sz = stats.GetBoundingBox(1)
    spacing = ct.GetSpacing()
    size = ct.GetSize()
    # The old 20 mm padding surrounded the aorta but clipped renal and visceral
    # arteries shortly after their origins. Give the branches room laterally
    # (L/R and anterior/posterior) while keeping the superior/inferior crop
    # tighter to limit inference memory and runtime. SimpleITK axis order is XYZ.
    margin_mm = (80.0, 80.0, 30.0)
    margin = [int(round(margin_mm[i] / spacing[i])) for i in range(3)]
    start = [max(0, value - margin[i]) for i, value in enumerate((x, y, z))]
    stop = [min(size[i], value + extent + margin[i])
            for i, (value, extent) in enumerate(zip((x, y, z), (sx, sy, sz)))]
    crop_size = [stop[i] - start[i] for i in range(3)]
    print(
        "Renal/visceral artery crop uses "
        f"{margin_mm[0]:.0f} mm lateral, {margin_mm[1]:.0f} mm anterior/posterior, "
        f"{margin_mm[2]:.0f} mm superior/inferior margins; crop voxels={crop_size}.",
        flush=True,
    )
    cropper = sitk.RegionOfInterestImageFilter()
    cropper.SetIndex(start)
    cropper.SetSize(crop_size)
    crop = cropper.Execute(ct)

    renal_dir = output_dir / "renal_arteries_task"
    renal_dir.mkdir(parents=True, exist_ok=True)
    crop_path = renal_dir / "aorta_crop.nii.gz"
    sitk.WriteImage(crop, str(crop_path))
    print(f"Predicting celiac, SMA, and renal arteries with TotalSegmentator on {device}.", flush=True)
    if executable:
        subprocess.run(
            [executable, "-i", str(crop_path), "-o", str(renal_dir),
             "--task", "renal_arteries", "--device", device, "--nr_thr_saving", "1"], check=True,
        )
    else:
        from totalsegmentator.python_api import totalsegmentator
        try:
            try:
                totalsegmentator(
                    str(crop_path), str(renal_dir), task="renal_arteries", device=device, nr_thr_saving=1,
                )
            except RuntimeError as exc:
                if "out of memory" not in str(exc).lower():
                    raise
                print("Renal task ran out of GPU memory; retrying it on CPU.", flush=True)
                totalsegmentator(
                    str(crop_path), str(renal_dir), task="renal_arteries", device="cpu", nr_thr_saving=1,
                )
        except SystemExit as exc:
            raise RuntimeError(
                "The TotalSegmentator renal_arteries task stopped. It requires a valid academic license key."
            ) from exc
    expected = ("celiac_trunk.nii.gz", "superior_mesenteric_artery.nii.gz", "renal_arteries.nii.gz")
    present = [name for name in expected if (renal_dir / name).is_file()]
    if not present:
        raise RuntimeError("The renal_arteries task finished without writing vessel masks")
    print("Renal artery task complete: " + ", ".join(present), flush=True)


def main():
    # Windows spawn reloads this file as __mp_main__ using the parent's updated
    # search path. Keep the sibling import and path changes in the entry point.
    from artery_model import segment_arterial_tree

    app_data = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CTWorkstation" / "TotalSegmentator"
    model_cache = Path(os.environ.setdefault("TOTALSEG_HOME_DIR", str(app_data)))
    model_cache.mkdir(parents=True, exist_ok=True)

    # The sibling totalsegmentator.py is the add-on backend, not the package.
    worker_directory = Path(__file__).resolve().parent
    sys.path[:] = [entry for entry in sys.path if Path(entry or ".").resolve() != worker_directory]
    cuda_packages = app_data.parent / "cuda_pydeps"
    if (cuda_packages / "torch" / "__init__.py").is_file():
        sys.path.insert(0, str(cuda_packages))
        # The external TotalSegmentator executable is another Python process.
        # Give it the same CUDA-enabled torch as this worker.
        os.environ["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(cuda_packages), os.environ.get("PYTHONPATH", "")) if part
        )

    input_path, output_path, task = sys.argv[1:4]
    output = Path(output_path)
    output.mkdir(parents=True, exist_ok=True)
    device = "cpu"
    try:
        import torch
        if torch.cuda.is_available():
            device = "gpu"
            print(f"CT_DEVICE cuda: {torch.cuda.get_device_name(0)}", flush=True)
        else:
            print(f"CT_DEVICE cpu: CUDA unavailable (PyTorch {torch.__version__}, CUDA build {torch.version.cuda})", flush=True)
    except (ImportError, OSError) as exc:
        print(f"CT_DEVICE cpu: PyTorch unavailable ({exc})", flush=True)
    labels = ["aorta", "iliac_artery_left", "iliac_artery_right"]
    if len(sys.argv) > 4:
        subprocess.run(
            [sys.argv[4], "-i", input_path, "-o", output_path, "--task", task,
             "--device", device, "--nr_thr_saving", "1", "--roi_subset", *labels],
            check=True,
        )
    else:
        from totalsegmentator.python_api import totalsegmentator

        totalsegmentator(input_path, output_path, task=task, roi_subset=labels, device=device, nr_thr_saving=1)

    try:
        segment_arterial_tree(Path(input_path), output, model_cache)
    except Exception:
        traceback.print_exc()
        (output / "arterial_tree_failed.txt").write_text(
            "Abdominal branch model failed. See totalsegmentator.log.", encoding="utf-8",
        )
    try:
        segment_renal_arteries(Path(input_path), output, sys.argv[4] if len(sys.argv) > 4 else "", device)
    except Exception as exc:
        traceback.print_exc()
        (output / "renal_arteries_failed.txt").write_text(str(exc), encoding="utf-8")


if __name__ == "__main__":
    main()
