# CT Workstation for Blender

An open-source Blender 5.2 add-on (version 0.16.3) for importing CT DICOM series, reviewing four-plane slices, segmenting vessels, and generating 3D meshes.

CT Workstation is a project from **White Enterprise**.

Copyright (c) 2026 Abel. Licensed under the MIT License; see [LICENSE](LICENSE). You may use, modify, and redistribute the project under that license, while preserving its copyright and license notices. Please credit CT Workstation as the original project and describe your changes; do not present the original project as your invention.

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidance and safe data-sharing rules. A recording-ready walkthrough is in [docs/VIDEO_FULL_WALKTHROUGH.md](docs/VIDEO_FULL_WALKTHROUGH.md), with launch and post drafts in [docs/VIDEO_LAUNCH_PACKAGE.md](docs/VIDEO_LAUNCH_PACKAGE.md).

Internal design decisions and risk records are maintained privately by the project creator and are not included in the public release.

## Requirements

- Blender 5.2 is verified. Earlier Blender 4.x versions may work but have not been tested.
- Python packages available to Blender's Python: `numpy`, `pydicom`, `scipy`, `scikit-image`, and `nibabel`.
- TotalSegmentator installed in a Python environment that can read the converted NIfTI volume. The add-on does not install or redistribute its model weights.

Install the packages into Blender's bundled Python, not just a separate system Python. Find Blender's Python executable in Blender Preferences under **File Paths → Scripts**, or use the Python executable shipped in Blender's installation directory. Then run:

```powershell
& "PATH_TO_BLENDER_PYTHON.exe" -m pip install numpy pydicom scipy scikit-image nibabel
```

