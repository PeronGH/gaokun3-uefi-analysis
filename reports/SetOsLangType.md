# SetOsLangType.exe — OS Language → UEFI Variable

## 1. Summary

Records the current Windows UI language into a UEFI NVRAM variable **before** the
flash, so the new firmware knows which language the OS uses after the update
(e.g. BIOS setup screens come up in the right language). `install.cmd` runs it before
`QCFirmwareUpdate.exe`.

| Attribute | Value |
|-----------|-------|
| File | `SetOsLangType.exe` (3,150,017 bytes) |
| Format | PE32+ x86-64, console (CUI), 18 sections |
| Link timestamp | 2022-08-17 22:32:02 UTC |
| Source | `BiosUpdateEntry.cpp` (function names preserved) |

## 2. What it writes

| Field | Value |
|-------|-------|
| UEFI variable name | `OsLanguageType` |
| Namespace GUID | `{8BE4DF61-93CA-11D2-AA0D-00E098032B8C}` |
| Data | 4-byte DWORD: **0 = Chinese, 1 = English** |
| API | `SetFirmwareEnvironmentVariableA` |

Note: `{8BE4DF61-…}` is the well-known WbemLocator CLSID, reused here as the vendor's
UEFI-variable namespace (the same GUID is used for other variables in this firmware).

## 3. Logic

`main` runs four steps:

1. `InputParamPrint` / `GetAndSetVarSetMode` — parse optional args (an optional
   language override; `install.cmd` passes none, so it auto-detects).
2. `EnablePrivilege()` — enable `SeSystemEnvironmentPrivilege`
   (`OpenProcessToken` → `LookupPrivilegeValueA` → `AdjustTokenPrivileges`), required
   to write UEFI vars from user mode.
3. `SetOsLangVar()`:
   - `GetUserDefaultUILanguage()` returns a LANGID.
   - primary-language byte `== 4` (Chinese) → value `0`; otherwise → value `1`.
   - `WriteEfiVariable("OsLanguageType", &value, 4)`.
   - reads the variable back to verify (`Variable 'OsLanguageType' now value is %d`).
4. Exit; on failure prints `[ERROR]: Failed to set language type variable !`.

## 4. Key functions (disassembly)

- `GetOsLangType(int*)` — derives 0/1 from `GetUserDefaultUILanguage`.
- `SetOsLangVar()` — read/derive value, write variable, verify.
- `ReadEfiVariable(std::string const&, void*, unsigned long)` /
  `WriteEfiVariable(...)` — thin wrappers over
  `GetFirmwareEnvironmentVariableA` / `SetFirmwareEnvironmentVariableA`.