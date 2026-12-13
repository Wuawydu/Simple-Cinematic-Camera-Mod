import json
from pathlib import Path
import unittest

CATALOG=Path(__file__).resolve().parents[1]/"camera-plans.json"


class ExplicitPlanCatalogTests(unittest.TestCase):
    def setUp(self):
        self.plans=json.loads(CATALOG.read_text(encoding="utf-8"))["plans"]

    def test_authored_clips_are_not_random_group_rows_or_seat_duplicates(self):
        clips=[plan for plan in self.plans if plan["kind"]=="static"]
        frames=[plan for plan in self.plans if plan["kind"]=="frame"]
        self.assertEqual(len(clips),16)
        self.assertEqual(len(frames),6)
        self.assertEqual(len({plan["hash"] for plan in clips}),16)
        self.assertEqual(len({plan["id"] for plan in self.plans}),22)
        for plan in clips:
            self.assertTrue(plan["asset"].startswith("pack:/vcr_static_cam_"))
            self.assertEqual(plan["attachment"],"current-player-seat")
            self.assertNotIn("anchor",plan)
            self.assertLessEqual(len(plan["label"]),46)

    def test_front_left_and_front_right_are_separate_direct_choices(self):
        left=next(plan for plan in self.plans if plan["id"]==11)
        right=next(plan for plan in self.plans if plan["id"]==18)
        self.assertEqual(left["hash"],0xD41C5BA3)
        self.assertEqual(right["hash"],0xF8668ECB)
        self.assertNotEqual(left["asset"],right["asset"])
        self.assertEqual(left["group"],right["group"])


if __name__=="__main__":
    unittest.main()