For a typical Windows Blender 5.2 installation, install into Blender's own package directory with:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -m pip install --target "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\Lib\site-packages" pydicom nibabel scipy scikit-image
```

Blender 5.2 already includes NumPy. If the installation is denied, rerun PowerShell as an administrator. Close and reopen Blender after installing the packages. The add-on also checks its bundled `ct_workstation_pydeps` folder and Blender's user-site directory when it registers.

The add-on has been registration-tested in Blender 5.2.2, and DICOM loading has been exercised with a generated two-slice CT fixture. Automatic segmentation still requires a separate TotalSegmentator installation and model weights.

Install TotalSegmentator separately following its own documentation and license terms. In the CT Workstation panel, **Install TotalSegmentator** starts `pip install --user TotalSegmentator` using Blender's Python. Check the installation log shown in the panel status area and restart Blender after it finishes. TotalSegmentator's deep-learning dependencies are large and may require a compatible CUDA/PyTorch setup. Alternatively, use **AI executable** to point the add-on to an existing compatible installation.

## Install the add-on

1. In Blender, open **Edit → Preferences → Add-ons**.
2. Choose **Install from Disk** (or **Install…** in earlier Blender 4.x builds).
3. Select `ct_workstation_addon.zip` and install it.
4. Enable **CT Workstation** in the add-on list.
5. In a 3D View, press `N` and open the **CT Workstation** tab.

### One-click Windows launch for the KiTS CT folder

Double-click [`launch_ct_workstation.bat`](launch_ct_workstation.bat) from this project folder. It starts a fresh Blender 5.2 window, installs the current `ct_workstation` source into Blender's user add-ons folder, imports `%USERPROFILE%\Downloads\ct-abdomen-c4kc-kits-series\`, opens the four-pane viewer, saves a local recovery scene under `%LOCALAPPDATA%\CTWorkstation\Sessions\`, and starts **Segment Aorta and Branches**. It uses the TotalSegmentator executable at `%APPDATA%\Python\Python313\Scripts\TotalSegmentator.exe`. Edit the paths at the top of `launch_ct_workstation.py` or `launch_ct_workstation.bat` if you move Blender, the scan folder, or the executable. The launcher leaves any already-open Blender window untouched.

## Segment an aorta

1. Click **Import DICOM Series** and choose the folder containing the CT DICOM files. The add-on selects the series with the most instances in that folder.
2. After import, use the sidebar's **Open 4-Pane CT Layout** button. It creates or reopens a dedicated workspace named **4-paned view**, with axial, coronal, sagittal, and 3D views. The slice editors are separate Blender Image Editors; your original workspace is preserved.
3. Press `Ctrl+Shift+S` once to enable hover-to-scroll for all slice panes. Move the pointer over a slice pane and use the wheel to scroll that plane. The other slice indices stay unchanged. Press `Ctrl+Shift+S` again or click **Disable Scrolling** to turn navigation off. The pane sidebar also provides slice-index fields and window/level controls. After editing those fields, click **Refresh All Slices**.
4. Slice images use DICOM pixel spacing and are rendered at a 512-pixel preview resolution for responsive navigation. The source volume remains full resolution for inference and mesh generation.
5. If the sidebar reports a missing `pydicom` dependency after you installed packages with `--user`, click **Enable Blender User Packages** and restart Blender. The recommended installation command above targets Blender's bundled package directory directly.
6. If TotalSegmentator is not discoverable through `PATH`, set **AI executable** to its full executable path in the sidebar.
7. Click **Segment Aorta and Branches**. The add-on runs TotalSegmentator for the aorta and common iliacs, the BVM 2026 model for the wider arterial tree, and TotalSegmentator's focused renal artery task on an aorta-centered crop. The first branch run downloads about 230 MB of BVM weights; the renal task downloads its own weights when first used. Renal-task use requires a free TotalSegmentator academic key for research/non-commercial use; configure it in the worker's Python environment as described below. After import, the add-on attempts to bridge disconnected renal-mask components to the aorta when the nearest gap is at most 8 mm. Check the inference status and inspect any added bridge in the slice views; larger gaps are left unchanged for manual correction.
8. Blender shows the current segmentation stage, its progress and a stage ETA when available. After a completed run without downloads, a repeat on the same study and device also shows an approximate whole-run ETA. Click **Cancel Aorta Segmentation** or press `Esc` to stop the active run.
9. Click **Generate Segment Mesh** and choose **All segmented vessels** (the default) to combine the aorta, iliacs, and abdominal branch model mask, including detected renal arteries, into one mesh. **Aorta only** deliberately omits all branch masks. **Whole CT threshold** uses the selected segment's HU limits across the scan. Generated anatomy is centered at the Blender world origin and uses meters in the scene; STL export converts it back to millimeters. In the combined-vessels dialog, **Bridge renal mask to aorta** adds a mesh-only bridge for disconnected renal-mask components up to the selected distance (20 mm by default). Check the status and review every bridge against the CT; saved masks are not changed. Voxel remesh is off by default because coarse settings can erase thin anatomy. First inspect the generated mesh with remesh disabled; if needed, enable **Smooth blocky surface (voxel remesh)** and begin at 0.3 mm. After generation, the selected mesh's **Surface Tools** section in the sidebar has the same controls. Toggle the checkbox and click **Update Surface Tools** to change an existing mesh. Larger voxel sizes smooth more but can remove small vessels or thin sections. Remesh and smoothing are non-destructive mesh modifiers. Surface extraction applies mild physical-space smoothing; the editable labelmaps are unchanged.
10. To make a hollow vessel model, enable **Proportional vessel wall** in the mesh dialog. **Wall / radius** controls the wall thickness relative to each local vessel radius (18% by default), so larger vessels receive thicker walls. This is a voxel-derived approximation; inspect the result, especially in branches near the CT resolution.
11. To extract a path, use **Arterial Curve → Create Arterial Curve** in the sidebar. Blender add-ons cannot register a new native Curve datablock type, so CT Workstation stores this branching curve as an edge-only Mesh object tagged `ct_geometry_type = ARTERIAL_CURVE`. Branches share actual mesh vertices at junctions. Every vertex has a float point attribute named `diameter_mm` with the estimated local vessel diameter and a boolean `branch_junction` attribute marking branch points. The `ct_workstation.arterial_curve` helper module provides `is_arterial_curve(obj)`, `vertex_diameters(obj)`, and `branch_vertices(obj)` for scripts. **Point spacing** controls sampling along the paths. The graph is intended as input for later tube reconstruction; inspect it against the CT before using it as a final surface.

## Include smaller branches

The optional TotalSegmentator academic key is stored in your local user configuration, on Windows under `%LOCALAPPDATA%\CTWorkstation\TotalSegmentator\config.json`. It is not included in the add-on ZIP. A fresh user account or computer needs its own authorized key. The panel's **Key saved on this computer** message means a nonempty key was found locally; it does not establish that the key is valid. Treat the local configuration as sensitive and do not share it, screenshots containing keys, or diagnostic logs without reviewing them.

Use **Import Vessel Mask** to add a binary NIfTI or scalar Slicer NRRD labelmap from the same CT. Importing NRRD requires SimpleITK in Blender's Python. Then choose **All segmented vessels** to combine imported masks and automatic masks into one surface. Import only artery masks that belong in the combined result.

Use an arterial-phase abdominal CTA for branch segmentation. The add-on prefers the BVM 2026 Skeleton Recall model variant for the wider arterial tree, then runs TotalSegmentator's focused `renal_arteries` task for the celiac trunk, superior mesenteric artery, and renal arteries. Its aorta-centered crop now uses 80 mm transverse margins and 30 mm along the scan axis so it is less likely to cut off the branch paths. Skeleton Recall is designed to retain continuity and distal branches, and the inference pass uses mirroring for higher recall, so it may take longer than the standard model. If the checkpoint is unavailable, the worker falls back to the standard BVM model. The BVM output is one combined arterial-tree mask, not separate named labels for every distal artery. The focused TotalSegmentator task requires an academic key for research/non-commercial use; request one at https://backend.totalsegmentator.com/license-academic/ and enter it with **Set Academic License Key** in the add-on panel. CUDA out-of-memory falls back to CPU for the BVM model. Review all small branches against the source CT; contrast phase and image quality strongly affect what can be detected.

## Build a custom vessel training set

Unlabeled CTs can be used as the starting images, but they do not teach a model vessel labels by themselves. Each training mask must be manually checked/corrected. The **Build a reviewed training set** panel supports this workflow:

1. Set **Data root** to a writable folder. For the commands below, use `%LOCALAPPDATA%\CTWorkstation\nnUNet_raw`.
2. Choose a segment with a saved prediction and click **Export CT for Manual Labeling**. The add-on writes an anonymized NIfTI CT and the selected mask as an optional starting seed under `labeling_cases`.
3. Open the exported `ct.nii.gz` in 3D Slicer. Load `initial_vessel_mask.nii.gz` as a labelmap/segmentation, correct it with Segment Editor, then export the corrected vessel segment as a binary NIfTI labelmap on the CT geometry. If there is no useful seed, create a vessel segment manually.
4. In Blender, click **Import Vessel Mask**, select the corrected labelmap, select that imported segment in the **Segment** field, and click **Export Reviewed Training Case**. Confirm the manual-review checkbox. This adds the CT and binary vessel label to `Dataset501_CTVessels/imagesTr` and `labelsTr` in nnU-Net format. The exporter records no patient name or DICOM identifiers.
5. Repeat with additional CTs and corrected masks. A model trained on too few or inconsistent cases will overfit; keep some reviewed scans separate for validation.

Once you have reviewed cases, install/configure nnU-Net and set its directories in PowerShell before training:

```powershell
$env:nnUNet_raw = "$env:LOCALAPPDATA\CTWorkstation\nnUNet_raw"
$env:nnUNet_preprocessed = "$env:LOCALAPPDATA\CTWorkstation\nnUNet_preprocessed"
$env:nnUNet_results = "$env:LOCALAPPDATA\CTWorkstation\nnUNet_results"
& "$env:APPDATA\Python\Python313\Scripts\nnUNetv2_plan_and_preprocess.exe" -d 501 --verify_dataset_integrity
& "$env:APPDATA\Python\Python313\Scripts\nnUNetv2_train.exe" 501 3d_fullres 0
```

This exports and trains a dataset; it does not yet install the resulting checkpoint as an inference backend in Blender. Keep manual labels as the source of truth and validate a trained model on held-out scans before relying on its masks.

### Speed on Windows

The inference worker selects CUDA when its PyTorch installation can see a compatible NVIDIA GPU, and passes the CUDA package path to the external TotalSegmentator process. The CT Workstation panel displays the detected compute device during and after inference. A CPU message means CUDA was unavailable or the branch model ran out of GPU memory; inspect the inference log for details. For Blender 5.2 with Python 3.13, you can install CUDA wheels in a separate folder used only by the worker. Install the normal segmentation dependencies first.

```powershell
& "PATH_TO_BLENDER_PYTHON.exe" -m pip install --no-deps --target "$env:LOCALAPPDATA/CTWorkstation/cuda_pydeps" --index-url https://download.pytorch.org/whl/cu128 "torch==2.11.0+cu128" "torchvision==0.26.0+cu128"
```

The arterial-tree model now uses a denser tile step and test-time mirroring to improve branch recall. This requires more inference time and memory than the previous fast configuration. GPU out-of-memory falls back to CPU. Review the smaller branches against the CT.

## Smooth and export the surface

1. Select the generated `Aorta` mesh.
2. In the CT Workstation sidebar, adjust **Smoothing**, **Laplacian smoothing**, **Voxel remesh**, and **Decimation** controls.
3. Click **Update Surface Tools** to update the mesh's modifier stack.
4. Keep modifiers editable, or click **Apply Surface Tools** to bake them into the mesh.
5. Click **Export Surface** and choose a destination for the STL.

Surface modifiers affect the derived mesh. The saved labelmap remains the segmentation source. CT source folders are read-only inputs. Derived volumes, inference files, logs, and labelmaps are stored in the current user's application data directory under `CTWorkstation/<series-id>` on Windows.

## Troubleshooting and limitations

- If DICOM import reports missing modules, install the requirements into Blender's own Python environment and restart Blender.
- If inference cannot start, check the **AI executable** path and confirm TotalSegmentator runs from a terminal in its configured environment.
- Inference logs are written to `totalsegmentator.log` in the inference output folder.
- This release imports DICOM and creates surfaces. It does not yet provide Slicer-style synchronized axial, coronal, and sagittal slice viewers or interactive paint/erase editing.
- Automatic inference and generated geometry require review. This software is for research, visualization, education, and model preparation. It is not a diagnostic device.
- Review TotalSegmentator and model licensing before commercial use. The add-on does not bundle AI weights or medical datasets.

This software is for research, visualization, education, and model preparation. It is not a diagnostic device.

