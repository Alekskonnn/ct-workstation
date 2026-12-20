# Third-party licensing

This project does not bundle TotalSegmentator, its model weights, or medical datasets. Users are responsible for installing compatible dependencies and complying with their licenses. Review the TotalSegmentator project and model terms before redistribution or commercial use.

The abdominal artery worker downloads a single nnU-Net checkpoint from the [BVM 2026 Abdominal Vessels Segmentation release](https://doi.org/10.5281/zenodo.18712077), published under Apache-2.0. See the [model repository](https://github.com/LERCO-FNO/Abdominal-Vessels-Segmentation) for the model and dataset citations.

The preferred abdominal artery checkpoint is the BVM release's Skeleton Recall trainer variant. Its inference support is provided through TotalSegmentator's nnU-Net integration; the [Skeleton-Recall project](https://github.com/MIC-DKFZ/Skeleton-Recall) is Apache-2.0. The model and upstream notices remain separate from this add-on's MIT license.

The optional dedicated TotalSegmentator `renal_arteries` task requires a TotalSegmentator license key. Academic/research use keys are available from the authors; commercial use requires a commercial license. The add-on does not bundle this model's weights or a license key. See the [TotalSegmentator license request page](https://backend.totalsegmentator.com/license-academic/) and upstream task documentation before use.
