<div align="center">

<a href="https://medmlx.org/"><img alt="MedMLX medical imaging models for Apple Silicon. SIAM head MRI, TotalSegmentator CT and Radiomics feature maps." src="https://raw.githubusercontent.com/MedMLX/.github/main/brand/medmlx.png" width="100%"></a>

[MedMLX](https://github.com/MedMLX/medmlx) runs medical imaging models on Apple Silicon with [MLX](https://github.com/ml-explore/mlx). Use Python, the command line or MCP.

[Browse models](https://medmlx.org/models/) · [Get started](https://medmlx.org/get-started/) · [Python API](https://medmlx.org/python/) · [MCP guide](https://medmlx.org/mcp/) · [Weights](https://huggingface.co/MedMLX) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

</div>

| Task | Model or workflow |
| :--- | :--- |
| Extract radiomic features and generate voxel maps | [MLX Radiomics](https://github.com/MedMLX/mlx-radiomics) |
| Segment tissues and subregions on head MRI or CT | [SIAM v4](https://github.com/MedMLX/nnunet-mlx/blob/main/docs/technical.md#siam-v4) |
| Detect, segment and measure lung nodules on chest CT | [Reason-CT tools](https://github.com/MedMLX/medmlx/blob/main/docs/reason-ct-tools.md) |
| Ask questions about medical images | [MedGemma 2](https://github.com/MedMLX/medmlx/blob/main/docs/medvlm-bridge.md) (separate install) |

[Full catalog with model IDs, inputs and peak memory](https://github.com/MedMLX/medmlx/blob/main/docs/models.md)

## Install

Use [uv](https://docs.astral.sh/uv/) on a Mac with Apple Silicon and Metal.

```sh
uv tool install --python 3.13 "medmlx[all,mcp]"
```

<details>
<summary>Segment a sample abdominal CT</summary>

```sh
mkdir -p ~/medmlx-work && cd ~/medmlx-work
curl -L -o ct.nii.gz https://raw.githubusercontent.com/wasserth/TotalSegmentator/d89e47f73d24f5fba732a715aeb6fdc0ae34526b/tests/reference_files/example_ct_sm.nii.gz
medmlx check mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
medmlx run mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
```

The first run downloads the weights and writes `segment-ct/mask.nii.gz`.
Run `medmlx models` to list installed models or `medmlx describe <model>` to
see the inputs. Use `medmlx setup --all` to download available weights in
advance. The [setup guide](https://github.com/MedMLX/medmlx/blob/main/docs/setup.md)
covers offline use and manual downloads.

</details>

<details>
<summary>Use MedMLX with an MCP client or Python</summary>

Connect Claude Code to the sample folder. For Codex and other clients, see the [MCP guide](https://github.com/MedMLX/medmlx/blob/main/docs/mcp.md).

```sh
claude mcp add --scope user medmlx -- "$(uv tool dir --bin)/medmlx" serve --root "$HOME/medmlx-work"
```

`--root` sets the working directory for relative paths. Paths outside that folder remain accessible unless you add `--restrict-root`.

For Python, install `medmlx[all,mcp]` in your project environment and run the example from the sample folder.

```python
import medmlx

result = medmlx.run(
    "mlx-segment-ct",
    image_path="ct.nii.gz",
    output_dir="segment-ct-python",
)
```

</details>

## Models

<img alt="MedMLX outputs across CT, simulated FDG PET, radiographs, endoscopy and MRI" src="https://huggingface.co/spaces/MedMLX/README/resolve/main/showcase/medmlx.jpg" width="100%">

<details>
<summary>Browse models by task, repository and input</summary>

### Segmentation

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [totalsegmentator-mlx](https://github.com/MedMLX/totalsegmentator-mlx) | `totalsegmentator` | Whole-body anatomy (TotalSegmentator v2) | CT |
| [totalsegmentator-mlx](https://github.com/MedMLX/totalsegmentator-mlx) | `totalsegmentator-mr` | 50 whole-body structures (TotalSegmentator MRI) | MRI |
| [totalsegmentator-mlx](https://github.com/MedMLX/totalsegmentator-mlx) | `totalsegmentator-*` | [25 clinical subtasks](https://github.com/MedMLX/totalsegmentator-mlx#subtasks) including liver segments, liver lesions and lung vessels | CT, MRI |
| [mlx-segment-ct](https://github.com/MedMLX/mlx-segment-ct) | `mlx-segment-ct`, `-ctmr` | Automatic and point-prompted anatomy (VISTA-3D) | CT, MRI |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-liver`, `-pancreas`, `-autopet`, `-brats2021` | Organs, lesions and brain tumors (nnU-Net v2) | CT, PET/CT, brain MRI |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-hepaticvessel` | Hepatic vessels and liver tumors | Portal venous CT |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-veela` | Liver, hepatic veins and portal veins | Portal venous CT |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-atlas2023-liver` | Liver and tumor in hepatocellular carcinoma | Contrast-enhanced T1 MRI |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `nnunet-*` | DKFZ nnU-Net Model Hub: organs, tumors, vessels and lesions ([all models](https://github.com/MedMLX/medmlx/blob/main/docs/models.md)) | CT, MRI, PET/CT |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `siam` | Whole-head anatomy (SIAM v0.3) | Head MRI, CT |
| [nnunet-mlx](https://github.com/MedMLX/nnunet-mlx) | `siam-v4` | Whole-head tissue cascade (1 mm → 0.5 mm) and sub-region parcellation (SIAM v0.4) | Head MRI, CT |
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
| [nninteractive-mlx](https://github.com/MedMLX/nninteractive-mlx) | `nninteractive` | Point, box, scribble or lasso prompts in 3D (nnInteractive) | CT, MRI, PET, microscopy |

### Detection & vision-language

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [lung-nodule-mlx](https://github.com/MedMLX/lung-nodule-mlx) | `lung-nodule` | Lung nodule detection (MONAI RetinaNet) | Chest CT |
| [mlx-reason-ct](https://github.com/MedMLX/mlx-reason-ct) | `mlx-reason-ct` | CT reports and question answering (NV-Reason-CT) | CT |
| [medmlx](https://github.com/MedMLX/medmlx/blob/main/docs/reason-ct-tools.md) | `reason-ct-tools` | Lung nodule detection, MedSAM2 masks, measurements and CT report | Chest CT |
| [med-vlm-mlx](https://github.com/MedMLX/med-vlm-mlx) | `medgemma` | Visual QA and image descriptions (MedGemma 1 and 1.5)* | 2D images |
| [med-vlm-mlx](https://github.com/MedMLX/med-vlm-mlx) | `medgemma-2` | Visual QA and image descriptions (MedGemma 2 E4B and 26B-A4B)* | 2D images |

### Synthesis

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [mlx-generate-ctmr](https://github.com/MedMLX/mlx-generate-ctmr) | `mlx-generate-ctmr-ct`, `-mr`, `-mr-brain` | Synthetic 3D CT and MRI (NV-Generate) | Label maps |
| [lesiondiffusion-mlx](https://github.com/MedMLX/lesiondiffusion-mlx) | `lesiondiffusion` | Synthetic lesions (LesionDiffusion) | CT and organ mask |
| [fdg-pet-ct-mlx](https://github.com/MedMLX/fdg-pet-ct-mlx) | `fdg-pet-ct` | Synthetic FDG PET (weight-free) | CT and organ labels |

### Features

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [merlin-mlx](https://github.com/MedMLX/merlin-mlx) | `merlin` | CT embeddings, spatial feature maps and phenotype probabilities | CT |
| [merlin-mlx](https://github.com/MedMLX/merlin-mlx) | `merlin-five-year` | Five-year risk estimates for six chronic diseases | CT |
| [merlin-mlx](https://github.com/MedMLX/merlin-mlx) | `merlin-text` | Text embeddings and similarity between a CT and a report | Report text, optional CT features |
| [merlin-mlx](https://github.com/MedMLX/merlin-mlx) | `merlin-report` | Draft findings for 13 organ systems | Abdominal CT |
| [radimagenet-mlx](https://github.com/MedMLX/radimagenet-mlx) | `radimagenet-*` | Radiology image embeddings (RadImageNet) | 2D images |
| [biomedclip-mlx](https://github.com/MedMLX/biomedclip-mlx) | `biomedclip` | Image-text matching and embeddings (BiomedCLIP) | 2D images, text |
| [medmlx](https://github.com/MedMLX/medmlx/blob/main/docs/workflows.md#segment-organs-and-extract-radiomics) | `segment-radiomics` | Organ segmentation and radiomics | CT |
| [mlx-radiomics](https://github.com/MedMLX/mlx-radiomics) | `mlxradiomics` | Radiomics features and voxel maps (weight-free) | Image and label mask |

### Registration

| Repository | medmlx ID | Task | Input |
| :--- | :--- | :--- | :--- |
| [unigradicon-mlx](https://github.com/MedMLX/unigradicon-mlx) | `unigradicon`, `multigradicon` | Deformable 3D registration and label-map warping (uniGradICON, multiGradICON) | CT or MRI pairs |

\* Requires a local `weights_path` folder. `medgemma` and `medgemma-2` are not included in `medmlx[all]` and install separately through [`med-vlm-mlx`](https://github.com/MedMLX/medmlx/blob/main/docs/medvlm-bridge.md).

</details>

## Community

- [Request a model](https://github.com/MedMLX/.github/issues/new?template=model-request.yml) to run on your Mac.
- [Ask a question](https://github.com/MedMLX/.github/discussions/categories/q-a) about installation, model selection or usage.
- [Report a bug](https://github.com/MedMLX/.github/blob/main/SUPPORT.md#report-a-bug) in the affected package or on the [website repository](https://github.com/MedMLX/medmlx.org).
- [Share your work](https://github.com/MedMLX/.github/discussions/categories/show-and-tell) with MedMLX.

## Cite & notices

[Image credits](https://medmlx.org/assets/hero/credits.html)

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
Individual repositories, third-party components, model weights and datasets retain their own licenses and notices; see each repository's `LICENSE` and `THIRD_PARTY_NOTICES.md`.
MedMLX is research software and is not a medical device; model outputs require human review.
