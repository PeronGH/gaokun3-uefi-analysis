# QCFirmwareUpdate.exe — Analysis Report

## 1. Summary

`QCFirmwareUpdate.exe` is **Qualcomm's Windows UEFI capsule staging tool** for the
Huawei MateBook E Go (Snapdragon 8cx Gen 3, SC8280XP) BIOS update. It does **not**
write to SPI flash directly and it does **not** use the kernel driver
`SysStateDriver.sys`. Its only job is to
validate a firmware payload as a UEFI FMP (Firmware Management Protocol) capsule,
copy it onto the EFI System Partition (ESP), and let the platform firmware apply it
on the next boot.

The actual flash happens at reboot, inside UEFI.

## 2. File identity

| Attribute        | Value                                             |
|------------------|---------------------------------------------------|
| File             | `QCFirmwareUpdate.exe`                            |
| Size             | 158,648 bytes                                     |
| Format           | PE32+ (Windows), AArch64 / ARM64, console (CUI)   |
| Link timestamp   | 2021-09-29 12:59:23 UTC                           |
| Language         | C (UCRT runtime)                                  |
| Sections         | `.text` `.rdata` `.data` `.pdata` `.rsrc` `.reloc`|
| Packed           | No (UPX: not packed)                              |
| Signed           | No certificate table                              |
| SHA-256          | `6ce07b2161f5eb69fe6cb9bad0b15c0fd4063d4d20f7b2b017383d91001c8572` |
| MD5              | `92fd131fec1fda1c26a24aba47b80413`                |
| PDB (debug path) | `Z:\b\WP\BootFW\rel\10.6\UpdateTools\ARM64\Release\QCFirmwareUpdate.pdb` |
| Banner           | `QCFirmwareUpdate — Copyright (c) 2011-2013, 2015-2017 QUALCOMM Incorporated` |

The PDB path confirms provenance: the **BootFW** firmware team's **UpdateTools**
release branch 10.6, built for ARM64.

## 3. Role in the update chain

`install.cmd` invokes it as:

```
QCFirmwareUpdate.exe -SrcFile .\GKQ83.bin -Force -Verbose
```

where `GKQ83.bin` is `GKQ83216.bin` renamed. It returns `0` on success
("Update prepare OK, please reboot now.") or `5` when not run as administrator.

```
install.cmd
  ├─ SysStateDriver.sys   (kernel driver — NOT used by this tool)
  ├─ SetOsLangType.exe    (saves OS UI language to a UEFI variable)
  ├─ ren GKQ83216.bin → GKQ83.bin
  └─ QCFirmwareUpdate.exe -SrcFile .\GKQ83.bin -Force -Verbose
        → validate FMP capsule
        → copy to ESP:\EFI\UpdateCapsule\
        → exit 0

reboot → UEFI firmware consumes capsule in EFI\UpdateCapsule\ → new BIOS
```

## 4. Command-line interface

Usage strings extracted from the binary:

```
QCFirmwareUpdate.exe <Path to Capsule (first arg)> -Force (optional) -Verbose (optional)
QCFirmwareUpdate.exe -SrcDir <Path to Capsule> -Force (optional) -Verbose (optional)
QCFirmwareUpdate.exe -SrcFile <Capsule file (with/without wild-card)> -Force (optional) -Verbose (optional)
QCFirmwareUpdate.exe -Result -CapName <Name of the capsule file (optional)> -Verbose (optional)
```

| Option      | Meaning                                                       |
|-------------|---------------------------------------------------------------|
| `-SrcFile`  | Single capsule file to stage (wildcards allowed).              |
| `-SrcDir`   | Directory containing capsule files to stage.                   |
| `-Force`    | Overwrite an existing file of the same name on the ESP.        |
| `-Verbose`  | Verbose logging.                                               |
| `-Result`   | Print the result of the last firmware update attempt.          |
| `-CapName`  | Capsule file name to report on (with `-Result`).               |

## 5. Notable imports

