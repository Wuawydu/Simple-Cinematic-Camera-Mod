"""Build-checked manual camera backend with a Vise UI and Frida selector.

Frida dispatches the engine's own camera-node lifecycle on its update thread.
Its interception is removed on shutdown. No executable file or shared camera
definition is changed; timer holds affect only the current node instance.
"""
from __future__ import annotations

import ctypes as C
import argparse
from ctypes import wintypes as W
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import struct
import sys
import time

import capture
from game_state import active_node
from product import NAME, VERSION


class SelectionAgent:
    def __init__(self,reader):
        sys.path.insert(0,str(capture.ROOT/".runtime"))
        try:import frida
        except ImportError as error:
            raise RuntimeError("Camera selector dependency missing. Run Install-Dependencies.cmd.") from error
        self.session=frida.attach(reader.pid)
        self.script=None
        self.token=secrets.randbits(32)
        try:
            manifest=json.loads((capture.ROOT/"camera-plans.json").read_text(encoding="utf-8"))
            if manifest.get("build_sha256")!=capture.TITLE_SHA256 or not 1<=len(manifest.get("plans",[]))<=64:
                raise RuntimeError("The explicit camera catalog does not match this build")
            source=("const BASE=ptr("+json.dumps(hex(reader.base))+");\nconst BRIDGE_TOKEN="+str(self.token)+";\n"+
                "const PLAN_DEFINITIONS="+json.dumps(manifest["plans"],separators=(",",":"))+";\n"+
                (capture.ROOT/"selection_agent.js").read_text(encoding="utf-8"))
            self.script=self.session.create_script(source)
            self.script.on("message",lambda message,data:print("SELECTOR "+json.dumps(message),flush=True)
                if message.get("type")=="error" or message.get("payload",{}).get("kind")=="camera-selection" else None)
            self.script.load()
            self.api=self.script.exports_sync
            self.address=self.api.bridge()
        except Exception:
            self.close()
            raise

    def close(self):
        if self.script:
            try:self.script.exports_sync.dispose()
            except Exception:pass
            try:self.script.unload()
            except Exception:pass
            self.script=None
        if self.session:
            try:self.session.detach()
            except Exception:pass
            self.session=None


def key(state):
    return tuple(state[name] for name in ("controller","node","camera","started"))


class Writer:
    def __init__(self,reader):
        self.reader=reader
        self.handle=reader.k.OpenProcess(0x0400|0x0010|0x0020|0x0008,False,reader.pid)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        path,count=C.create_unicode_buffer(32768),W.DWORD(32768)
        if not reader.k.QueryFullProcessImageNameW(self.handle,0,path,C.byref(count)) or path.value.casefold()!=reader.exe:
            self.close()
            raise RuntimeError("Process identity changed")
        self.reader.k.WriteProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]

    def write(self,address,data,expected):
        if self.reader.read(address,len(data))!=expected:
            return False
        source,done=C.create_string_buffer(data),C.c_size_t()
        if not self.reader.k.WriteProcessMemory(self.handle,address,source,len(data),C.byref(done)) or done.value!=len(data):
            return False
        return self.reader.read(address,len(data))==data

    def close(self):
        if self.handle:
            self.reader.k.CloseHandle(self.handle)
            self.handle=None


class TimerLease:
    def __init__(self,reader,writer,state):
        self.reader,self.writer,self.state=reader,writer,state.copy()
        self.last_flag=state["timer_enabled"]
        self.deadline_changed=False

    def valid(self):
        raw=self.reader.read(self.state["node"],0x38)
        return bool(raw and struct.unpack_from("<Q",raw)[0]-self.reader.base in (0x65B08E0,0x65B0CC0)
            and struct.unpack_from("<Q",raw,0x18)[0]==self.state["camera"]
            and raw[0x20:0x24].hex()==self.state["started"])

    def flag(self,value):
        if not self.valid():
            return False
        if not self.writer.write(self.state["node"]+0x30,bytes([value]),bytes([self.last_flag])):
            return False
        self.last_flag=value
        return True

    def hold(self):
        return self.flag(0)

    def advance(self):
        if not self.valid():
            return False
        original=struct.pack("<I",self.state["deadline"])
        if not self.writer.write(self.state["node"]+0x24,b"\0"*4,original):
            return False
        self.deadline_changed=True
        return self.flag(1)

    def restore(self):
        if not self.valid():
            return False
        success=True
        if self.deadline_changed:
            success=self.writer.write(self.state["node"]+0x24,struct.pack("<I",self.state["deadline"]),b"\0"*4)
        return self.flag(self.state["timer_enabled"]) and success


