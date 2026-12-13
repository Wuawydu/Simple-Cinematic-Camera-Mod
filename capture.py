"""Read-only camera-state capture for the explicitly selected Vodka lab.

No injection, WriteProcessMemory, code patches, or game launches. VISE log
commands drive capture, including commands issued from the probe's menu.
Only Python's standard library is needed on the user's Windows machine.
"""
from __future__ import annotations

import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
from settings import resolve
from product import NAME

ROOT = Path(__file__).resolve().parent
_PATHS = resolve(ROOT)
DEFAULT_LAB = _PATHS["runner_directory"]
RUNNER_EXE = _PATHS["runner_executable"]
TITLE = _PATHS["title_executable"]
TITLE_SHA256 = "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993"
IMAGE_SIZE, TIMESTAMP = 184995840, 0x6AF783D4
POINTERS = {"director": 0x98C1478, "alternate": 0x98C1470, "interface": 0x99FD478}
PROLOGUES = {0x4E761D0: bytes.fromhex("488b05a1b2a404c3"),
             0x4E74830: bytes.fromhex("488b0539cca404c3")}


def utc():
    return datetime.now(timezone.utc).isoformat()


def title_header(data):
    if len(data) < 64 or data[:2] != b"MZ":
        return False
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    return (pe + 84 <= len(data) and data[pe:pe+4] == b"PE\0\0"
            and struct.unpack_from("<H", data, pe+4)[0] == 0x8664
            and struct.unpack_from("<I", data, pe+8)[0] == TIMESTAMP
            and struct.unpack_from("<I", data, pe+80)[0] == IMAGE_SIZE)


class LogTail:
    """Follow only new lines; tolerate a log being truncated at game startup."""
    def __init__(self, path):
        self.path = path
        self.offset = path.stat().st_size if path.exists() else 0
        self.identity = None
        self.pending = b""
        self.anchor = b""

    def read(self):
        try:
            with self.path.open("rb") as stream:
                stat = self.path.stat()
                identity = (stat.st_dev, stat.st_ino)
                replaced = self.identity is not None and identity != self.identity
                self.identity = identity
                rewritten = False
                if self.offset and self.anchor and stat.st_size >= self.offset:
                    stream.seek(self.offset-len(self.anchor))
                    rewritten = stream.read(len(self.anchor)) != self.anchor
                if replaced or rewritten or stat.st_size < self.offset:
                    self.offset, self.pending = 0, b""
                stream.seek(self.offset)
                data = stream.read(1024*1024)
                self.offset = stream.tell()
                stream.seek(max(0, self.offset-64))
                self.anchor = stream.read(self.offset-stream.tell())
        except FileNotFoundError:
            return []
        chunks = (self.pending+data).split(b"\n")
        self.pending = chunks.pop()
        return [line.decode("utf-8", errors="replace").rstrip("\r") for line in chunks]


