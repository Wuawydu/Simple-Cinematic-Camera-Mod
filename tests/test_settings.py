import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from settings import resolve


class PortableSettingsTests(unittest.TestCase):
    def test_extract_inside_runner_autodetects_launcher_game_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            runner=Path(folder)/"Runner With Spaces";runner.mkdir()
            mod=runner/"Simple-Cinematic-Camera-Mod";mod.mkdir()
            game=Path(folder)/"Game With Spaces";game.mkdir()
            (runner/"vodka.exe").touch();(runner/"vise_core.dll").touch()
            (game/"game_scarlett_master.exe").touch()
            (runner/"launcher-config.json").write_text(json.dumps({"paths":{"gameDir":str(game)}}))
            result=resolve(mod)
            self.assertEqual(result["runner_directory"],runner.resolve())
            self.assertEqual(result["title_executable"],(game/"game_scarlett_master.exe").resolve())

    def test_relative_configuration_is_relative_to_mod_not_working_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            mod=Path(folder)/"Mod";mod.mkdir()
            values={"runner_directory":"../Runner","title_executable":"../Game/game_scarlett_master.exe"}
            result=resolve(mod,values)
            self.assertEqual(result["runner_executable"],(Path(folder)/"Runner/vodka.exe").resolve())
            self.assertEqual(result["title_executable"],(Path(folder)/"Game/game_scarlett_master.exe").resolve())

    def test_local_configuration_is_explicit_and_example_is_not_used_as_personal_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            mod=Path(folder)
            (mod/"config.json").write_text(json.dumps({"runner_directory":"Custom","title_executable":"Title.exe"}))
            result=resolve(mod)
            self.assertEqual(result["runner_directory"],(mod/"Custom").resolve())
            self.assertEqual(result["title_executable"],(mod/"Title.exe").resolve())

    def test_runner_field_is_a_filename_not_a_shell_command(self):
        with self.assertRaises(ValueError):
            resolve(Path.cwd(),{"runner_executable":"python -c unexpected"})


if __name__=="__main__":
    unittest.main()
