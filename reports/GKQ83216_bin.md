# GKQ83216.bin — Firmware Capsule Contents

## 1. Summary

`GKQ83216.bin` (renamed `GKQ83.bin` by `install.cmd`) is a **signed UEFI FMP capsule**
containing the **complete firmware stack** of the **Huawei MateBook E Go**
(Snapdragon 8cx Gen 3 / SC8280XP, Qualcomm codename **Makena**, Huawei board
**"Gaokun"**). It is *not* a `.efi` executable — it
is a capsule wrapping a Firmware Volume that wraps 7 firmware images, the largest of
which decompresses to the 16 MB UEFI DXE firmware (177 modules).

| Attribute | Value |
|-----------|-------|
| Size | 8,921,998 bytes |
| SHA-256 | `9a6bf53ecb755a7d6a1ee52e35b13d885fe454bfb76ded77917daa88338db9d7` |
| Type | signed UEFI FMP capsule (UEFI `UpdateCapsule` payload) |

## 2. Capsule header (decoded)

```
offset 0x00  EFI_CAPSULE_HEADER
  CapsuleGuid      = {6DCBD5ED-E82D-4C44-BDA1-7194199AD92A}   = EFI FMP protocol GUID
  HeaderSize       = 0x20
  Flags            = 0x00050000  (PERSIST_ACROSS_RESET | POPULATE_SYSTEM_TABLE)
  CapsuleImageSize = 0x0088238E  (whole file)

offset 0x20  EFI_FIRMWARE_MANAGEMENT_CAPSULE_HEADER
  Version=1, EmbeddedDriverCount=0, PayloadItemCount=1, ItemOffsetList[0]=0x10

offset 0x30  EFI_FIRMWARE_MANAGEMENT_CAPSULE_IMAGE_HEADER
  Version=2
  UpdateImageTypeId   = {82315653-FE98-4014-82CF-EF099FA9357C}   = install.cmd flash_guid
  UpdateImageIndex    = 1
  UpdateImageSize     ≈ 8.74 MB
  UpdateVendorCodeSize = 0x2B820 (178 KB)
```

## 3. Signature

The image is **authenticated** (`EFI_FIRMWARE_IMAGE_AUTHENTICATION` at `0x58`):

```
MonotonicCount = 2
WIN_CERTIFICATE_UEFI_GUID:
  CertType = {4AAFD29D-68DF-49EE-8AA9-347D375665A7}   = EFI_CERT_TYPE_PKCS7_GUID
  CertData = DER/PKCS#7 structure (830 bytes)
```

This matches Qualcomm's documented behavior: "firmware update packages from release
1130 onwards are signed… the payload is authenticated against the Platform Key."

## 4. Payload: Firmware Volume with 7 images

The signed payload is a UEFI Firmware Volume (`_FVH`, FileSystemGuid
`{8C8CE578-8A3D-4F1C-9935-896185C32DD3}`, ~8.74 MB) containing **7 raw FFS blobs**:

| # | Size | Arch | Identification |
|---|------|------|----------------|
| 1 | 7,513,176 | AArch64 ELF | **XBL + UEFI** (main bootloader/firmware). Build path `Build_Gen3_XBL_…/MakenaWP/…/XBLCore/…/Sec.dll`. Contains a gzip'd 16 MB DXE FV (§5). |
| 2 | 126,952 | AArch64 ELF | small secure boot stage (embeds `Makena_LCP.bin`) |
| 3 | 210,264 | ARM32 ELF | **AOP** firmware (Always-On Processor; `AOP DDR Log`, `aop_adsp/cdsp/mpss/slpi`) |
| 4 | 58,876 | AArch64 ELF | **TrustZone/QSEE + hypervisor** (`/data/misc/qsee/`, `widevine_oemcrypto`, `hyp_config_oem`, `tz/pmic`, RPMB key-provision flags) |
| 5 | 786,432 | FAT12 image | **boot-config partition**: `BOOTMGR`, `ACPI.ELF`, `UEFI_CFGTXT`, `WPSettings.dat`, Huawei verifyboot certs (issuer `Huawei CBG`, issued 2022-07-14) |
| 6 | 39,472 | Xtensa ELF | **DDR firmware** (`DDR_FW version : 265.0.75`) |
| 7 | 7,432 | data | small config/key blob |

## 5. Blob 1 → gzip → 16 MB DXE Firmware Volume (the actual BIOS)

Blob 1 (the XBL ELF) contains a gzip stream that decompresses to a 16 MB FV
(FileSystemGuid `{8C8CE578-…}`, 177 FFS modules). This is the real UEFI BIOS.

### Flash/capsule machinery (how the update is applied)
- `DxeCore` — DXE core
- `CapsuleRuntimeDxe` — capsule runtime services
- **`FmpDxe`** (352 KB) — Firmware Management Protocol driver; applies the capsule
- **`SpiNorDxe`** — SPI-NOR flash hardware driver
- `EsrtDxe` — EFI System Resource Table

