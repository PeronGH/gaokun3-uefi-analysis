# Reports — Huawei MateBook E Go (Snapdragon 8cx Gen 3) BIOS Update Analysis

One report per topic. Each is updated in place as new findings land.

| Topic | File | Status |
|-------|------|--------|
| Overall flash flow / `install.cmd` orchestrator | [`flash-flow.md`](flash-flow.md) | ✅ |
| Provenance & replication (download → extract → analyze) | [`provenance.md`](provenance.md) | ✅ |
| `QCFirmwareUpdate.exe` (Qualcomm FMP capsule stager) | [`QCFirmwareUpdate.md`](QCFirmwareUpdate.md) | ✅ |
| `GKQ83216.bin` (the firmware capsule contents) | [`GKQ83216_bin.md`](GKQ83216_bin.md) | ✅ |
| `CHECK.exe` (CapAgent, Windows-side prep agent) | [`CHECK.exe.md`](CHECK.exe.md) | ✅ |
| `SetOsLangType.exe` (OS-language → UEFI var) | [`SetOsLangType.md`](SetOsLangType.md) | ✅ |
| `SysStateDriver.sys` (kernel driver — persists power state) | [`SysStateDriver.md`](SysStateDriver.md) | ✅ |
| NSIS installer `Gaokun_8CX_BIOS_…_2.16.exe` | source of the payloads — see [`provenance.md`](provenance.md) | ✅ |

## Supporting artifacts

- `../references/UefiSecureBootEnablement.pdf` / `.docx` — Qualcomm field doc that documents `QCFirmwareUpdate.exe` (source: archive.org `secure-boot-debug` collection).
- `../extracted/` — firmware blobs unpacked from `GKQ83216.bin`.
- `../tools/fv_parse.py` — UEFI Firmware Volume / FFS parser.