# CT Workstation: video and launch package

For the preferred 5–7 minute main video, use [VIDEO_FULL_WALKTHROUGH.md](VIDEO_FULL_WALKTHROUGH.md). This file provides a shorter cut, LinkedIn and GitHub post drafts, and production notes.

**Production draft:** 2–3 minutes, recorded in Blender 5.2, with a personal voiceover and captions.  
**Project status:** Work in progress toward 1.0. Current add-on version: 0.16.1.  
**Goal:** Show what the project does, demonstrate the workflow, explain its present limitations, and invite contributors.  
**Replace before publishing:** `[GitHub repository URL]`, the displayed version, and any release/download instructions once those exist.

**Demo scan:** The original 3D Slicer sample is **CTA abdomen (Panoramix)**. The user plans to show it for teaching without distributing scan or model files. Ask the rights holder whether the planned public White Enterprise tutorial and displayed images are permitted. Its source and restrictions, and attribution for the separate KiTS ZIP used by the launcher, are in [SAMPLE_CTA_ATTRIBUTION.md](SAMPLE_CTA_ATTRIBUTION.md).

## Before recording

- Use a synthetic scan or a scan you are authorized to show publicly. Verify that it is de-identified, including burned-in image text, names, dates, IDs, and facility information. Permission and de-identification are separate requirements.
- Hide the patient metadata panel, private folder paths, license keys, email notifications, and other personal information. Never show the license-key configuration screen.
- Prepare a completed segmentation and mesh in advance. Record the actual start and status of inference, then cut to the completed result; don't imply that inference took only a few seconds.
- Check each button and result in the version you record. Do not promise that every artery is detected or connected. The current project has reported missing renal and distal branches; AI output and bridges require review against the source CT.
- An arterial-phase CTA may provide better branch visibility, but results vary. Dependencies, model downloads, GPU support, and TotalSegmentator model licensing are separate setup requirements.
- The project is for research, education, visualization, and model preparation. It is not a diagnostic device.
- The project has not yet been published to GitHub as of this draft. Record the actual repository and release page only after they exist.

## Main video: shot list and voiceover

The times are editing targets. Speak naturally; extend a section if the interface needs more time.

### 0:00–0:15 — Start with the result

**Show:** Slowly rotate a prepared vessel mesh in Blender, then cut to the four-pane CT layout. Use only footage you have permission to publish.

**On screen:** `White Enterprise presents` / `CT Workstation for Blender` / `Open-source project in development`

**Voiceover:**

> Hi, I'm Abel. What if you could explore a CT scan and turn a vessel segmentation into a 3D model inside Blender? Today I'll show you CT Workstation and how it works.

### 0:15–0:32 — What it is and who it is for

**Show:** Four views, then the add-on sidebar. Briefly show the project name and Blender version.

**On screen:** `Research • Education • Visualization • Model preparation`  
`Not for diagnosis`

**Voiceover:**

> CT Workstation is an open-source Blender add-on for importing CT scans, viewing slices, and creating vessel models. I'm building it for research, education, visualization, and model preparation. It's still in development and isn't a diagnostic tool.

### 0:32–0:55 — Installation

**Show:** A prepared ZIP, Blender **Edit → Preferences → Add-ons**, **Install from Disk**, enable the add-on; then open the 3D View sidebar with `N` and select **CT Workstation**.

**On screen:** `Install the add-on ZIP` / `Dependencies and model setup: see README`

**Voiceover:**

> Install the add-on ZIP from Blender's preferences, enable CT Workstation, and open its tab in the sidebar. The README explains the Python dependencies and the separate AI model setup. Some optional model tasks have their own license terms.

### 0:55–1:20 — Import and navigate

**Show:** Click **Import DICOM Series**, choose a folder, then **Open 4-Pane CT Layout**. With the scrolling feature enabled, hover over each slice pane and scroll; show the other slice positions staying put. If desired, adjust window center and width and click **Refresh CT Slices**.

**On screen:** `Import DICOM → Open 4-Pane CT Layout` / `Ctrl + Shift + S: toggle hover scrolling`

**Voiceover:**

> Import a folder containing your CT series and open the four-pane layout. You can inspect axial, coronal, and sagittal slices alongside the 3D view. Enable hover scrolling, move your pointer over a slice, and scroll through that plane independently. Window and level controls let you adjust the display.

### 1:20–1:50 — Segment and review

**Show:** Click **Segment Aorta and Branches**, show the progress and compute-device status, then use a clearly labeled cut to the finished result. Inspect the scan alongside the result. Show a missing or incomplete branch if appropriate.

**On screen:** `Inference may take several minutes` / `AI results require review`

**Voiceover:**

> Next, run Segment Aorta and Branches. The add-on uses external AI models to propose vessel masks, and it can use a compatible NVIDIA GPU when CUDA is available. Processing time varies. Small arteries can be missed or disconnected, so review the output carefully against the scan and correct it before using the model.

