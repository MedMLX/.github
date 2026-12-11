---
title: MedMLX
sdk: static
app_file: index.html
---

<img alt="MedMLX medical imaging models for Apple Silicon. SIAM head MRI, TotalSegmentator CT and Radiomics feature maps." src="https://huggingface.co/spaces/MedMLX/README/resolve/main/medmlx.png" width="100%">

Run published imaging models locally with [MLX](https://github.com/ml-explore/mlx). Choose a model below for weights, sample outputs and code.

[Website](https://medmlx.org) · [GitHub](https://github.com/MedMLX) · [Models](https://huggingface.co/MedMLX/models) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

```sh
uv tool install --python 3.13 "medmlx[all,mcp]"
medmlx run mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
```

Weights download automatically on first use. Run `medmlx models` to list every installed model, or connect `medmlx serve` as an MCP server.

<img alt="MedMLX outputs across CT, PET/CT, radiographs, endoscopy and MRI" src="https://huggingface.co/spaces/MedMLX/README/resolve/main/showcase/medmlx.jpg" width="100%">

[Image credits](https://medmlx.org/assets/hero/credits.html)
