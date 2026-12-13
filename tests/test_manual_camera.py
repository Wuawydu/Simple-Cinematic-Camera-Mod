from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import manual_camera as manual


class Memory:
    base=0x140000000
    node=0x200000000
    controller=0x300000000
    camera=0x400000000
    def __init__(self):
        self.raw=bytearray(0x38)
        self.writes=[]
        struct.pack_into("<Q",self.raw,0,self.base+0x65B08E0)
        self.new_lifetime(100,1000)

    def new_lifetime(self,started,deadline):
        struct.pack_into("<Q",self.raw,0x18,self.camera)
        struct.pack_into("<II",self.raw,0x20,started,deadline)
        self.raw[0x30]=1

    def read(self,address,size):
        offset=address-self.node
        return bytes(self.raw[offset:offset+size]) if 0<=offset and offset+size<=len(self.raw) else None

    def write(self,address,data,expected):
        if self.read(address,len(data))!=expected:
            return False
        offset=address-self.node
        self.raw[offset:offset+len(data)]=data
        self.writes.append((offset,bytes(data)))
        return True

    def state(self):
        return {"node":self.node,"controller":self.controller,"camera":self.camera,
            "vtable_rva":0x65AF050,"started":self.raw[0x20:0x24].hex(),
            "deadline":struct.unpack_from("<I",self.raw,0x24)[0],"timer_enabled":self.raw[0x30]}


class ManualTests(unittest.TestCase):
    def test_stop_request_works_before_the_game_starts(self):
        class WaitingReader:
            calls=0
            def connect(self):
                self.calls+=1
                return False
        with tempfile.TemporaryDirectory() as folder:
            stop=Path(folder)/"manual-stop.request"
            reader=WaitingReader()
            with patch.object(manual.time,"sleep",lambda _:stop.touch()):
                self.assertFalse(manual.wait_for_game(reader,stop))
            self.assertEqual(reader.calls,1)

    def test_inherited_sequence_node_uses_same_checked_timer_layout(self):
        mem=Memory()
        struct.pack_into("<Q",mem.raw,0,mem.base+0x65B0CC0)
        before=bytes(mem.raw)
        lease=manual.TimerLease(mem,mem,mem.state())
        self.assertTrue(lease.hold())
        self.assertTrue(lease.restore())
        self.assertEqual(bytes(mem.raw),before)

    def test_hold_and_release_only_touch_instance_timer(self):
        mem=Memory();before=bytes(mem.raw)
        lease=manual.TimerLease(mem,mem,mem.state())
        self.assertTrue(lease.hold())
        self.assertEqual(mem.raw[0x30],0)
        self.assertTrue(lease.restore())
        self.assertEqual(bytes(mem.raw),before)
        self.assertTrue(all(offset==0x30 for offset,_ in mem.writes))

    def test_advance_restores_original_deadline_before_timer(self):
        mem=Memory();before=bytes(mem.raw)
        lease=manual.TimerLease(mem,mem,mem.state())
        self.assertTrue(lease.hold())
        self.assertTrue(lease.advance())
        self.assertEqual(struct.unpack_from("<I",mem.raw,0x24)[0],0)
        self.assertEqual(mem.raw[0x30],1)
        self.assertTrue(lease.restore())
        self.assertEqual(bytes(mem.raw),before)

    def test_never_restore_into_recycled_node_lifetime(self):
        mem=Memory();lease=manual.TimerLease(mem,mem,mem.state())
        lease.hold();mem.new_lifetime(200,2000)
        count=len(mem.writes)
        self.assertFalse(lease.restore())
        self.assertEqual(len(mem.writes),count)
        self.assertEqual(struct.unpack_from("<I",mem.raw,0x24)[0],2000)

    def test_foreign_flag_change_is_not_clobbered(self):
        mem=Memory();lease=manual.TimerLease(mem,mem,mem.state())
        lease.hold();mem.raw[0x30]=2
        self.assertFalse(lease.restore())
        self.assertEqual(mem.raw[0x30],2)

    def test_disabled_backend_makes_no_writes(self):
        mem=Memory();controller=manual.ManualController(mem,mem,lambda _:None)
        with patch.object(manual,"active_node",lambda _:mem.state()):
            controller.tick(0);controller.next(1)
        self.assertFalse(mem.writes)

    def test_next_then_new_camera_lifetime_is_held_without_old_state_restore(self):
        mem=Memory();controller=manual.ManualController(mem,mem,lambda _:None)
        with patch.object(manual,"active_node",lambda _:mem.state()):
            controller.enable(True);controller.tick(0)
            self.assertEqual(mem.raw[0x30],0)
            controller.next(1)
            self.assertEqual(mem.raw[0x30],1)
            mem.new_lifetime(200,2000)
            controller.tick(1.2)
            self.assertFalse(controller.pending)
            self.assertEqual(mem.raw[0x30],0)
            controller.release()
            self.assertEqual(mem.raw[0x30],1)
            self.assertEqual(struct.unpack_from("<I",mem.raw,0x24)[0],2000)

    def test_next_timeout_releases_restores_and_reacquires_fresh_state(self):
        mem=Memory();controller=manual.ManualController(mem,mem,lambda _:None)
        with patch.object(manual,"active_node",lambda _:mem.state()):
            controller.enable(True);controller.tick(0);controller.next(1);controller.tick(5)
            self.assertFalse(controller.pending)
            self.assertEqual(mem.raw[0x30],0)
            controller.release()
            self.assertEqual(struct.unpack_from("<I",mem.raw,0x24)[0],1000)
            self.assertEqual(mem.raw[0x30],1)


if __name__=="__main__":
    unittest.main()
