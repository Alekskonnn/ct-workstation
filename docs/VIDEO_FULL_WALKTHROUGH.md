# CT Workstation: 5–7 minute walkthrough

**Format:** Screen recording of Blender, with captions and optional narration.  
**Audience:** Blender users, medical-imaging researchers, 3D artists, and potential contributors.  
**Current status:** Work in progress toward 1.0. The current source identifies itself as 0.16.2. Confirm the version again before recording.

**Demonstration scan:** The user identified the first scan as **CTA abdomen (Panoramix)** from 3D Slicer. The plan is to show it while teaching doctors to use the add-on, without distributing the scan or models. Its source and research/teaching restrictions are documented in [SAMPLE_CTA_ATTRIBUTION.md](SAMPLE_CTA_ATTRIBUTION.md). Ask the rights holder whether the intended public White Enterprise tutorial and displayed images are permitted. The KiTS ZIP used by the launcher is a separate scan.

This script works with your own voice, a neutral synthetic voice, or captions only. Keep the sentences short if using captions. Record the narration separately from the screen so you can redo any line without repeating the demo. If you use a synthetic voice, select one you have permission to use and disclose it if the platform or provider requires it.

## Before you record

- Use a scan you have permission to publish and verify that it is de-identified, including text burned into the image. Hide patient names, identifiers, dates, institution details, local paths, notifications, and license keys.
- Check the sample CTA's original source and license, including permission to show derived images and models. Credit the dataset and its authors as required; obtaining it through 3D Slicer does not establish its specific license. Add the verified citation and source link to the video description and GitHub page.
- Prepare a finished segmentation and mesh in advance. Record the actual start and progress of inference, then make a clearly labeled cut to the finished result. Actual processing can take minutes or longer.
- Confirm each button and feature in the build being recorded. Do not show mask overlays, interactive painting, or another capability as part of this add-on unless it works in that build. If you use another application for correction, name it on screen.
- Branch segmentation can miss or disconnect arteries, and a bridge can be anatomically wrong. Show an honest result and review it against the CT.
- Separate setup may be required for Python packages, AI models, CUDA, and third-party licenses. The focused TotalSegmentator renal task has its own license terms; do not show or share a key.
- Replace `[GitHub URL]`, `[release URL]`, and the version placeholder after the repository and release exist. Do not call it version 1.0 until that version is ready.

## 00:00–00:30 — The project in one sentence

**Show:** Rotate a prepared vessel mesh for a few seconds, then cut to the four-pane CT layout. Show the project name.

**On screen:** `White Enterprise presents` / `CT Workstation for Blender` / `Open-source project • Work in progress`

**Narration or captions:**

> Hi, I'm Abel, and today I'll show you CT Workstation: an open-source Blender add-on for exploring CT scans and creating 3D vessel models. I'll walk you through how it works, what it could be useful for, and how you can help improve it.

## 00:30–01:05 — What it can be used for

**Show:** The CT views next to the vessel model; orbit the model and zoom in on a branch.

**On screen:** `Research • Education • Visualization • Model preparation` / `Not for diagnosis`

**Narration or captions:**

> The idea is to bring CT viewing and 3D modeling closer together. You could use it to explore an anatomical dataset for research or teaching, prepare an illustration, experiment with a vessel model, or start preparing a model for 3D printing. The quality of the result depends on the scan and the segmentation. This project is for research, visualization, education, and model preparation; it is not a diagnostic device.

## 01:05–01:55 — Install and open the add-on

**Show:** Once a public release exists, show its page and the add-on ZIP. In Blender, open **Edit → Preferences → Add-ons**, choose **Install from Disk**, enable CT Workstation, return to the 3D View, press `N`, and open the **CT Workstation** tab.

**On screen:** `Blender 5.2` / `Install ZIP → Enable add-on → N → CT Workstation` / `Setup instructions: README`

**Narration or captions:**

> First, download the add-on ZIP and install it from Blender's add-on preferences. Enable CT Workstation, then open the sidebar in a 3D view with the N key. You'll find its controls under the CT Workstation tab.
>
> You'll also need the dependencies listed in the README. Automatic segmentation uses separately installed AI software and model weights. A compatible NVIDIA GPU can speed up parts of the workflow when CUDA is available, but the exact setup depends on your system.

**Editing note:** If there is no public repository or release yet, record the installation from a local ZIP and say “the repository link will be shared when it is available.”

## 01:55–02:45 — Import and navigate the scan

**Show:** Click **Import DICOM Series**, choose an authorized CT folder, hide identifying metadata, then click **Open 4-Pane CT Layout**. Demonstrate the three slice panes and the 3D pane. Enable `Ctrl+Shift+S`, hover over each slice pane, and scroll. Adjust window center/width and refresh the display.