class ManualController:
    def __init__(self,reader,writer,log=print):
        self.reader,self.writer,self.log=reader,writer,log
        self.lease=None
        self.enabled=False
        self.pending=False
        self.requested_at=0.0
        self.request_key=None
        self.next_on=False
        self.last_state=""

    def release(self):
        if self.lease:
            self.lease.restore()
        self.lease=None
        self.pending=False
        self.request_key=None

    def enable(self,value):
        self.release()
        self.enabled=bool(value)
        self.log("MANUAL REQUEST "+str(self.enabled))

    def next(self,now):
        if not self.enabled or not self.lease or self.pending:
            return
        self.request_key=key(self.lease.state)
        if self.lease.advance():
            self.pending=True
            self.requested_at=now
            self.log("NEXT REQUEST")
        else:
            self.release()
            self.log("NEXT refused: state changed")

    def tick(self,now):
        state=active_node(self.reader)
        if not self.enabled:
            return
        if self.pending:
            if state and key(state)!=self.request_key:
                self.release()
                self.log("NEXT observed new node lifetime")
                state=active_node(self.reader)
            elif now-self.requested_at>3:
                self.release()
                self.log("NEXT timeout: no eligible replacement observed")
                state=active_node(self.reader)
            else:
                return
        if not state:
            # Context/transition: restore the old instance; never force an old camera.
            self.release()
            return
        if self.lease and state["timer_enabled"]!=self.lease.last_flag:
            self.release()
            state=active_node(self.reader)
            if not state:
                return
        if self.lease and key(self.lease.state)!=key(state):
            self.release()
        if not self.lease:
            if state["timer_enabled"] not in (0,1):
                return
            self.lease=TimerLease(self.reader,self.writer,state)
            if not self.lease.hold():
                self.release()
                return
            self.log("HELD node="+hex(state["node"])+" type="+hex(state["vtable_rva"]))


