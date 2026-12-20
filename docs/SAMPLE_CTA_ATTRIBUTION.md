# CTA sample provenance and attribution

## What we know

The CTA ZIP used by the one-click launcher is named `ct-abdomen-c4kc-kits-series.zip`. Its included `CITATION.txt` identifies the **C4KC-KiTS** collection, The Cancer Imaging Archive (TCIA), and redistribution by Saga IT via NCI Imaging Data Commons. This establishes what that ZIP claims about its provenance; it does **not** establish that it is the same scan as the first aorta demonstration obtained through 3D Slicer.

TCIA identifies the C4KC-KiTS dataset as licensed under [Creative Commons Attribution 3.0 Unported](https://creativecommons.org/licenses/by/3.0/) and requests both the dataset and TCIA citations. See [TCIA's C4KC-KiTS citation and data usage page](https://wiki.cancerimagingarchive.net/pages/viewpage.action?pageId=70226544).

## Suggested video and GitHub credit for the KiTS ZIP

Use this only after confirming that the footage comes from the ZIP described above and reviewing its license and TCIA's usage policy:

> CT images: Heller et al., *Data from C4KC-KiTS* (2019), The Cancer Imaging Archive, [doi:10.7937/TCIA.2019.IX49E8NX](https://doi.org/10.7937/TCIA.2019.IX49E8NX). Licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The scan was obtained via NCI Imaging Data Commons and redistributed by Saga IT. CT images were visualized and segmented to create the demonstration.  
> TCIA reference: Clark et al., “The Cancer Imaging Archive (TCIA): Maintaining and Operating a Public Information Repository,” *Journal of Digital Imaging* 26, 1045–1057 (2013), [doi:10.1007/s10278-013-9622-7](https://doi.org/10.1007/s10278-013-9622-7).

The dataset citation above is abbreviated; the full author list and requested citations are available on the linked TCIA page. Mention additional edits made to the images or masks when applicable.

## First 3D Slicer sample: CTA abdomen (Panoramix)

The user identified the original demonstration sample as **CTA abdomen (Panoramix)**. It is separate from the KiTS ZIP above. [OsiriX's DICOM Image Library](https://www.osirix-viewer.com/resources/dicom-image-library/) identifies Panoramix as an abdominal CTA and states its sample datasets are exclusively for research and teaching, with no redistribution, sale, or commercial use. The [3D Slicer Sample Data source and acknowledgments](https://github.com/Slicer/Slicer/blob/main/Modules/Scripted/SampleData/SampleData.py) identify the source and repeat these restrictions.

**Suggested attribution if the intended use is permitted:** “CT image: CTA abdomen (Panoramix), OsiriX DICOM Image Library, accessed through 3D Slicer Sample Data.” Include links to the [OsiriX library](https://www.osirix-viewer.com/resources/dicom-image-library/) and the [3D Slicer Sample Data acknowledgments](https://github.com/Slicer/Slicer/blob/main/Modules/Scripted/SampleData/SampleData.py). This is a source credit, not permission to use or redistribute the images or derived models.

**Intended video use:** The user plans to show Panoramix on screen as an example while teaching doctors how to use CT Workstation. The scan files and derived models are not intended for download or distribution. This is a teaching purpose, but the public video would still reproduce images, and a White Enterprise LinkedIn/GitHub post could also have a promotional purpose. The published terms do not explain how they apply to that combination. Ask the rights holder whether this specific instructional video and its displayed imagery are permitted; credit alone is not permission. If necessary, consider the separately sourced KiTS ZIP above after confirming its provenance and complying with its attribution and TCIA terms.
