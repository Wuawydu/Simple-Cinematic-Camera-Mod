import ctypes
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

SPEC = importlib.util.spec_from_file_location("capture",Path(__file__).resolve().parents[1]/"capture.py")
capture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture)


class CaptureTests(unittest.TestCase):
    def test_title_identity_rejects_other_builds_and_malformed_pe(self):
        header = bytearray(4096)
        header[:2] = b"MZ"
        struct.pack_into("<I",header,0x3c,0x80)
        header[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<H",header,0x84,0x8664)
        struct.pack_into("<I",header,0x88,capture.TIMESTAMP)
        struct.pack_into("<I",header,0xd0,capture.IMAGE_SIZE)
        self.assertTrue(capture.title_header(header))
        struct.pack_into("<I",header,0x88,0)
        self.assertFalse(capture.title_header(header))
        struct.pack_into("<I",header,0x3c,0xfffffff0)
        self.assertFalse(capture.title_header(header))
        self.assertFalse(capture.title_header(b"MZ"))

    def test_log_tail_ignores_old_sessions_buffers_lines_and_recovers_rewrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"vise.log"
            path.write_bytes(b"old start\n")
            tail = capture.LogTail(path)
            self.assertEqual(tail.read(),[])
            with path.open("ab") as stream:
                stream.write(b"new line\npartial")
            self.assertEqual(tail.read(),["new line"])
            with path.open("ab") as stream:
                stream.write(b" completed\n")
            self.assertEqual(tail.read(),["partial completed"])
            path.write_bytes(b"fresh session\n"+b"x"*200+b"\n")
            self.assertEqual(tail.read(),["fresh session","x"*200])
            path.write_bytes(b"short\n")
            self.assertEqual(tail.read(),["short"])

    def test_log_created_after_collector_starts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"new.log"
            tail = capture.LogTail(path)
            self.assertEqual(tail.read(),[])
            path.write_bytes(b"first\n")
            self.assertEqual(tail.read(),["first"])

    def test_snapshot_bounds_pointer_follows_and_handles_unreadable_managers(self):
        reader = object.__new__(capture.WinReader)
        reader.base = 0x140000000
        addresses = {"director":0x200000000,"alternate":0x300000000}
        reader.pointer = lambda address: next((value for name,value in addresses.items()
            if address == reader.base+capture.POINTERS[name]),0)
        raw = bytearray(0x400)
        for offset in range(0,0x100,8):
            struct.pack_into("<Q",raw,offset,0x400000000+offset*256)
        reads = []
        def read(address,size):
            reads.append((address,size))
            if address == addresses["director"]:
                return bytes(raw)
            if 0x400000000 <= address < 0x500000000:
                return b"x"*size
            return None
        reader.read = read
        result = reader.snapshot()
        self.assertTrue(result["available"])
        self.assertEqual(len(result["managers"]["director"]["children"]),8)
        self.assertIsNone(result["managers"]["alternate"]["raw"])
        self.assertLessEqual(len(reads),10)
        reader.read = lambda address,size: None
        self.assertFalse(reader.snapshot()["available"])

    @unittest.skipUnless(capture.sys.platform == "win32","Windows only")
    def test_windows_ffi_can_enumerate_without_matching_unrelated_processes(self):
        reader = capture.WinReader(Path(tempfile.gettempdir())/"sccm-nonexistent-test-process.exe")
        try:
            self.assertFalse(reader.connect())
            self.assertIsNone(reader.handle)
        finally:
            reader.close()


if __name__ == "__main__":
    unittest.main()
