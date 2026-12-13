import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_release import RUNTIME_FILES, build
from product import NAME, SLUG, VERSION


class ReleaseTests(unittest.TestCase):
    def test_archive_has_only_allowlisted_runtime_and_matching_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            archive=build(Path(folder))
            with zipfile.ZipFile(archive) as package:
                prefix=f"{SLUG}-v{VERSION}/"
                names={name.removeprefix(prefix) for name in package.namelist()}
                self.assertEqual(names,set(RUNTIME_FILES)|{"PACKAGE-MANIFEST.json"})
                manifest=json.loads(package.read(prefix+"PACKAGE-MANIFEST.json"))
                self.assertEqual(manifest["name"],NAME)
                for name,digest in manifest["files"].items():
                    self.assertEqual(hashlib.sha256(package.read(prefix+name)).hexdigest(),digest)
                template=package.read(prefix+"scripts/vi_cinematic.luau")
                self.assertNotIn(b'local UI_STATE = "',template)
                self.assertNotIn(b'local SESSION = "',template)
                self.assertNotIn("config.json",names)
                self.assertIsNone(package.testzip())

    def test_build_is_reproducible_across_output_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            first=build(Path(folder)/"one")
            second=build(Path(folder)/"two")
            self.assertEqual(first.read_bytes(),second.read_bytes())


if __name__=="__main__":
    unittest.main()
