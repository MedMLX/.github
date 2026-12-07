---
title: MedMLX
sdk: static
app_file: index.html
---

<img alt="MedMLX: native medical imaging models on Apple Silicon" src="https://huggingface.co/spaces/MedMLX/README/resolve/main/banner-dark.png" width="100%">

Native medical imaging models on Apple Silicon, built with [MLX](https://github.com/ml-explore/mlx).
Segmentation, detection, synthesis and CT reasoning, running locally on your Mac.

[Website](https://medmlx.org) · [GitHub](https://github.com/MedMLX) · [Models](https://huggingface.co/MedMLX/models) · [Paper](https://www.medrxiv.org/content/10.64898/2026.10.28.26366762v1)

```sh
uv tool install --python 3.13 "medmlx[all,mcp]"
medmlx run mlx-segment-ct image_path=ct.nii.gz output_dir=segment-ct
```

Weights download automatically on first use. Run `medmlx models` to list every installed model, or connect `medmlx serve` as an MCP server.

<img alt="MedMLX outputs across CT, PET/CT, radiographs, endoscopy and MRI" src="https://huggingface.co/spaces/MedMLX/README/resolve/main/showcase/medmlx.jpg" width="100%">
