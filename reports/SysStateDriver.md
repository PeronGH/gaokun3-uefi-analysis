# SysStateDriver.sys — Kernel Driver

## 1. Summary

`SysStateDriver.sys` is a **Huawei kernel driver** that records the current **system
power state** into a UEFI NVRAM variable named **`SystemState`** whenever a power
transition occurs. `install.cmd` loads and starts it right before the firmware
capsule is staged, so the power state survives the firmware-update reboot.

| Attribute | Value |
|-----------|-------|
| File | `SysStateDriver.sys` (26,776 bytes) |
| Format | PE32+ ARM64, native kernel driver (subsystem `Native`) |
| Link timestamp | 2022-07-01 10:20:32 UTC |
| Signed | Yes — "Huawei Device Co., Ltd." (GlobalSign), MS timestamp |
| PDB | `D:\sysstate\SysStateDriver_dev\feature\sys\ARM64\Release\SysStateDriver.pdb` |
| Sections | `.text` `.rdata` `.data` `.pdata` `INIT` `.reloc` |

## 2. Notable imports

| API | Purpose |
|-----|---------|
| `ExGetSystemFirmwareTable` | read SMBIOS (`'RSMB'`) to verify the machine |
| `ExSetFirmwareEnvironmentVariable` | write the `SystemState` UEFI variable |
| `IoCreateDevice` / `IoDeleteDevice` | create `\Device\sysPowerDevice` |
| `IoGetDeviceObjectPointer` + `IoAttachDeviceToDeviceStack` | attach to `\Device\USBFDO-0` |
| `PoCallDriver` / `PoStartNextPowerIrp` / `IofCallDriver` / `IofCompleteRequest` | power-IRP pass-through |
| `KeDelayExecutionThread` | retry delay (sleep) |
| `RtlEqualString` / `RtlInitString` | string comparison (SMBIOS scan) |
| `ExAllocatePoolWithTag` / `ExFreePoolWithTag` | memory (pool tag `PSYS`) |
| `DbgPrint` / `DbgPrintEx` | debug logging |

## 3. Behavior

### 3.1 DriverEntry / init
1. Reads SMBIOS via `ExGetSystemFirmwareTable('RSMB', …)`.
2. Scans the SMBIOS structures for the substring **`HUAWEI`**:
   - found → `This is a huawei PC:`, continue;
   - absent → `This is not a huawei PC:` and fails.
3. Creates device **`\Device\sysPowerDevice`** (`IoCreateDevice`).
4. Opens **`\Device\USBFDO-0`** and attaches to its device stack
   (`IoGetDeviceObjectPointer` + `IoAttachDeviceToDeviceStack`).
5. Registers a power dispatch handler (`IRP_MJ_POWER`).

### 3.2 Power dispatch
On a power IRP flowing through the attached stack, the driver:

1. Reads the power state fields from the IRP stack location.
2. Forwards the IRP down the stack (`PoCallDriver` / `PoStartNextPowerIrp`) and
   completes it (`IofCompleteRequest`).
3. Writes a **2-byte value** (derived from the power state) to the UEFI variable
   **`SystemState`**, retrying up to 5 times with `KeDelayExecutionThread` delays.
   - success → `sysStateDriver :update variable success.`
   - failure → `sysStateDriver :update  variabel  failed.`

### 3.3 The variable it writes

| Field | Value |
|-------|-------|
| Name | `SystemState` (UTF-16) |
| Vendor GUID | `{5DA4B4F4-F6A6-4FF8-8992-1F73466C9E52}` |
| Data | 2 bytes (power state from the IRP) |
| Attributes | `7` = NON_VOLATILE \| BOOTSERVICE_ACCESS \| RUNTIME_ACCESS |

Other strings present (device/ACPI related, not yet fully mapped): `PSYS`,
`PSYSBMSRe`, `GCTL`, `SystemState`, `\Device\USBFDO-0`.

## 4. Purpose in the update chain

The driver is the missing piece that closes the `install.cmd` sequence:

```
install.cmd
  ├─ SysStateDriver.sys  → persists power state to UEFI var "SystemState"
  ├─ SetOsLangType.exe   → persists OS language to UEFI var "OsLanguageType"
  ├─ ren GKQ83216.bin → GKQ83.bin
  └─ QCFirmwareUpdate.exe -SrcFile .\GKQ83.bin -Force -Verbose
        → stages capsule on ESP → reboot → UEFI applies it
```

Both the driver and `SetOsLangType.exe` exist for the same reason: **pin state into
UEFI NVRAM before the capsule flash, so the new firmware can restore it afterwards**
(language for the UI; power state for resume). The driver is *not* used by
`QCFirmwareUpdate.exe` itself — its role is orthogonal to the capsule copy.

## 5. Open questions

- The exact 2-byte value encoding (which IRP power fields map to which bytes) — the
  precise power-state encoding used by the firmware's `SystemState` consumer.
- Which UEFI component reads `SystemState` back (likely a power/BDS driver inside the
  16 MB DXE FV — see `GKQ83216_bin.md`).
- The meaning of `PSYS` / `PSYSBMSRe` / `GCTL` (ACPI power-system/BMS-related).