**Editing note:** Do not demonstrate in-slice mask overlays or interactive paint tools unless the recorded build actually provides them. If you use 3D Slicer to correct a mask, label that software on screen and show the corrected mask being imported back into Blender.

### 1:50–2:15 — Generate and export

**Show:** Open **Generate Segment Mesh**, choose **Aorta only** or **All segmented vessels**, and generate one mesh. Rotate it; briefly show Surface Tools and **Export Surface**.

**On screen:** `Choose aorta or available vessel masks` / `Export STL`

**Voiceover:**

> Choose whether to generate the aorta alone or combine the available vessel masks into one mesh. In Blender, you can inspect the geometry, adjust surface tools, and export an STL for visualization or model preparation. Check the anatomy and dimensions before using an export.

### 2:15–2:35 — Invite the community

**Show:** Repository README and contribution guide once public; otherwise use a simple card saying `Repository link coming soon`. Finish on the model and project name.

**On screen:** `White Enterprise` / `Contribute • Share progress • Report issues` / `[GitHub repository URL]`

**Voiceover:**

> I'm working toward version 1.0, and I'd love help improving vessel detection, Blender integration, documentation, and testing. If you try the project, share what you're building, open an issue, or contribute on GitHub. I'd love to see your progress.

## LinkedIn post draft

I've been building **CT Workstation for Blender** at **White Enterprise**: an open-source add-on for importing CT scans, exploring slices, and turning vessel segmentation masks into 3D models.

In this demo I walk through the current workflow: DICOM import, the four-pane viewer, AI-assisted aorta and branch segmentation, and mesh export.

The project is still in development as I work toward 1.0. The current vessel models can miss or disconnect smaller branches, so results need careful review against the CT. This is for research, education, visualization, and model preparation—not diagnosis.

I'm looking for Blender developers, medical-imaging researchers, 3D artists, and anyone interested in segmentation workflows. Try it, report issues, suggest improvements, or share what you're building.

GitHub: [GitHub repository URL]

#Blender #OpenSource #MedicalImaging #3DVisualization #Python

## GitHub release or README text

### Video title

CT Workstation for Blender by White Enterprise — CT import, vessel segmentation, and 3D export

### Description

This White Enterprise walkthrough demonstrates the current CT Workstation workflow in Blender: install the add-on, import a DICOM series, navigate the four-pane CT layout, run AI-assisted vessel segmentation, inspect the result, and generate and export an STL surface.

CT Workstation is under development toward 1.0. It is intended for research, education, visualization, and model preparation; it is not a diagnostic device. Vessel predictions can miss or disconnect branches and require review against the original CT. AI dependencies, model weights, and optional license terms are documented separately in the README and LICENSES.md.

Contributions, reproducible bug reports, and progress updates are welcome. See CONTRIBUTING.md for setup and safe data-sharing guidance. Do not post identifiable patient data or license keys.

**Links to add:**

- Repository: `[GitHub repository URL]`
- Installation instructions: `[link to README installation section]`
- Contribution guide: `[link to CONTRIBUTING.md]`
- Model and third-party license notes: `[link to LICENSES.md]`
- Sample CTA source and required attribution: `[verified dataset citation and source URL]`

### Suggested chapters

```text
00:00 Introduction
00:15 What CT Workstation does
00:32 Installation
00:55 Importing and viewing a CT
01:20 AI-assisted segmentation and review
01:50 Generating and exporting a mesh
02:15 How to contribute
```

Adjust chapter times to the final edit.

## Recording and editing workflow

1. Record at 1920×1080 in landscape if your computer handles it comfortably. Increase Blender's interface scale if the panel labels are difficult to read.
2. Capture each section as a separate clip. Keep the mouse pointer visible, pause briefly before each click, and leave a second of silence at each end for editing.
3. Record the voiceover separately in a quiet room. Speak conversationally; the words above are a guide, not a required performance.
4. Trim loading time, insert an explicit “time elapsed” transition for long inference, and keep a few seconds on the completed result. Add captions and the research-use notice.
5. Watch the entire export with sound off and on. Check readability, consent and identifiers, claims, version number, links, and that the demo matches the current add-on.
6. Upload the final MP4 to LinkedIn yourself. For GitHub, upload or host the video where you choose and add its link or preview to the README or a release. Replace the placeholder links first.

## Optional short cut: 45–60 seconds

**Show:** Mesh → four-pane viewer → segmentation progress → finished mesh → contribution card.

**Voiceover:**

> Hi, I'm Abel. Let me show you CT Workstation, an open-source Blender add-on for exploring CT scans and creating 3D vessel models. Import a DICOM series, navigate the slice views, run AI-assisted segmentation, and generate a mesh. It's a work in progress: small branches can be missed, so the output needs careful review. The project is for research, visualization, education, and model preparation, not diagnosis. Check out the repository and share what you're building.

**On screen:** `Work in progress toward 1.0` / `Research and visualization use only` / `[GitHub repository URL]`
