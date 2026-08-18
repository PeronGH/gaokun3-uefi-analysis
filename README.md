# Gaokun 3 UEFI Analysis

Static analysis of the BIOS update package for the **Huawei MateBook E Go**
(Snapdragon 8cx Gen 3 / SC8280XP, Qualcomm codename "Makena", Huawei board
"Gaokun") — a Windows-on-ARM 2-in-1.

The analysis lives in [`reports/`](reports/) — see its [`README`](reports/README.md)
for the topic index. Tooling in [`tools/`](tools/). The analyzed firmware/Windows
binaries are kept locally in `binaries/` (git-ignored), and derived firmware blobs
in `extracted/` (git-ignored, regenerable via `tools/fv_parse.py`).