class WinReader:
    def __init__(self, exe):
        if sys.platform != "win32" or C.sizeof(C.c_void_p) != 8:
            raise RuntimeError("64-bit Python for Windows is required")
        self.exe = str(exe.resolve()).casefold()
        self.k = C.WinDLL("kernel32", use_last_error=True)
        self.p = C.WinDLL("psapi", use_last_error=True)
        self.k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        self.k.OpenProcess.restype = W.HANDLE
        self.k.CloseHandle.argtypes = [W.HANDLE]
        self.k.ReadProcessMemory.argtypes = [W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
        self.k.QueryFullProcessImageNameW.argtypes = [W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
        self.p.EnumProcesses.argtypes = [C.POINTER(W.DWORD),W.DWORD,C.POINTER(W.DWORD)]
        self.p.EnumProcessModulesEx.argtypes = [W.HANDLE,C.POINTER(W.HMODULE),W.DWORD,C.POINTER(W.DWORD),W.DWORD]
        self.handle, self.pid, self.base = None, None, None

    def close(self):
        if self.handle:
            self.k.CloseHandle(self.handle)
        self.handle, self.pid, self.base = None, None, None

    def read(self, address, size):
        if not self.handle or not 0x10000 <= address < 0x800000000000:
            return None
        data, got = C.create_string_buffer(size), C.c_size_t()
        if not self.k.ReadProcessMemory(self.handle, address, data, size, C.byref(got)) or got.value != size:
            return None
        return data.raw

    def pointer(self, address):
        value = self.read(address, 8)
        return struct.unpack("<Q", value)[0] if value else 0

    def connect(self):
        self.close()
        pids, needed = (W.DWORD*16384)(), W.DWORD()
        if not self.p.EnumProcesses(pids,C.sizeof(pids),C.byref(needed)):
            raise C.WinError(C.get_last_error())
        matches = []
        for pid in pids[:needed.value//C.sizeof(W.DWORD)]:
            # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, never write rights.
            handle = self.k.OpenProcess(0x0400 | 0x0010,False,pid)
            if not handle:
                continue
            path, count = C.create_unicode_buffer(32768), W.DWORD(32768)
            if self.k.QueryFullProcessImageNameW(handle,0,path,C.byref(count)) and path.value.casefold() == self.exe:
                matches.append((pid,handle))
            else:
                self.k.CloseHandle(handle)
        if len(matches) != 1:
            for _, handle in matches:
                self.k.CloseHandle(handle)
            if len(matches) > 1:
                raise RuntimeError("Multiple instances of this Lab: keep only one game running")
            return False
        self.pid,self.handle = matches[0]
        modules, needed = (W.HMODULE*4096)(), W.DWORD()
        if not self.p.EnumProcessModulesEx(self.handle,modules,C.sizeof(modules),C.byref(needed),3):
            self.close()
            return False
        for base in modules[:min(len(modules),needed.value//C.sizeof(W.HMODULE))]:
            header = self.read(base,4096)
            if header and title_header(header):
                if all(self.read(base+rva,len(code)) == code for rva,code in PROLOGUES.items()):
                    self.base = base
                    return True
                self.close()
                raise RuntimeError("Camera code differs from the analyzed build: capture refused")
        self.close()
        return False

    def snapshot(self):
        if not self.base:
            return {"available":False}
        interface = self.pointer(self.base+POINTERS["interface"])
        result = {"available":True,"interface":hex(interface),"managers":{}}
        for name in ("director","alternate"):
            pointer = self.pointer(self.base+POINTERS[name])
            raw = self.read(pointer,0x400)
            manager = {"address":hex(pointer),"raw":raw.hex() if raw else None,"children":[]}
            if raw:
                manager["flags_raw"] = raw[0x3F0:0x400].hex() if name == "director" else raw[0x310:0x320].hex()
                seen = set()
                # Bounded first-level heap snapshots. Offsets/meanings are UNKNOWN.
                for offset in range(0,0x3F0,8):
                    child = struct.unpack_from("<Q",raw,offset)[0]
                    if child in seen or child%8 or child < 0x10000 or child >= 0x800000000000:
                        continue
                    if self.base <= child < self.base+IMAGE_SIZE:
                        continue
                    seen.add(child)
                    block = self.read(child,256)
                    if block:
                        manager["children"].append({"offset":offset,"address":hex(child),"raw":block.hex()})
                    if len(manager["children"]) >= 8:
                        break
            result["managers"][name] = manager
        if not any(m["raw"] for m in result["managers"].values()):
            result["available"] = False
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab",type=Path,default=DEFAULT_LAB)
    parser.add_argument("--once",action="store_true",help="Exit after the first completed capture")
    args = parser.parse_args()
    if not (args.lab/"vodka.exe").is_file():
        parser.error("vodka.exe was not found in the selected Lab")
    actual_hash = None
    if TITLE.is_file():
        with TITLE.open("rb") as title_file:
            actual_hash = hashlib.file_digest(title_file,"sha256").hexdigest()
    if actual_hash != TITLE_SHA256:
        parser.error("The game file does not match the analyzed build")
    tail = LogTail(args.lab/"vise.log")
    reader = WinReader(args.lab/"vodka.exe")
    stream, started, count, retry = None, 0.0, 0, 0.0
    print(NAME+" - READ-ONLY capture collector",flush=True)
    print("Launch the game normally. Ctrl+Alt+End = record. Ctrl+Alt+NumPad0 = marker.",flush=True)
    print("Ctrl+Alt+End stops recording. Ctrl+C closes this collector.",flush=True)

    def emit(kind, **fields):
        if stream:
            stream.write(json.dumps({"type":kind,"utc":utc(),"t":round(time.perf_counter()-started,6),**fields},separators=(",",":"))+"\n")

    def finish(reason):
        nonlocal stream
        if stream:
            emit("stop",reason=reason,samples=count)
            stream.close()
            stream = None
            print("Capture saved.",flush=True)
        reader.close()

    try:
        while True:
            for line in tail.read():
                if "[VI-Cam] " not in line:
                    continue
                command = line.split("[VI-Cam] ",1)[1]
                if command.startswith("start "):
                    finish("new capture")
                    folder = ROOT/"captures"
                    folder.mkdir(exist_ok=True)
                    path = folder/(datetime.now(timezone.utc).strftime("camera-%Y%m%d-%H%M%S-%f")+".jsonl")
                    stream = path.open("x",encoding="utf-8",buffering=1)
                    started, count, retry = time.perf_counter(), 0, 0.0
                    emit("session",schema=1,build="1.0.2.1",title_sha256=TITLE_SHA256,lab=str(args.lab.resolve()),read_only=True)
                    print("REC : "+str(path),flush=True)
                emit("vise",line=command)
                if command.startswith("marker "):
                    print(command,flush=True)
                if command.startswith("stop "):
                    finish("vise")
                    if args.once:
                        return
            now = time.perf_counter()
            if stream:
                if now-started >= 305:
                    finish("five-minute limit")
                    if args.once:
                        return
                else:
                    if not reader.base and now >= retry:
                        retry = now+2
                        if reader.connect():
                            emit("process",pid=reader.pid,base=hex(reader.base))
                            print("Camera managers accessible (PID %d)."%reader.pid,flush=True)
                        else:
                            emit("unavailable",reason="game process or title module not found")
                    if reader.base:
                        snapshot = reader.snapshot()
                        count += 1
                        emit("memory",n=count,**snapshot)
                        if not snapshot["available"]:
                            reader.close()
            time.sleep(0.05)
    except KeyboardInterrupt:
        finish("Ctrl+C")
    finally:
        finish("shutdown")


if __name__ == "__main__":
    main()
