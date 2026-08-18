#!/usr/bin/env python3
"""Parse a UEFI Firmware Volume (FV) and list its FFS files/sections."""
import struct, sys

FILE = sys.argv[1] if len(sys.argv) > 1 else "GKQ83216.bin"
FV_BASE = int(sys.argv[2], 0) if len(sys.argv) > 2 else None

data = open(FILE, "rb").read()

def guid(b):
    d1, d2, d3 = struct.unpack_from("<IHH", b, 0)
    d4 = b[8:16].hex()
    return "%08X-%04X-%04X-%s-%s" % (d1, d2, d3, d4[:4], d4[4:])

# ---- locate FV header (search for _FVH) ----
if FV_BASE is None:
    FV_BASE = data.find(b"_FVH")
    if FV_BASE < 0:
        sys.exit("no _FVH found")
    FV_BASE -= 0x28  # Signature is at offset 0x28 of FV header

sig = data[FV_BASE+0x28:FV_BASE+0x2C]
assert sig == b"_FVH", "bad signature"
fvlen = struct.unpack_from("<Q", data, FV_BASE+0x20)[0]
hdrlen = struct.unpack_from("<H", data, FV_BASE+0x30)[0]
fsguid = guid(data[FV_BASE+0x10:FV_BASE+0x20])
rev = data[FV_BASE+0x37]

print("FV base      : 0x%X" % FV_BASE)
print("FileSystemGUID: %s" % fsguid)
print("FvLength     : 0x%X (%d)" % (fvlen, fvlen))
print("HeaderLength : 0x%X" % hdrlen)
print("Revision     : %d" % rev)
print()

SEC_TYPES = {
    0x01:"COMPRESSION",0x02:"GUID_DEFINED",0x03:"DISPOSABLE",0x10:"PE32",
    0x11:"PIC",0x12:"TE",0x13:"DXE_DEPEX",0x14:"VERSION",0x15:"USER_INTERFACE",
    0x16:"COMPAT16",0x17:"FV_IMAGE",0x18:"FREEFORM_GUID",0x19:"RAW",
    0x1B:"PEI_DEPEX",0x1C:"SMM_DEPEX",
}
FFS_TYPES = {
    0x01:"RAW",0x02:"FREEFORM",0x03:"SECURITY_CORE",0x04:"PEI_CORE",0x05:"DXE_CORE",
    0x06:"PEIM",0x07:"DRIVER",0x08:"COMBINED_PEIM_DRIVER",0x09:"APPLICATION",
    0x0A:"SMM",0x0B:"FV_IMAGE",0x0C:"COMBINED_SMM_DXE",0x0D:"SMM_CORE",
    0xE0:"OEM",0xEA:"OEM",0xEF:"OEM",
}

def parse_sections(blob, depth=0):
    off = 0
    out = []
    while off + 4 <= len(blob):
        sz = blob[off] | (blob[off+1]<<8) | (blob[off+2]<<16)
        t = blob[off+3]
        if sz < 4 or off + sz > len(blob):
            break
        sec = blob[off:off+sz]
        name = SEC_TYPES.get(t, "0x%02X"%t)
        extra = ""
        if t == 0x15:  # UI name (UTF-16)
            s = sec[4:]
            try:
                u = s.decode("utf-16-le").rstrip("\x00")
                extra = '"%s"' % u
            except Exception:
                pass
        elif t == 0x01:  # compression
            extra = " (compressed)"
        out.append((t, name, sz, extra))
        off += (sz + 7) & ~7  # sections are 8-byte aligned? actually 4
    return out

off = FV_BASE + hdrlen
end = FV_BASE + fvlen
idx = 0
while off + 24 <= end:
    hdr = data[off:off+24]
    # check for all-0xff or all-0x00 padding (free space)
    if hdr[0] in (0xFF, 0x00) and len(set(hdr)) == 1:
        # free space until next non-padding
        nxt = off
        while nxt < end and data[nxt] == hdr[0]:
            nxt += 1
        print("[free space 0x%X..0x%X (%d bytes, 0x%02X)]" % (off, nxt, nxt-off, hdr[0]))
        off = nxt
        continue
    name = guid(hdr[0:16])
    ftype = hdr[18]
    size = hdr[20] | (hdr[21]<<8) | (hdr[22]<<16)
    state = hdr[23]
    if size < 24 or off + size > end:
        print("[bad file header @0x%X size=0x%X]" % (off, size))
        break
    idx += 1
    tname = FFS_TYPES.get(ftype, "0x%02X"%ftype)
    print("[%02d] 0x%X  type=%-20s state=0x%02X size=0x%X  GUID %s" % (idx, off, tname, state, size, name))
    body = data[off+24:off+size]
    # sections
    for (t, sname, ssz, extra) in parse_sections(body):
        pad = "  "
        print("%s - %-16s (0x%X)%s" % (pad, sname, ssz, extra))
    off += (size + 7) & ~7