def wait_for_game(reader, stop_file):
    while not stop_file.exists():
        if reader.connect():
            return True
        time.sleep(1)
    return False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume-hold",action="store_true",help="Preserve manual hold during a live backend upgrade")
    parser.add_argument("--resume-plan",type=int,help="Reapply an exact plan during a live backend upgrade")
    args=parser.parse_args()
    if sys.version_info<(3,11) or C.sizeof(C.c_void_p)!=8:
        raise RuntimeError("64-bit Python 3.11 or newer is required")
    if not capture.RUNNER_EXE.is_file() or not (capture.DEFAULT_LAB/"vise_core.dll").is_file() or not capture.TITLE.is_file():
        raise RuntimeError("Runner, Vise or game paths are missing. Run Configure.cmd first.")
    with capture.TITLE.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=capture.TITLE_SHA256:
            raise RuntimeError("Different build: backend not armed")
    reader=capture.WinReader(capture.RUNNER_EXE)
    reader.k.CreateMutexW.argtypes=[C.c_void_p,W.BOOL,W.LPCWSTR]
    reader.k.CreateMutexW.restype=W.HANDLE
    mutex=reader.k.CreateMutexW(None,False,"Local\\VI-Cinematic-Manual-070")
    if not mutex or C.get_last_error()==183:
        if mutex: reader.k.CloseHandle(mutex)
        raise RuntimeError("A Simple Cinematic Camera Mod backend is already running")
    writer=None
    controller=None
    agent=None
    try:
        stop_file=capture.ROOT/"manual-stop.request"
        stop_file.unlink(missing_ok=True)
        print(f"{NAME} v{VERSION}: waiting for the game",flush=True)
        if not wait_for_game(reader,stop_file):
            return
        writer=Writer(reader)
        controller=ManualController(reader,writer,lambda message:print(message,flush=True))
        agent=SelectionAgent(reader)
        session=secrets.token_hex(12)
        template=(capture.ROOT/"scripts"/"vi_cinematic.luau").read_text(encoding="utf-8")
        if args.resume_hold:
            template=template.replace('local requested=type(savedControl)=="table" and savedControl.session==SESSION and savedControl.hold==true',
                'local requested=true',1)
        script=("local TITLE_BASE = "+json.dumps(hex(reader.base))+"\nlocal SESSION = "+json.dumps(session)+
            "\nlocal UI_STATE = "+json.dumps(agent.address)+"\nlocal BRIDGE_TOKEN = "+str(agent.token)+"\n"+template)
        target=capture.DEFAULT_LAB/"scripts"/"vi_cinematic.luau"
        temporary=target.with_suffix(".installing")
        temporary.write_text(script,encoding="utf-8")
        os.replace(temporary,target)
        print("UI hot-loaded. Ctrl+Alt+Home = menu; Ctrl+Alt+PgUp = hold; Ctrl+Alt+PgDn = next.",flush=True)
        controls=capture.DEFAULT_LAB/"scripts"/".data"/"vi_cinematic.json"
        previous=(-1,-1)
        next_number=0
        select_number=0
        scan_number=0
        selecting=False
        selection_started=0.0
        selection_serial=None
        if args.resume_plan is not None:
            controller.enable(True)
            agent.api.setHold(True)
            response=agent.api.select(args.resume_plan,"")
            selection_serial=response["serial"]
            selecting=True
            selection_started=time.monotonic()
        last_error=0.0
        while reader.read(reader.base,2)==b"MZ":
            if stop_file.exists():
                break
            now=time.monotonic()
            try:
                if controls.exists() and controls.stat().st_size<16384:
                    message=json.loads(controls.read_text(encoding="utf-8")).get("control",{})
                    version=(message.get("epoch",-1),message.get("seq",-1))
                    integral=lambda value: type(value) in (int,float) and math.isfinite(value) and 0<=value<2**53 and value==int(value)
                    if (message.get("session")==session and all(integral(value) for value in version)
                            and version>previous and type(message.get("hold"))==bool
                            and integral(message.get("next"))):
                        epoch_changed=version[0]!=previous[0]
                        previous=version
                        if message["hold"]!=controller.enabled:
                            controller.enable(message["hold"])
                            agent.api.setHold(message["hold"])
                        if not epoch_changed and message["hold"] and message["next"]>next_number:
                            controller.release()
                            response=agent.api.next()
                            selection_serial=response["serial"]
                            selecting=True
                            selection_started=now
                        next_number=message["next"]
                        scan_value=message.get("scan",0)
                        if integral(scan_value) and not epoch_changed and scan_value>scan_number:
                            agent.api.scan()
                        if integral(scan_value):scan_number=scan_value
                        select_value=message.get("select",0)
                        if integral(select_value) and not epoch_changed and message["hold"] and select_value>select_number:
                            index=message.get("camera",-1)
                            root=message.get("controller","")
                            if integral(index) and index<64 and type(root)==str and len(root)<=18:
                                controller.release()
                                print("SELECT REQUEST "+str(index+1),flush=True)
                                response=agent.api.select(int(index),root)
                                selection_serial=response["serial"]
                                selecting=True
                                selection_started=now
                        if integral(select_value):select_number=select_value
                if selecting:
                    result=agent.api.snapshot()["selection"]
                    if result.get("serial")==selection_serial and result["state"] in ("selected","unavailable","error"):
                        print("SELECT RESULT "+json.dumps(result),flush=True)
                        selecting=False
                    elif now-selection_started>9:
                        agent.api.cancel()
                        selecting=False
                if not selecting:controller.tick(now)
            except Exception as error:
                if now-last_error>2:
                    print("Command unavailable: "+str(error),flush=True)
                    last_error=now
            time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        if controller:
            controller.release()
        if agent:
            agent.close()
        if writer:
            writer.close()
        reader.close()
        reader.k.CloseHandle(mutex)
        print(f"{NAME} closed: timer restored where the original instance is still valid",flush=True)


if __name__ == "__main__":
    main()