### Platform / SoC (Qualcomm)
`EnvDxe`, `RscRtDxe`, `DALSys`, `DALTLMM`, `ChipInfo`, `HWIODxeDriver`, `ClockDxe`,
`ICBDxe`, `SPMI`, `SmemDxe`, `RpmhDxe`, `NpaDxe`, `GlinkDxe`, `IPCCDxe`, `CPRDxe`,
`GpiDxe`, `SdccDxe`, `UFSDxe`, `TsensDxe`, `DDRInfoDxe`, `PmicDxe`, `PmicGlinkDxe`,
`PILDxe`/`PILProxyDxe` (peripheral image loading), `TzDxe`/`ScmDxe` (secure world),
`HALIOMMU`, `HALIOMMUv3`, `VcsDxe`, `ULogDxe`, `ShmBridgeDxe`, `CmdDbDxe`,
`FirmwarePerformanceDxe`

### Security
`SecurityDxe`, `VariableDxe`, `SystemPasswordDxe`, `TpmDxe`, `TrEEDxe`, `SecRSADxe`,
`ASN1X509Dxe`, `SPSSDxe`, `MeasureBootDxe`, `HwUniformPolicyDxeDriver`, `MorPpiDxe`,
`PwrUtilsDxe`, `TzDxe`

### Storage / I/O
`NvmExpressDxe`, `PartitionDxe`, `DiskIoDxe`, `Fat`, `RawFileSystem`, `RawFsSimpleFs`,
`FvSimpleFileSystem`, `FvDxe`, `OpalPasswordDxe`, `SpiNorDxe`, `SPI`, `SdccDxe`,
`UFSDxe`, `XhciDxe`/`XhciPciEmulation`/`UsbBusDxe`/`UsbMassStorageDxe`/`UsbMsdDxe`

### Display / UI
`DisplayDxe`, `GraphicsConsoleDxe`, `BootGraphicsResourceTableDxe`, `RotateScreen`,
`SetupBrowser`, `DisplayEngine`, `SetupMouse`, `UnicodeFontDxe`, `ChineseDxe`,
`EnglishDxe`, `BootManagerMenuApp`, `ByoUiApp`, `QcomChargerApp`
- Panel configs: `Panel_sharp_4k_dsc_vid.xml`, `Panel_sharp_1080p_edp.xml`,
  `Panel_boe_hx83121_vid.xml`, `Panel_csot_hx83121_vid.xml`, `Panel_Generic_edp.xml`,
  `Panel_external_dp.xml`
- Bitmaps: `logo2.bmp`, `TooHot.bmp`, `LowBattery.bmp`, `skey.bmp`,
  `UpdateFwMsg_cn.bmp` / `UpdateFwMsg_en.bmp` / `UpdateFwAlarmMsg.bmp` /
  `UpdateFwHwLogo.bmp`  ← the in-UEFI "firmware updating, don't power off" UI

### Input
`UsbKbDxe`, `UsbMouseDxe`, `I2CKeyboard`, `TouchPanelInit`, `I2cTouchPanel`,
`SoftKeyBoard`, `ButtonsDxe`

### Networking / boot
`SnpDxe`, `DpcDxe`, `ArpDxe`, `Dhcp4Dxe`, `Ip4Dxe`, `MnpDxe`, `VlanConfigDxe`,
`Mtftp4Dxe`, `TcpDxe`, `Udp4Dxe`, `UefiPxeBcDxe` (PXE), `Ax88772b` (USB ethernet),
`WwanDxe` (cellular), `WlanDxe` (Wi-Fi)

### Firmware tables
`AcpiTableDxe`, `AcpiPlatform`, `SSDTDxe`, `WinAcpiUpdate`, `SmbiosDxe`,
`SmBiosTableDxe`, `BootGraphicsResourceTableDxe`

### Recovery / service
`RecoveryDxe`, `OsRecoveryServiceDxe`, `HwBcdOneKey`, `QcomChargerDxeWp`,
`ChargerExDxe`, `UsbPwrCtrlDxe`, `EnterpriseMgtDxe`, `HwOpenWdtDxe`, `QcomWDogDxe`,
`WatchdogTimer`

### Config / freeform
`BDS_Menu.cfg`, `SecParti.cfg`, `uefipil.cfg`, `QcomChargerCfg.cfg`

## 6. Bottom line

One capsule updates **everything**: XBL/UEFI (7.5 MB), the 16 MB DXE firmware
(177 modules), TrustZone/QSEE, AOP, DDR firmware, and a FAT12 boot-config partition.
The update is applied by the firmware's own `CapsuleRuntimeDxe`/`FmpDxe`/`SpiNorDxe`
when the capsule is consumed from `ESP:\EFI\UpdateCapsule\` at boot.