**On screen:** `Import DICOM Series` → `Open 4-Pane CT Layout`  
`Ctrl + Shift + S: toggle hover scrolling`

**Narration or captions:**

> Click Import DICOM Series and select the folder containing your scan. The current importer chooses the series with the most instances, so check that you've loaded the series you intended.
>
> Then open the four-pane CT layout. Here are the axial, coronal, and sagittal views, alongside the 3D view. Press Control Shift S to enable hover scrolling. Move the pointer over a pane and use the mouse wheel to scroll that plane; the other slice positions stay where they are. You can also adjust window center and width to change how the CT is displayed.

## 02:45–04:00 — Run and review segmentation

**Show:** Click **Segment Aorta and Branches**. Show progress and the compute-device field without revealing private paths. Cut to a completed run with an on-screen “time elapsed” label. Inspect the result and relevant CT slices; show the generated surface only after explaining how it was produced if needed for comparison.

**On screen:** `AI-assisted segmentation` / `Processing time varies` / `Inspect against the CT`

**Narration or captions:**

> Once the scan is loaded and the AI dependencies are configured, click Segment Aorta and Branches. The add-on runs external models to propose aorta and artery masks. It shows the current stage and, when available, the compute device and an estimated time.
>
> I'm skipping ahead here because inference can take several minutes, especially during the first run or when model weights need to be downloaded. If CUDA is configured and the GPU is compatible, the worker can use it; the time still depends on the scan, model, and available memory.
>
> The result is a starting point. In the current version, renal, celiac, and mesenteric branches can be incomplete or disconnected, and some smaller vessels may be missing. Compare the result with the original CT. If a mask needs correction, you can edit it in suitable segmentation software, then import a corrected vessel mask into Blender. Review any automatically added bridge as well.

**Editing note:** Do not imply the wider arterial model produces a separate named label for every branch. Do not describe geometric bridges as confirmed anatomy.

## 04:00–04:55 — Generate and export the mesh

**Show:** Open **Generate Segment Mesh**, point out **Aorta only** and **All segmented vessels**, select one, and generate. Orbit the mesh; show **Surface Tools** and an STL export. Keep any optional remesh disabled unless demonstrated successfully on the recording build.

**On screen:** `Aorta only / All segmented vessels` / `Inspect geometry and scale` / `Export Surface → STL`

**Narration or captions:**

> After the masks are ready, choose Generate Segment Mesh. You can make an aorta-only mesh, or combine the available vessel masks into one object. You can inspect it in Blender, adjust surface tools, and export an STL.
>
> Smoothing and remeshing can change or remove small branches, so compare the surface with the CT and the masks. Before using an export or preparing it for printing, check the dimensions and the shape in your next application.

## 04:55–05:35 — What is still being improved

**Show:** A close-up of a good result and a clearly marked example of an incomplete branch. Show the project documentation or issue page once available.

**On screen:** `Work in progress toward 1.0` / `Branch detection • Editing • Performance`

**Narration or captions:**

> The project is still in development. One of the biggest challenges is capturing smaller branches consistently across different CT scans. We're also working on usability, segmentation review and correction, performance, and making the workflow easier to set up.
>
> A good-looking model isn't proof that every vessel is correct. Different scans, contrast phases, and image resolutions can give very different results.

## 05:35–06:10 — Invitation and closing

**Show:** Once available, show the repository README and contribution guide; otherwise show a title card saying `GitHub link coming soon`. End on the model with contact or repository information.

**On screen:** `White Enterprise` / `Contribute • Share progress • Report issues` / `[GitHub URL]`

**Narration or captions:**

> I'm looking for people who enjoy Blender, Python, medical imaging, segmentation, documentation, or testing. If you'd like to help, check out the repository, open an issue, suggest an improvement, or share your progress. Please don't post patient-identifying data or license keys.
>
> Thanks for watching. I'm excited to keep building this with the community.

## Editing and publishing

1. Record each section separately at 1920×1080 if practical. Increase Blender's UI scale so controls remain readable on a phone.
2. Capture a clean voiceover separately, generate a neutral narration if preferred, or use captions only. Avoid music that competes with speech and use audio you have permission to publish.
3. Add captions and the on-screen research-use notice. Mark the inference time jump and keep the intro brief.
4. Watch the video once with sound and once without. Check captions, controls, personal information, model claims, and export dimensions.
5. Use the LinkedIn and GitHub post drafts in [VIDEO_LAUNCH_PACKAGE.md](VIDEO_LAUNCH_PACKAGE.md). Add real links and adjust timestamps to the final edit.

### Chapter markers

```text
00:00 Introduction
00:30 What the project can be used for
01:05 Installation
01:55 Importing and navigating CT
02:45 Segmentation and review
04:00 Generating and exporting a mesh
04:55 Current limitations and next steps
05:35 How to contribute
```

These are target times; update them after editing.
