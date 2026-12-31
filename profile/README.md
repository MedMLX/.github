<div align="center">

<a href="https://medmlx.org/"><img alt="MedMLX medical imaging models for Apple Silicon. SIAM head MRI, TotalSegmentator CT and Radiomics feature maps." src="https://raw.githubusercontent.com/MedMLX/.github/main/brand/medmlx.png" width="100%"></a>

**More than 130 medical imaging models, running on your Mac.**<br>
Segmentation, detection, registration, synthesis and vision-language models in native [MLX](https://github.com/ml-explore/mlx) on the Apple Silicon GPU. No CUDA machine, no cloud GPU.

[Browse models](https://medmlx.org/models/) · [Get started](https://medmlx.org/get-started/) · [Weights](https://huggingface.co/MedMLX) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

</div>

<p align="center"><a href="https://medmlx.org/workflows/dicom-liver/">Liver volume from DICOM</a> · <a href="https://medmlx.org/workflows/synthseg-mri/">Brain MRI labels</a> · <a href="https://medmlx.org/workflows/radiomics-gpu/">CT radiomics</a> · <a href="https://medmlx.org/workflows/ct-cohort/">Resume a CT batch</a></p>

## Try it

On an Apple Silicon Mac with Metal, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run the demo in a fresh folder.

```sh
uv tool install --python 3.13 "medmlx[all,mcp]"
medmlx doctor totalsegmentator
medmlx demo
```

The demo downloads a small public CT and 66 MB of weights on first use. It prints organ volumes and saves a labeled preview to `medmlx-demo/preview.png`. For a second run, choose a new folder with `medmlx demo --output second-demo`.

**[Python](https://medmlx.org/python/)**

The CLI runs in its own environment. In your Python project, run `uv add "medmlx[segment]"`.
Save a 3D CT in Hounsfield units as `ct.nii.gz` and run this example with the project interpreter.

```python
import medmlx

result = medmlx.run(
    "totalsegmentator", image_path="ct.nii.gz", mode="fast", output_dir="segmentation"
)
print(result.outputs["mask"])
```

**[MCP](https://medmlx.org/mcp/)**

Create a working folder and run the command for your client.

```sh
mkdir -p "$HOME/medmlx-work"
# Claude Code
claude mcp add --scope user medmlx -- "$(uv tool dir --bin)/medmlx" serve --root "$HOME/medmlx-work"
# Codex
codex mcp add medmlx -- "$(uv tool dir --bin)/medmlx" serve --root "$HOME/medmlx-work"
```

See the [setup guide](https://github.com/MedMLX/medmlx/blob/main/docs/setup.md) for offline weights and installation checks. MedMLX is research software. Review model outputs before using them in an analysis.

## Models

<img alt="MedMLX outputs across CT, simulated FDG PET, radiographs, endoscopy and MRI" src="https://huggingface.co/spaces/MedMLX/README/resolve/main/showcase/medmlx.jpg" width="100%">

- **Segmentation:** [TotalSegmentator](https://github.com/MedMLX/totalsegmentator-mlx) (CT, MRI and 25 subtasks), the [nnU-Net Model Hub](https://github.com/MedMLX/nnunet-mlx), [SIAM](https://github.com/MedMLX/nnunet-mlx/blob/main/docs/technical.md#siam-v4) head MRI and CT, [SynthSeg](https://github.com/MedMLX/synthseg-mlx), [MuscleMap](https://github.com/MedMLX/musclemap-mlx), [VISTA-3D](https://github.com/MedMLX/mlx-segment-ct), [SwinUNETR](https://github.com/MedMLX/swin-unetr-mlx), [SegResNet](https://github.com/MedMLX/segresnet-mlx), [UNesT](https://github.com/MedMLX/unest-mlx), [FleXray](https://github.com/MedMLX/flexray-mlx), [FlexibleUNet](https://github.com/MedMLX/flexible-unet-mlx)
- **Prompted segmentation:** [MedSAM2](https://github.com/MedMLX/medsam2-mlx), [SAM 3](https://github.com/MedMLX/sam3-mlx), [BiomedParse v2](https://github.com/MedMLX/biomedparse-mlx), [nnInteractive](https://github.com/MedMLX/nninteractive-mlx)
- **Detection and reports:** [lung nodule detection](https://github.com/MedMLX/lung-nodule-mlx), [NV-Reason-CT](https://github.com/MedMLX/mlx-reason-ct), [MedGemma](https://github.com/MedMLX/med-vlm-mlx) (included in `all`, [download weights separately](https://github.com/MedMLX/medmlx/blob/main/docs/medvlm-bridge.md))
- **Features:** [Merlin](https://github.com/MedMLX/merlin-mlx), [RadImageNet](https://github.com/MedMLX/radimagenet-mlx), [MLX Radiomics](https://github.com/MedMLX/mlx-radiomics)
- **Synthesis:** [NV-Generate CT and MRI](https://github.com/MedMLX/mlx-generate-ctmr), [LesionDiffusion](https://github.com/MedMLX/lesiondiffusion-mlx), [simulated FDG PET](https://github.com/MedMLX/fdg-pet-ct-mlx)
- **Registration:** [uniGradICON and multiGradICON](https://github.com/MedMLX/unigradicon-mlx)

**[Search all models →](https://medmlx.org/models/)** by scan, anatomy or task, with inputs and peak memory for each.

## Community

- [Request a model](https://github.com/MedMLX/.github/issues/new?template=model-request.yml) you want on your Mac.
- [Ask a question](https://github.com/MedMLX/.github/discussions/categories/q-a) about installation, model choice or usage.
- [Report a bug](https://github.com/MedMLX/.github/blob/main/SUPPORT.md#report-a-bug) in the affected package.
- [Show what you built](https://github.com/MedMLX/.github/discussions/categories/show-and-tell) with MedMLX.

## Cite

Sandoval J, Sandoval A Jr, Saleem A. MedMLX: On-Device Medical Imaging AI for Apple Silicon. *medRxiv*. 2026. [doi:10.64898/2026.10.28.26366762](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1) · [Citation file](https://github.com/MedMLX/medmlx/blob/main/CITATION.cff) · [Image credits](https://medmlx.org/assets/hero/credits.html)

Built by [Joseph Sandoval](https://josephsandoval.org/) and [Alfredo Sandoval Jr.](https://alfredo-sandoval.com/) in the [AI-IR Research Group](https://ai-ir.org/) at the University of Texas Medical Branch.
