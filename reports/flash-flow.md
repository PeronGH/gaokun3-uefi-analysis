# flash-flow — Overall BIOS Update Flow

## 1. Purpose

Documents how the **Huawei MateBook E Go** (Snapdragon 8cx Gen 3 / SC8280XP)
BIOS update package works end to
end: what runs, in what order, and what actually applies the firmware.

## 2. Entry point: `install.cmd`

The orchestrator (DOS batch). It takes one optional arg — any non-empty value means
"silent" mode (no logging).

```
install.cmd [silent-flag]
```

Variables it sets:

| Variable | Value | Meaning |
|----------|-------|---------|
| `flash_guid` | `82315653-fe98-4014-82cf-ef099fa9357c` | FMP `UpdateImageTypeId` of the capsule payload |
| `finaly_bin_file` | `GKQ83216.bin` | firmware capsule as shipped |
| `target_bin_file` | `GKQ83.bin` | name it is renamed to before flashing |
| `log_file` | `C:\update_bios_execute_log.txt` | non-silent log |

Sequence (non-silent branch):

```
1. install & start kernel driver
     sc stop/delete/create/start SysStateDriver   (SysStateDriver.sys, demand, kernel)

2. record OS language
     SetOsLangType.exe                            → UEFI var OsLanguageType

3. stage firmware + set flag
     ren GKQ83216.bin GKQ83.bin
     QCFirmwareUpdate.exe -SrcFile .\GKQ83.bin -Force -Verbose
```

Exit codes surfaced by the script:

| Code | Meaning (per script) |
|------|----------------------|
| 0 | "Update prepare OK, please reboot now." |
| 5 | "Please run this application with administrator rights." |

## 3. Full chain

```
install.cmd
  ├─ SysStateDriver.sys      ring-0 driver (role TBD — see §5)
  ├─ SetOsLangType.exe       save OS UI language to UEFI var OsLanguageType
  ├─ ren GKQ83216.bin → GKQ83.bin
  └─ QCFirmwareUpdate.exe -SrcFile .\GKQ83.bin -Force -Verbose
        ├─ require admin (exit 5 if not)
        ├─ validate FMP capsule GUID {6DCBD5ED-…}
        ├─ locate ESP (GPT scan via IOCTL_DISK_GET_DRIVE_LAYOUT_EX)
        ├─ copy capsule → ESP:\EFI\UpdateCapsule\
        └─ exit 0  → "Update prepare OK, please reboot now."

REBOOT
  └─ UEFI firmware sees capsule in EFI\UpdateCapsule\
       ├─ CapsuleRuntimeDxe / FmpDxe / SpiNorDxe (inside GKQ83.bin's own DXE FV)
       └─ reflash: XBL/UEFI + TZ/QSEE + AOP + DDR fw + boot-config partition
```

The **flash itself happens in UEFI on reboot** — nothing in Windows writes SPI directly.
The capsule contains everything needed to replace the whole firmware stack (see
`GKQ83216_bin.md`).

## 4. Two update paths exist in this package

The package ships **two different** capsule mechanisms:

| | Path A (used by `install.cmd`) | Path B (used by `CHECK.exe`) |
|---|---|---|
| Flasher | `QCFirmwareUpdate.exe` (ARM64) | `CHECK.exe` (x64, "CapAgent") |
| Payload | `GKQ83.bin` FMP capsule | `UEFI_FW.bin` / `ME_FW.bin` / `C_FW.bin` / `EC_FW.bin` + `CapsuleService.efi` / `CapAgent.efi` |
| Stage location | `ESP:\EFI\UpdateCapsule\` | `ESP:\EFI\HUAWEI\` |
| Reboot trigger | manual ("please reboot now") | `BootNext` set + `/REBOOT` |
| Architecture | ARM64, native to this SoC | x86-64; references Intel `ME_FW.bin` → likely shared/legacy tooling |

Path A is authoritative for this ARM64 product. Path B looks like shared Windows-PC
tooling carried alongside (it even references the Intel ME firmware, which does not
exist on this SoC).

## 5. `SysStateDriver.sys` — resolved

It does **not** talk to the flasher. It is a Huawei kernel driver that:

1. Verifies the machine is a Huawei PC (scans SMBIOS for `HUAWEI`).
2. Creates `\Device\sysPowerDevice` and attaches to the `\Device\USBFDO-0` stack.
3. On power IRPs, writes a 2-byte power-state value to the UEFI variable
   `SystemState` (GUID `{5DA4B4F4-F6A6-4FF8-8992-1F73466C9E52}`), retrying up to 5×.

Its role is to **persist the system power state into UEFI NVRAM** so it survives the
capsule flash/reset — the same pattern as `SetOsLangType.exe` (which persists the OS
language). Full details: [`SysStateDriver.md`](SysStateDriver.md).