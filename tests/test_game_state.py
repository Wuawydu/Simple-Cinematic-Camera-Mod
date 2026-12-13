import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class GameStateImportTests(unittest.TestCase):
    def test_game_state_imports_the_capture_module_it_uses(self):
        import game_state
        self.assertTrue(hasattr(game_state, "capture"), "game_state uses capture.POINTERS but never imports capture")
        self.assertIn("director", game_state.capture.POINTERS)


if __name__ == "__main__":
    unittest.main()
