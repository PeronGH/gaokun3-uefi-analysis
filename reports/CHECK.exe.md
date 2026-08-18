# CHECK.exe — CapAgent (Windows-side prep agent)

## 1. Summary

`CHECK.exe` is Huawei's **"CapAgent"** — the Windows-side agent that *prepares* a
UEFI-capsule BIOS update. It does not flash the BIOS; it stages EFI capsule files on
the ESP and arranges for the next boot to apply them. Manifest title: "Huawei
Firmware Update Program", `requireAdministrator`.

| Attribute | Value |
|-----------|-------|
| File | `CHECK.exe` (144,384 bytes) |
| Format | PE32+ x86-64, GUI, 6 sections |
| Packed | No (UPX: not packed) |
| Signed | No certificate table |
| Imports | KERNEL32, USER32, ADVAPI32, ole32, OLEAUT32, MSVCP140 |

## 2. Behavior

### 2.1 Eligibility gates
- Verifies a **Huawei PC** ("Please install on Huawei PC, wait for 10s to continue"),
  checks the board against `MachineTypeList.xml` whitelist.
- Reads current BIOS version from registry `HARDWARE\DESCRIPTION\System\BIOS\` and
  SMBIOS (`GetSystemFirmwareTable` → `SMBiosData`, WMI `MSSMBios_RawSMBiosTables`).
- Enforces `versionCode >= 110` for board codenames **wrightb / kelvinc / machc**
  (Qualcomm 8cx-family board codenames); otherwise "BiosVersion is invalided".

### 2.2 BitLocker
- WMI: `SELECT * FROM Win32_EncryptableVolume` in
  `ROOT\CIMV2\Security\MicrosoftVolumeEncryption`.
- If enabled, warns and **suspends** it ("Disable bitlock C:"); resumes on restart.

### 2.3 Locate ESP
- `FindFirstVolumeW` + `QueryDosDeviceW` + `GetEspVolumePath`.

### 2.4 Stage capsule files → `\EFI\HUAWEI\` on ESP
`CapsuleService.efi`, `CapAgent.efi`, `UEFI_FW.bin`, `ME_FW.bin`, `C_FW.bin` /
`EC_FW.bin`, `UX.bmp`.

### 2.5 Set boot variables + reboot
- Manipulates UEFI `BootOrder` / `BootCurrent` / `BootNext` / `BootOrderBackup`.
- On `/REBOOT` triggers reboot (WMI `-RebootCount 1`, `ShutdownPrivilege`).

### 2.6 UI / controls
- CLI: `/REBOOT`, silent mode, `/NoPopMsgBox`, `-filename=` (recovery file),
  `-DeviceName=`, `-upgradeType=` (`/I` or `/M`, else "upgradeType is invalid").
- GDI+ renders `UX.bmp` as a fullscreen "Firmware updating, please wait… do not press
  the Power button" screen.
- Logs to `C:\AgentLog.log`; `IsDebuggerPresent` anti-debug; spawns a child process
  and reads its output (`CreateProcessW`/`CreatePipe`/`ReadFile`).

## 3. Relationship to the rest of the package

`CHECK.exe` represents a **different, parallel** capsule path from the one
`install.cmd` uses. It references Intel `ME_FW.bin` and x86-64 EFI files, which do not
match this ARM64 product — so it is likely shared/legacy Windows-PC tooling bundled
alongside. The authoritative path for this MateBook E Go update is
`install.cmd` → `SysStateDriver` + `QCFirmwareUpdate.exe` (see `flash-flow.md`).