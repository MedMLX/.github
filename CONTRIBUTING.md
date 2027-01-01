# Contributing to MedMLX

Fixes, model improvements and documentation changes are welcome. For a new
model or a larger change, open a [model request](https://github.com/MedMLX/.github/issues/new?template=model-request.yml)
or an issue in the affected repository first, so we can agree on the approach.

## Open a pull request

1. Branch from `main` in the repository you are changing. Keep each pull
   request to one change.
2. Run the affected tests on an Apple Silicon Mac. Models run on Metal, so
   there are no hosted checks to rely on.
3. Open the pull request against `main` and say what you ran. If numbers
   change, compare them with the original model's output and include both.

A maintainer reviews the pull request and squashes it into one commit. Merged
changes reach PyPI with the package's next release.

## Keep out of pull requests

- Patient data, medical images you may not share, credentials and local paths.
- Model weights. Describe where they come from and their license instead.
- PyTorch, NumPy or CPU fallbacks for model execution.

Report security problems through [SECURITY.md](https://github.com/MedMLX/.github/blob/main/SECURITY.md),
not in a pull request. For questions, see [SUPPORT.md](https://github.com/MedMLX/.github/blob/main/SUPPORT.md).
