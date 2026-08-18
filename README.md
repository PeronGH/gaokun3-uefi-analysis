# bios-analysis

Static analysis of the Gaokun 8CX (Snapdragon 8cx Gen 3, Qualcomm "MakenaWP") BIOS
update package for Huawei Windows-on-ARM laptops.

The analysis lives in [`reports/`](reports/) — see its [`README`](reports/README.md)
for the topic index. Tooling in [`tools/`](tools/). The analyzed firmware/Windows
binaries are kept locally in `binaries/` (git-ignored), and derived firmware blobs
in `extracted/` (git-ignored, regenerable via `tools/fv_parse.py`).