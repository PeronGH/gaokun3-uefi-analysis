# Provenance & Replication

How the analyzed binaries were obtained, and how to reproduce the extraction and
analysis.

## 1. Source

| Item | Value |
|------|-------|
| Installer | `Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe` |
| Downloaded from | `https://github.com/whitelewi1-ctrl/matebook-e-go-linux/raw/refs/heads/master/drivers/Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe` |
| SHA-256 | `b24abe76148bed32e3add10827701025cb917e216a359861e6f57f0f9797d1a6` |

This is the Huawei BIOS update package for the **MateBook E Go**
(Snapdragon 8cx Gen 3 / SC8280XP), republished in the
`whitelewi1-ctrl/matebook-e-go-linux` repository.

## 2. Extraction

The installer is a **Nullsoft (NSIS 3, Unicode) self-extracting archive**. Extract it
with 7-Zip:

```
7z x Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe
```

This yields the 9 payload files below (plus NSIS internals under `$PLUGINSDIR`:
`InstallOptions.dll`, `System.dll`, `nsExec.dll`, `ioSpecial.ini`,
`modern-wizard.bmp`).

## 3. Payload inventory

| File | Size | SHA-256 |
|------|------|---------|
| `GKQ83216.bin` | 8,921,998 | `9a6bf53ecb755a7d6a1ee52e35b13d885fe454bfb76ded77917daa88338db9d7` |
| `QCFirmwareUpdate.exe` | 158,648 | `6ce07b2161f5eb69fe6cb9bad0b15c0fd4063d4d20f7b2b017383d91001c8572` |
| `SetOsLangType.exe` | 3,150,017 | `e3365d96e892db6a5779db0157094fee1217577ae336f636d47cd2a002043163` |
| `SysStateDriver.sys` | 26,776 | `9660877be9f9820c19295d7411fc243541be3aaa7e98e264fe468b32f0c53275` |
| `CHECK.exe` | 144,384 | `9ff082a3058eef23275b93c82abee9538756b6abcbefd136bff09878f80b00d6` |
| `install.cmd` | 1,748 | `d9bfa552f47135a085d510adeeb7177dbe8b114f5b35e1a2cbaa841c958a13ac` |
| `msvcp140.dll` | 627,440 | `86881a7054532019291c162f0a8177980c1c2b45490f7e88543f22915d08d9ff` |
| `vcruntime140.dll` | 85,232 | `6cadb4fef773c23b511acc8b715a084815c6e41dd8c694bc70090a97b3b03fb9` |
| `libwinpthread-1.dll` | 55,808 | `261ad4ca9821bcc396adfe4b7177594657e7da86ec67fda079163fb958791a8e` |

Verified: files re-extracted from the installer match these sizes and hashes.

## 4. Replication (binaries)

```
curl -L -o Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe \
  "https://github.com/whitelewi1-ctrl/matebook-e-go-linux/raw/refs/heads/master/drivers/Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe"
echo "b24abe76148bed32e3add10827701025cb917e216a359861e6f57f0f9797d1a6  Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe" | sha256sum -c
7z x Gaokun_8CX_BIOS_P02-02W-06F_2.16.exe
```

## 5. Replication (analysis)

Tooling installed via `pkg` (apt-managed, no pip):

```
pkg install radare2 capstone binwalk yara exiftool upx
```

Key steps per report:

- **Capsule decode** — `hexdump -C -n 0x80 GKQ83216.bin` (headers at offsets
  `0x00`/`0x20`/`0x30`/`0x58`).
- **Firmware volume / DXE inventory** — `python3 tools/fv_parse.py` (FV + FFS parser)
  after gzip-decompressing blob 1 of the outer FV.
- **PE/EXE triage** — `rabin2 -I/-i/-z/-zz`, `strings`, `llvm-objdump -d`, `r2`.