| API                                        | Purpose                                   |
|--------------------------------------------|-------------------------------------------|
| `CreateFileW`, `DeviceIoControl`           | Open `\\.\PhysicalDriveN`, query GPT layout |
| `CopyFileW`, `CreateDirectoryW`, `WriteFile`, `ReadFile`, `FlushFileBuffers` | Copy capsule to ESP |
| `GetFirmwareEnvironmentVariableW`, `SetFirmwareEnvironmentVariableW` | Read/write UEFI report variables |
| `AdjustTokenPrivileges`, `LookupPrivilegeValueW`, `OpenProcessToken` | Enable `SeSystemEnvironmentPrivilege` |
| `CheckTokenMembership`, `AllocateAndInitializeSid`, `FreeSid` | Administrator check (exit 5) |
| `RtlCompareMemory`                         | 16-byte GUID comparison in capsule validation |
| `wcstol`, `wcsicmp`, `wcsncmp`, `atol`     | Argument parsing                          |

## 6. Program flow

### 6.1 Argument parsing
Parses `-SrcFile` / `-SrcDir` / `-Force` / `-Verbose` / `-Result` / `-CapName`.
A bare first positional argument is also accepted as the capsule path.

### 6.2 Administrator check
Verifies the current token is a member of the Administrators group. If not:

> This application requires an Administrator mode command window. Exiting!...

and exits with code **5** (the code `install.cmd` maps to
"run this application with administrator rights").

### 6.3 Privilege elevation
`OpenProcessToken` → `LookupPrivilegeValueW("SeSystemEnvironmentPrivilege")` →
`AdjustTokenPrivileges`, to permit UEFI firmware-environment variable access.

### 6.4 Capsule validation (`IsFMPCapsule`)
For each candidate file:

1. Reads the first 16 bytes = `EFI_CAPSULE_HEADER.CapsuleGuid`.
2. Compares against the **EFI Firmware Management Protocol GUID**
   `{6DCBD5ED-E82D-4C44-BDA1-7194199AD92A}`.
   - Match → `File "%s" is a FMP Capsule`.
   - Mismatch → `GUID matching Failed. File "%s" is not a FMP Capsule`.
3. Rejects files too small to hold the capsule header
   (`File "%s" is not large enough to contain FMP capsule`).

The comparison GUID is not stored as a contiguous 16-byte constant; a static
initializer builds it byte-by-byte at `.data` offset `0x7c0` (`0x1400257c0`)
and stores a pointer to it in a BSS global at `0x1400257e8`.

