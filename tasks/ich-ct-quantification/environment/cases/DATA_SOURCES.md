# Data sources and licenses

The CT scans and hematoma segmentations in this folder are real, de-identified
clinical data from two public datasets. The image data and labels are unchanged
apart from renaming and gzip compression.

| Case | Source scan | Source mask |
|---|---|---|
| `case_01` | CQ500 `CQ500-CT-236` | Seg-CQ500 `CQ500-CT-236/ICH_mask.nii.gz` |
| `case_02` | CQ500 `CQ500-CT-247` | Seg-CQ500 `CQ500-CT-247/ICH_mask.nii.gz` |

## CQ500 (CT images)

Chilamkurthy S, Ghosh R, Tanamala S, et al. Deep learning algorithms for
detection of critical findings in head CT scans: a retrospective study.
*The Lancet* 2018;392(10162):2388-2396. doi:10.1016/S0140-6736(18)31645-3

Released by Qure.ai with the radiologists' reads under a Creative Commons
Attribution-NonCommercial-ShareAlike (CC BY-NC-SA) license, as stated in Qure.ai's
release post: https://qure.ai/blog/challenges-of-development-validation-of-deep-learning-for-radiology
This folder is shared under the same terms for non-commercial educational use.

## Seg-CQ500 (hematoma segmentations)

Spahr A, Ståhle J, Wang C, Kaijser M. Label-efficient deep semantic segmentation
of intracranial hemorrhages in CT-scans. *Frontiers in Neuroimaging*
2023;2:1157565. doi:10.3389/fnimg.2023.1157565

Dataset: https://zenodo.org/records/8063221 (Creative Commons Attribution 4.0;
the archive's LICENSE file is MIT). The CT volumes in that archive are the CQ500
scans converted to NIfTI, and the masks were drawn by trained radiologists at
the Karolinska Institutet.
