---
title: MedMLX
sdk: static
thumbnail: https://medmlx.org/assets/brand/social-card.png
app_file: index.html
---

<a href="https://medmlx.org/"><img alt="MedMLX medical imaging models for Apple Silicon. SIAM head MRI, TotalSegmentator CT and Radiomics feature maps." src="https://huggingface.co/spaces/MedMLX/README/resolve/main/medmlx.png" width="100%"></a>

Run published imaging models locally with [MLX](https://github.com/ml-explore/mlx). Select an image for model weights and code, or try the CT example below.

[Browse models](https://medmlx.org/models/) · [Get started](https://medmlx.org/get-started/) · [GitHub](https://github.com/MedMLX) · [Weights](https://huggingface.co/MedMLX/models) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

<a href="https://huggingface.co/MedMLX/musclemap-mlx"><img src="https://medmlx.org/assets/hero/catalog-musclemap-mlx-compact.webp" alt="MuscleMap. Muscle and bone labels on CT" width="25%"></a><a href="https://huggingface.co/MedMLX/synthseg-mlx"><img src="https://medmlx.org/assets/hero/catalog-synthseg-mlx-compact.webp" alt="SynthSeg. Brain MRI labels" width="25%"></a><a href="https://huggingface.co/MedMLX/segresnet-renal-cect-mlx"><img src="https://medmlx.org/assets/hero/catalog-segresnet-mlx-compact.webp" alt="SegResNet. Renal structures on CT" width="25%"></a><a href="https://huggingface.co/MedMLX/flexray-mlx"><img src="https://medmlx.org/assets/hero/catalog-flexray-mlx-compact.webp" alt="FleXray. Rib labels on a chest radiograph" width="25%"></a>

## Explore a CT in 3D

[Open the interactive viewer](https://huggingface.co/spaces/MedMLX/README). Rotate the anatomy, move through 198 slices and select an organ, muscle or bone to see its mask. The viewer uses precomputed TotalSegmentator and MuscleMap results. Volumes cover only the displayed portion of the scan.

The viewer uses a cropped and windowed CT from [autoPET-III-Lite](https://huggingface.co/datasets/YongchengYAO/autoPET-III-Lite), case fdg_0117d7f11f, under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

## Try a different CT on your Mac

Save the [sample CT](https://raw.githubusercontent.com/wasserth/TotalSegmentator/d89e47f73d24f5fba732a715aeb6fdc0ae34526b/tests/reference_files/example_ct_sm.nii.gz) as `ct.nii.gz` in your working folder, or use the path to your own scan.

```sh
uv tool install --python 3.13 "medmlx[segment,mcp]>=0.17.0"
medmlx doctor totalsegmentator
medmlx run totalsegmentator image_path=ct.nii.gz mode=fast output_dir=segmentation
```

Open `segmentation/mask.nii.gz` over the source CT to review the labels. The first fast run downloads 66 MB of weights. The [TotalSegmentator model card](https://huggingface.co/MedMLX/totalsegmentator-mlx) describes the checkpoint.

For a sample CT with an automatic preview, run `medmlx demo`. See the [Python guide](https://medmlx.org/python/) or [connect an MCP client](https://medmlx.org/mcp/).

[More examples](https://huggingface.co/spaces/MedMLX/README/resolve/main/showcase/medmlx.jpg) · [Image credits](https://medmlx.org/assets/hero/credits.html)