### 6.5 Locate the EFI System Partition
Enumerates physical disks with `CreateFileW("\\\\.\\PhysicalDriveN")` and
`DeviceIoControl(IOCTL_DISK_GET_DRIVE_LAYOUT_EX)`, then scans GPT entries
(`GPT: Found %d partitions on Disk %d`, paths of the form
`\\?\Harddisk%uPartition%u\`) for the ESP on the UFS or hard disk.

Failure paths all produce:

> Failed locating the EFI System Partition on the EMMC or hard disk.
> The EFI System Partition is required to process the update.
> Please use diskpart to initialize the EFI partition on the device.

### 6.6 Stage the capsule
Copies validated capsule(s) into `EFI\UpdateCapsule\` on the ESP
(`CopyFMPCapsulesToESP` / `ValidateAndCopyFMPCapsuleToESP`).

- Without `-Force`: skips a file if one with the same name already exists.
- With `-Force`: overwrites.

### 6.7 Result reporting (`-Result`)
Reads UEFI variables `CapsuleLast` and `CapsuleMax` (namespace GUID
`{39B68C46-F7FB-441B-B6EC-16B0F69821F3}`) and the per-capsule report variables
(`DumpReportVariable`). Output includes:

```
Capsule GUID                  : …
Capsule ProcessedTime         : MM/DD/YYYY HH:MM
Capsule Status                : 0x… (No update done yet | …)
Capsule FMP Version           : …
Capsule FMP PayloadIndex      : …
Capsule FMP UpdateImageIndex  : …
Capsule FMP UpdateImageTypeId : …
Capsule FMP CapsuleFileName   : …
Capsule FMP CapsuleTarget     : …
```

## 7. GUID inventory

| GUID                                    | Role                                                          |
|-----------------------------------------|---------------------------------------------------------------|
| `{6DCBD5ED-E82D-4C44-BDA1-7194199AD92A}` | EFI Firmware Management Protocol GUID; used to validate the capsule |
| `{39B68C46-F7FB-441B-B6EC-16B0F69821F3}` | Namespace GUID for the `CapsuleLast`/`CapsuleMax` report variables |
| `{82315653-FE98-4014-82CF-EF099FA9357C}` | FMP `UpdateImageTypeId` of the payload (equals `flash_guid` in `install.cmd`) |

## 8. The capsule payload (`GKQ83216.bin` / `GKQ83.bin`)

Header decoded from the first bytes of the file:

```
offset 0x00  EFI_CAPSULE_HEADER
  CapsuleGuid        = {6DCBD5ED-E82D-4C44-BDA1-7194199AD92A}   (FMP protocol GUID)
  HeaderSize         = 0x20
  Flags              = 0x00050000
                       (CAPSULE_FLAGS_PERSIST_ACROSS_RESET | CAPSULE_FLAGS_POPULATE_SYSTEM_TABLE)
  CapsuleImageSize   = 0x0088238E = 8,921,998  (entire file)

offset 0x20  EFI_FIRMWARE_MANAGEMENT_CAPSULE_HEADER
  Version            = 1
  EmbeddedDriverCount = 0
  PayloadItemCount   = 1
  ItemOffsetList[0]  = 0x10

offset 0x30  EFI_FIRMWARE_MANAGEMENT_CAPSULE_IMAGE_HEADER
  Version            = 2
  UpdateImageTypeId  = {82315653-FE98-4014-82CF-EF099FA9357C}
```

This validates cleanly against the tool's `IsFMPCapsule` check, confirming that
`GKQ83216.bin` is a spec-compliant FMP capsule and that `install.cmd`'s
`flash_guid=82315653-fe98-4014-82cf-ef099fa9357c` is the capsule's
`UpdateImageTypeId`. The payload is also **signed** (PKCS#7, `EFI_CERT_TYPE_PKCS7_GUID`).

Full decode of the capsule's contents (7 firmware images + the 16 MB DXE firmware
volume) is in [`GKQ83216_bin.md`](GKQ83216_bin.md).

## 9. External documentation

Qualcomm documents this tool in **"UEFI Secure Boot Enablement"** (field doc; saved
as `../references/UefiSecureBootEnablement.pdf` / `.docx`, source: archive.org
`secure-boot-debug` collection). Verbatim usage:

> 1. Copy OS drivers and `\Packages\FirmwareUpdate\Payload` to USB thumb drive.
> 2. Copy `QCFirmwareUpdate.exe` from `\Packages\driver` to USB thumb drive.
> 3. Boot to **WinPE**, use `installwoa.cmd` to install OS drivers.
> 4. Run: `QCFirmwareUpdate.exe X:\Payload`
> 5. Type: `exit` to reboot the device
> 6. Confirm device is updated to new firmware by checking firmware version number

Security note from the same doc:

> The firmware update packages from release 1130 onwards are signed with the Qualcomm
> Test PK… the firmware update payload `.efi` file is authenticated against the
> Platform Key… e.g. `signtool.exe sign /fd sha256 /f key.pfx QPayload_Liquid.efi`

Observations:

- Confirms the **same mechanism** found statically: stage capsule → reboot → UEFI
  applies it. No direct SPI flash from Windows.
- The doc's flow uses a **directory of `.efi` payloads** (`-SrcDir` / positional path)
  from WinPE; the MateBook E Go package instead feeds a single renamed `.bin` FMP capsule
  (`-SrcFile`). Both modes are supported by the tool.
- Establishes this is a **WinPE-booted, manufacturer-field update path**, separate
  from the in-Windows flow `install.cmd` automates.

## 10. Open questions

- **`SysStateDriver.sys` is not referenced by this binary** — no device path,
  no driver IOCTL. Its installation by `install.cmd` is either vestigial or
  serves a side purpose (e.g. power-state control) outside the capsule path.
  Requires analysis of `SysStateDriver.sys` to determine its role.
- The report-variable namespace `{39B68C46-…}` and the language-variable
  namespace `{8BE4DF61-…}` used by `SetOsLangType.exe` differ; both are
  vendor-chosen and unrelated to the FMP protocol GUID.