"""Build-specific, read-only cinematic node inspection shared by the backend."""
import struct

import capture

def active_node(reader):
    manager = reader.pointer(reader.base+capture.POINTERS["director"])
    m = reader.read(manager,0x400)
    if not m or not m[0x3F6]&1:
        return None
    request = struct.unpack_from("<Q",m,0x298)[0]
    controller = reader.pointer(request+0x18)
    c = reader.read(controller,0xF8)
    if not c or struct.unpack_from("<Q",c)[0] != reader.base+0x65B03D0:
        return None
    count = struct.unpack_from("<I",c,0x44)[0]
    index = struct.unpack_from("<i",c,0xD0)[0]
    node = struct.unpack_from("<Q",c,0xE8)[0]
    if not node:
        if c[0xF0]&1:
            node = struct.unpack_from("<Q",c,0xE0)[0]
        elif 0<=index<count<=64:
            node = reader.pointer(struct.unpack_from("<Q",c,0x48)[0]+index*8)
    n = reader.read(node,0x38)
    if not n or struct.unpack_from("<Q",n)[0]-reader.base not in (0x65B08E0,0x65B0CC0):
        return None
    camera = struct.unpack_from("<Q",n,0x18)[0]
    if not camera or camera != struct.unpack_from("<Q",m,0x230)[0]:
        return None
    cam = reader.read(camera,0x100)
    if not cam:
        return None
    vtable = struct.unpack_from("<Q",cam)[0]-reader.base
    if vtable not in (0x65AE550,0x65AF050,0x65AE8F0,0x65AE420):
        return None
    return {"node":node,"controller":controller,"camera":camera,"vtable_rva":vtable,
        "timer_enabled":n[0x30],"started":n[0x20:0x24].hex(),
        "deadline":struct.unpack_from("<I",n,0x24)[0],"camera_raw":cam.hex()}
