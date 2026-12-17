# MedMLX brand assets

## Mark

The mark is a 3×3 grid of voxels. The plus-shaped cells are a segmentation mask and the center cell is the voxel in focus. Keep at least one voxel width of clear space around it, and draw it only in black, white and gray.

| File | Use |
|---|---|
| `avatar.svg`, `avatar.png` | Stacked crimson Med / neutral MLX wordmark on white; 1024 px square PNG |
| `github-avatar.svg`, `github-avatar.png` | Horizontal MedMLX wordmark on black; PNG is 1024 px square for the GitHub organization |
| `mark.svg`, `mark.png` | Mark on a rounded tile |
| `mark-on-dark.svg`, `mark-on-light.svg` | Mark without a tile |
| `lockup-on-dark.svg`, `lockup-on-light.svg` | Mark and wordmark, with PNGs at 240 px tall |
| `medmlx.png` | Shared GitHub and Hugging Face profile banner with SIAM, TotalSegmentator and Radiomics outputs, 1600 × 480. [Image credits](https://medmlx.org/assets/hero/credits.html) |
| `banner-dark.svg`, `banner-light.svg` | Synthetic CT header with a horizontal wordmark directly on the background, with PNGs at 1600 × 480 |
| [`social/MedMLX.png`](social/MedMLX.png) | GitHub profile repository preview with paired muscle and rib labels, 1280 × 640 |
| [`social/mlx-segment-ct.png`](social/mlx-segment-ct.png) | MLX-Segment-CT repository preview with a VISTA-3D abdominal segmentation |
| [`social/medmlx-package.png`](social/medmlx-package.png) | Python, CLI and MCP package preview with TotalSegmentator |
| [`social/medmlx.org.png`](social/medmlx.org.png) | Website repository preview with the SynthSeg cortical surface |
| `social/` | Repository social preview images, 1280 × 640 |

## Color

| Name | Hex | Use |
|---|---|---|
| Black | `#0A0A0A` | Dark background, text and mask on light |
| White | `#FFFFFF` | Light background, text and mask on dark |
| Crimson | `#A51C30` | Med in the wordmark (Harvard crimson) |
| Gray | `#D5D5D5` | X in the wordmark and center voxel |
| Graphite | `#262626` | Background voxels on dark |
| Silver | `#E5E5E5` | Background voxels on light, rules on light |
| Muted on dark | `#A1A1A6` | Secondary text on Black |
| Muted on light | `#6E6E73` | Secondary text on White |

The wordmark uses crimson for “Med”, black on light or white on dark for “ML”, and
the light gray sampled from the Apple MLX reference for “X”. Keep the mark and
supporting text neutral.

## Avatar

The GitHub organization avatar uses the horizontal wordmark on black, with room
for a circular crop. The stacked wordmark on white remains available for other
services. In both versions “Med” is crimson and “X” is light gray. Keep the voxel
mark for lockups and other icon uses.

## Type

IBM Plex Sans SemiBold for the wordmark and titles, IBM Plex Sans Regular for body text, and IBM Plex Mono for code and labels. All three are under the SIL Open Font License. The SVGs contain text as outlines and render without the fonts installed.

## Banner image

`tools/phantom.py` draws the CT slice in the light and dark SVG banners from hand-placed ellipses. The white region (black on light) is a liver mask. Its center voxel and four neighbors repeat the mark. The light version prints the slice as a negative.

## Regenerating

```bash
uv sync --locked
.venv/bin/python tools/make_brand.py                                  # marks and banners
.venv/bin/python tools/social_preview.py "ModelName" a.png b.png -o social.png
```

`tools/social_preview.py` builds a 1280 × 640 black preview with the MedMLX wordmark and display title above the images. Pass `--trim`, `--zero-bg 12`, `--gap 32`, or `--rows 2` as needed. The renderer enforces GitHub's 1 MB PNG limit. `tools/make_brand.py social` copies selected artwork for repositories in `SOCIAL_ARTWORK`. Use `--footer` only for a custom line of text. Keep the package and profile filenames distinct on case-insensitive drives.

The PNG renderer requires the native Cairo library. On macOS, run
`brew install cairo` and `export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix cairo)/lib"`
before the generation commands. The first run downloads IBM Plex fonts to
`tools/.fonts/`; subsequent runs use that cache. Generated files are overwritten.
Repository cards default to `brand/social/`; pass `--out DIR` to choose another
directory. The `--org` form requires the GitHub CLI and lists up to 500
repositories; it skips names starting with a dot and excludes private repositories
unless `--private` is supplied.

GitHub has no API for organization avatars or social preview images. Upload the avatar under the organization's Settings → Profile, and each card under the repository's Settings → General → Social preview.

### Repository previews from the model gallery

The [profile preview](social/MedMLX.png), also available as [profile.png](social/profile.png), pairs the muscle and rib labels from the same [autoPET-III-Lite](https://huggingface.co/datasets/YongchengYAO/autoPET-III-Lite) CT. See the [image credits](https://medmlx.org/assets/hero/credits.html#link-previews) for the sources.

```bash
.venv/bin/python tools/make_brand.py social .github --out "$OUTPUT"
.venv/bin/python tools/make_brand.py social radimagenet-mlx --out "$OUTPUT"
```
