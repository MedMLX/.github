<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../brand/banner-dark.svg">
    <img alt="MedMLX: native medical imaging models on Apple Silicon" src="../brand/banner-light.svg" width="100%">
  </picture>
</p>

Medical imaging models reimplemented in [MLX](https://github.com/ml-explore/mlx) for local inference on Apple Silicon, with one [Python API, CLI, and MCP server](https://github.com/MedMLX/medmlx).

[![PyPI](https://img.shields.io/pypi/v/medmlx)](https://pypi.org/project/medmlx/)
[![Python](https://img.shields.io/badge/python-3.13-blue)](https://pypi.org/project/medmlx/)
[![Downloads](https://raw.githubusercontent.com/MedMLX/.github/badges/medmlx-org.svg)](https://github.com/MedMLX/.github/blob/badges/README.md)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue)](https://github.com/MedMLX/medmlx/blob/main/LICENSE)
[![Apple Silicon](https://img.shields.io/badge/Apple_Silicon-MLX-black?logo=apple)](https://github.com/ml-explore/mlx)
[![medRxiv](https://img.shields.io/badge/medRxiv-2026-A51C30)](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

[Website](https://medmlx.org) · [Hugging Face](https://huggingface.co/MedMLX) · [Python API, CLI & MCP](https://github.com/MedMLX/medmlx) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1) · [Offline setup](https://github.com/MedMLX/medmlx/blob/main/docs/setup.md)

<img alt="MedMLX outputs across CT, PET/CT, radiographs, endoscopy and MRI" src="https://raw.githubusercontent.com/MedMLX/medmlx/main/docs/gallery.jpg" width="100%">

## Get started

Requires Apple Silicon, Metal, Python 3.13, and [uv](https://docs.astral.sh/uv/).
Install MedMLX and test on a sample abdominal CT:

```sh
uv tool install --python 3.13 "medmlx[all,mcp]"
mkdir -p ~/medmlx-work && cd ~/medmlx-work
curl -L -o ct.nii.gz https://raw.githubusercontent.com/wasserth/TotalSegmentator/d89e47f73d24f5fba732a715aeb6fdc0ae34526b/tests/reference_files/example_ct_sm.nii.gz
medmlx check mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
medmlx run mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
```

The mask is written to `~/medmlx-work/segment-ct/`. Weights download on first
use and reuse the cache offline. Run `medmlx models` to list installed models,
`medmlx describe <model>` for inputs, or `medmlx setup --all` to pre-download;
the [setup guide](https://github.com/MedMLX/medmlx/blob/main/docs/setup.md)
covers offline weights.

**MCP server** (Claude Code / Codex — see the [MCP guide](https://github.com/MedMLX/medmlx/blob/main/docs/mcp.md)):

```sh
claude mcp add --scope user medmlx -- "$(uv tool dir --bin --color never)/medmlx" serve --root "$HOME/medmlx-work"
```

**Python:**

```python
import medmlx

result = medmlx.run(
    "mlx-segment-ct",
    image_path="ct.nii.gz",
    output_dir="segment-ct",
)
```

## Models

### Segmentation

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [totalsegmentator-mlx](https://github.com/MedMLX/totalsegmentator-mlx) | `totalsegmentator` | Whole-body anatomy (TotalSegmentator v2) | CT |
| [mlx-segment-ct](https://github.com/MedMLX/mlx-segment-ct) | `mlx-segment-ct`, `-ctmr` | Automatic and point-prompted anatomy (VISTA-3D) | CT, MRI |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-liver`, `-pancreas`, `-autopet`, `-brats2021` | Organs, lesions and brain tumors (nnU-Net v2) | CT, PET/CT, brain MRI |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `siam` | Whole-head anatomy (SIAM v0.3) | Head MRI, CT |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `mrsegmentator` | Multi-organ MRI segmentation* | MRI |
| [synthseg-mlx](https://github.com/MedMLX/synthseg-mlx) | `synthseg` | Brain segmentation and parcellation | Brain MRI, CT |
| [musclemap-mlx](https://github.com/MedMLX/musclemap-mlx) | `musclemap` | 113 muscle and bone structures (MuscleMap) | MRI, CT |
| [swin-unetr-mlx](https://github.com/MedMLX/swin-unetr-mlx) | `swin-unetr` | 13 abdominal organs (SwinUNETR) | Contrast CT |
| [segresnet-mlx](https://github.com/MedMLX/segresnet-mlx) | `segresnet-renal-cect` | Renal arteries, veins, ureters, tumors and parenchyma | Multiphase CT |
| [unest-mlx](https://github.com/MedMLX/unest-mlx) | `unest` | Kidney cortex, medulla and collecting system (UNesT) | CT |
| [flexray-mlx](https://github.com/MedMLX/flexray-mlx) | `flexray` | Radiograph anatomy | X-ray |
| [flexible-unet-mlx](https://github.com/MedMLX/flexible-unet-mlx) | `flexible-unet` | Surgical tools | Endoscopy |

### Prompted segmentation

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [medsam2-mlx](https://github.com/MedMLX/medsam2-mlx) | `medsam2` | Box, point or mask prompts with propagation (MedSAM2) | 3D volumes, video frames |
| [biomedparse-mlx](https://github.com/MedMLX/biomedparse-mlx) | `biomedparse-v2` | Text prompts (BiomedParse v2) | 3D volumes, 2D images |
| [sam3-mlx](https://github.com/MedMLX/sam3-mlx) | `sam3` | Text, box or point prompts (SAM 3) | 2D images, video frames |

### Detection & vision-language

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [lung-nodule-mlx](https://github.com/MedMLX/lung-nodule-mlx) | `lung-nodule` | Lung nodule detection (MONAI RetinaNet) | Chest CT |
| [mlx-reason-ct](https://github.com/MedMLX/mlx-reason-ct) | `mlx-reason-ct` | CT reports and question answering (NV-Reason-CT) | CT |
| [medmlx](https://github.com/MedMLX/medmlx) | `reason-ct-tools` | Nodule detection, MedSAM2 masks and CT report | Chest CT |
| [med-vlm-mlx](https://github.com/MedMLX/med-vlm-mlx) | `medgemma` | Visual QA and image descriptions (MedGemma)* | 2D images |

### Synthesis

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [mlx-generate-ctmr](https://github.com/MedMLX/mlx-generate-ctmr) | `mlx-generate-ctmr-ct`, `-mr`, `-mr-brain` | Synthetic 3D CT and MRI (NV-Generate) | Label maps |
| [lesiondiffusion-mlx](https://github.com/MedMLX/lesiondiffusion-mlx) | `lesiondiffusion` | Synthetic lesions (LesionDiffusion) | CT and organ mask |
| [fdg-pet-ct-mlx](https://github.com/MedMLX/fdg-pet-ct-mlx) | `fdg-pet-ct` | Synthetic FDG PET (weight-free) | CT and organ labels |

### Features

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [radimagenet-mlx](https://github.com/MedMLX/radimagenet-mlx) | `radimagenet-*` | Radiology image embeddings (RadImageNet) | 2D images |
| [mlx-radiomics](https://github.com/MedMLX/mlx-radiomics) | `mlxradiomics` | Radiomics features and voxel maps (weight-free) | Image and label mask |

\* Requires a local `weights_path` folder.

## Community

- [Request a model](https://github.com/MedMLX/.github/issues/new?template=model-request.yml) to run on your Mac.
- [Ask a question](https://github.com/MedMLX/.github/discussions/categories/q-a) about installation, model selection or usage.
- [Report a bug](https://github.com/MedMLX/.github/blob/main/SUPPORT.md#report-a-bug) in the affected package or on the [website repository](https://github.com/MedMLX/medmlx.org).
- [Share your work](https://github.com/MedMLX/.github/discussions/categories/show-and-tell) with MedMLX.

## Cite & notices

Sandoval J, Sandoval A Jr, Saleem A. MedMLX: On-Device Medical Imaging AI for Apple Silicon. *medRxiv*. 2026. [doi:10.64898/2026.10.28.26366762](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

<details>
<summary>BibTeX</summary>

```bibtex
@article{sandoval2026medmlx,
  title   = {MedMLX: On-Device Medical Imaging AI for Apple Silicon},
  author  = {Sandoval, Joseph and Sandoval, Jr., Alfredo and Saleem, Arsalan},
  journal = {medRxiv},
  year    = {2026},
  doi     = {10.64898/2026.10.28.26366762},
  url     = {https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1}
}
```

</details>

Maintained by the [AIR lab](https://ai-ir.org/) at the University of Texas Medical Branch.
Code is Apache-2.0 (`med-vlm-mlx` is MIT); model weights and datasets retain their own terms.
MedMLX is research software and is not a medical device; model outputs require human review.
