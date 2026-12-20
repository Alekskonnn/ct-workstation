# Instruction video: CT Workstation for Blender

For the current 2–3 minute launch script, recording plan, and LinkedIn/GitHub copy, see [VIDEO_LAUNCH_PACKAGE.md](VIDEO_LAUNCH_PACKAGE.md). This longer outline is an earlier draft; confirm each feature and control against the recorded add-on version.

**Target length:** 5–7 minutes  
**Audience:** Blender users, medical-imaging developers, and potential contributors  
**Repository link:** add the public GitHub URL after the repository is created.

## Recording checklist

- Record with a synthetic or explicitly de-identified CT only.
- Hide patient names, IDs, dates, facility names, local paths, and license keys.
- Use a clean Blender 5.2 scene and show the add-on version in the opening or description.
- Keep the TotalSegmentator academic-license setup off screen; never show a key.
- State clearly that the add-on is for research, visualization, education, and model preparation, not diagnosis.
- Review the current README before recording so button names match the release.

## Storyboard and narration

### 0:00–0:25 — Welcome and project purpose

**Show:** Title card, then Blender with the CT Workstation sidebar open.

**Say:** “Hi, I'm Aleksandr Belyaev, and this is CT Workstation, an open-source Blender add-on for importing CT studies, inspecting slices, and building vessel segmentations and 3D models. The project is under active development. It is intended for research, visualization, education, and model preparation, not diagnosis.”

### 0:25–1:05 — Install

**Show:** GitHub repository README, download the add-on ZIP, Blender Preferences → Add-ons → Install from Disk, enable CT Workstation, open the 3D View sidebar with `N`.

**Say:** “Download the latest add-on ZIP from Releases, install it in Blender Preferences, enable CT Workstation, then open its tab in the 3D View sidebar. Follow the README to install optional Python dependencies in Blender’s own Python environment.”

### 1:05–1:50 — Import a CT series

**Show:** Click **Import DICOM Series**, select a folder containing one CT series, and show study dimensions and spacing.

**Say:** “Choose Import DICOM Series and select a folder containing the CT series. Check the displayed dimensions and voxel spacing after import. Use only data you are authorized to process, and keep patient-identifying data out of public bug reports.”

### 1:50–2:40 — Four-plane viewer and navigation

**Show:** Click **Open 4-Pane CT Layout**. Point out axial, coronal, sagittal, and 3D panes. Demonstrate `Ctrl+Shift+S`, hover-scroll each slice pane independently, adjust window center/width, refresh.

**Say:** “Open the four-pane layout to inspect axial, coronal, and sagittal slices alongside the 3D view. Toggle hover scrolling with Ctrl+Shift+S. With it enabled, scroll the plane under your pointer without moving the other slice indices. Adjust window center and width for the anatomy you are reviewing.”

### 2:40–3:45 — Run and inspect vessel segmentation

**Show:** Click **Segment Aorta and Branches**, show stage/progress UI, wait for completion, inspect masks in slice and 3D views.

**Say:** “Run Segment Aorta and Branches. Runtime depends on the scan, hardware, model downloads, and whether a compatible GPU is available. Branch visibility varies with contrast phase, scan coverage, and image quality. Treat the result as a proposal: inspect it in all planes and correct errors before making a mesh.”

**On-screen note:** The optional focused TotalSegmentator renal-artery task requires its own license. Follow the upstream terms; do not display or share license keys.

### 3:45–4:30 — Generate and export a surface

**Show:** Open **Generate Segment Mesh**, choose either all segmented vessels or aorta only, generate one object, frame it, then export STL.

**Say:** “Choose which masks to combine in the mesh dialog. The combined-vessel option makes one Blender object from the available vessel masks; Aorta only excludes branches. Check scale and anatomy before exporting. The labelmap remains the editable segmentation source, and the surface can be rebuilt.”

### 4:30–5:15 — Contribute labels and improve the project

**Show:** Briefly show the reviewed training-set panel and the CONTRIBUTING guide; avoid showing patient scans or local dataset contents.

**Say:** “If you want to help improve branch segmentation, you can create carefully reviewed labels and share code or evaluation feedback. Unlabeled scans alone do not teach a model what the arteries are; reliable training requires reviewed masks and a held-out validation set. Please read the contribution guide before sharing data.”

### 5:15–5:50 — Invite community participation

**Show:** GitHub Issues, Discussions if enabled, and a sample progress update template.

**Say:** “We welcome bug reports, Blender compatibility fixes, documentation, synthetic test cases, model evaluations, and new backends. Open an issue for a bug or proposal, and share progress with your Blender version, what you tried, and what feedback you need. Never post patient-identifying data, license keys, or model weights.”

**Show a sample progress post:**

```text
Blender version:
Operating system:
What I worked on:
What worked / what did not:
Synthetic or de-identified example:
Feedback wanted:
```

### 5:50–6:05 — Close

**Say:** “The source code, installation guide, known limitations, and contribution instructions are linked below. Try it on appropriate data, report what you find, and help us improve CT Workstation together.”

## Suggested video description

“A walkthrough of CT Workstation for Blender: install the add-on, import a DICOM CT series, navigate the four slice panes, run and inspect vessel segmentation, generate a surface, and contribute improvements. This project is for research, visualization, education, and model preparation; it is not a diagnostic device. Results need expert review. Use only medical data you are authorized to process, and never share patient-identifying data or license keys. Source and contribution guide: [GitHub URL].”

