# Contributing to CT Workstation

Thanks for helping improve CT Workstation. Contributions can include bug reports, Blender compatibility fixes, usability improvements, documentation, synthetic fixtures, segmentation evaluation, and new inference backends.

## Before opening an issue or pull request

1. Search existing issues to avoid duplicates.
2. Describe your Blender version, operating system, steps to reproduce, and relevant log excerpt.
3. For a change, explain the user-visible behavior and how you checked it. Keep pull requests focused.
4. Do not upload real patient scans, screenshots with identifiers, DICOM headers, access keys, license keys, or inference logs containing personal data. Use synthetic data or properly de-identified material you have permission to share.
5. Model weights and external datasets have their own terms. Do not add them to this repository.

## Development setup

Read the relevant [architecture decision records](docs/adr/README.md) before changing existing behavior. Add a new record for significant design, data, dependency, safety, or operational changes; for small related fixes, add a dated note to the applicable record. Record what was actually verified and what still needs checking.

When preparing an add-on version, add every included change and its verification status to the [version decision and change register](docs/adr/VERSION_HISTORY.md), and link the relevant ADRs.

Use Blender 5.2 and Python packages compatible with Blender's bundled Python. See [README.md](README.md) for dependency and installation instructions. The add-on can also be installed from a working checkout by placing the `ct_workstation` folder in Blender's add-ons directory.

The small DICOM fixture in `testdata/synthetic_ct` is synthetic. The tests are ordinary Python tests and can be run in a Python environment with the packages in `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
python -m pytest
```

For Blender-specific behavior, report the Blender version and the exact UI steps you used. Do not claim clinical accuracy based on software tests or a single scan.

## Sharing progress

Share a short description, screenshots of synthetic or de-identified data, Blender version, and what feedback you need. Remove patient names, dates, IDs, facility details, and identifying overlays before posting. Progress updates are welcome in GitHub Discussions when enabled, or as issue comments for work tied to a specific issue.

## Attribution and licensing

This project is maintained under its repository license. Preserve the copyright and license notices when reusing or modifying the code, and identify substantial changes as your own modifications rather than claiming authorship of the original project. Contributions remain subject to the repository license; submitting a contribution does not transfer ownership of the existing project to the contributor.

