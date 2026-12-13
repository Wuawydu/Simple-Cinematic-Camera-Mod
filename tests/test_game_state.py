import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import capture
import game_state


class FakeGameReader:
    base=0x140000000
    manager,request,controller,node,camera=0x200000000,0x300000000,0x400000000,0x500000000,0x600000000

    def __init__(self,node_type=0x65B08E0):
        manager=bytearray(0x400)
        manager[0x3F6]=1
        struct.pack_into("<Q",manager,0x230,self.camera)
        struct.pack_into("<Q",manager,0x298,self.request)
        controller=bytearray(0xF8)
        struct.pack_into("<Q",controller,0,self.base+0x65B03D0)
        struct.pack_into("<I",controller,0x44,1)
        struct.pack_into("<Q",controller,0xE8,self.node)
        node=bytearray(0x38)
        struct.pack_into("<Q",node,0,self.base+node_type)
        struct.pack_into("<Q",node,0x18,self.camera)
        struct.pack_into("<II",node,0x20,1000,2000)
        node[0x30]=1
        camera=bytearray(0x100)
        struct.pack_into("<Q",camera,0,self.base+0x65AF050)
        self.memory={self.base+capture.POINTERS["director"]:struct.pack("<Q",self.manager),
            self.manager:manager,self.request+0x18:struct.pack("<Q",self.controller),
            self.controller:controller,self.node:node,self.camera:camera}

    def read(self,address,size):
        for start,data in self.memory.items():
            offset=address-start
            if 0<=offset and offset+size<=len(data):return bytes(data[offset:offset+size])
        return None

    def pointer(self,address):
        raw=self.read(address,8)
        return struct.unpack("<Q",raw)[0] if raw else 0


class GameStateTests(unittest.TestCase):
    def test_real_inspector_decodes_live_layout_instead_of_mocking_the_function(self):
        for node_type in (0x65B08E0,0x65B0CC0):
            with self.subTest(node_type=node_type):
                reader=FakeGameReader(node_type)
                state=game_state.active_node(reader)
                self.assertEqual(state["node"],reader.node)
                self.assertEqual(state["controller"],reader.controller)
                self.assertEqual(state["camera"],reader.camera)
                self.assertEqual(state["timer_enabled"],1)
                self.assertEqual(state["deadline"],2000)
                self.assertEqual(state["started"],struct.pack("<I",1000).hex())

    def test_non_cinematic_state_is_not_treated_as_an_active_shot(self):
        reader=FakeGameReader();reader.memory[reader.manager][0x3F6]=0
        self.assertIsNone(game_state.active_node(reader))

    def test_unreadable_manager_returns_none(self):
        reader=FakeGameReader();del reader.memory[reader.manager]
        self.assertIsNone(game_state.active_node(reader))

    def test_unknown_camera_layout_is_not_accepted(self):
        reader=FakeGameReader();struct.pack_into("<Q",reader.memory[reader.camera],0,reader.base+0xDEAD)
        self.assertIsNone(game_state.active_node(reader))


if __name__=="__main__":
    unittest.main()
