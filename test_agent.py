import os
import unittest
from agent import process_all, query_frames, get_alerts, answer_question, summarize_video

TEST_DB = "test_drone_index.db"

class TestDroneAgent(unittest.TestCase):
    def setUp(self):
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)
        self.logs, self.alerts = process_all(TEST_DB)

    def tearDown(self):
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)

    def test_truck_logged_correctly(self):
        rows = query_frames(TEST_DB, obj="truck")
        self.assertTrue(any("Ford F150" in (r["objects"] or "") for r in rows))
        self.assertTrue(any(r["timestamp"] == "12:00" for r in rows))

    def test_alert_raised_at_midnight_loitering(self):
        alerts = get_alerts(TEST_DB)
        msgs = " ".join(a["alert_message"] for a in alerts)
        self.assertIn("00:01", msgs)
        self.assertIn("loitering", msgs.lower())

    def test_unknown_person_alert(self):
        alerts = get_alerts(TEST_DB)
        msgs = " ".join(a["alert_message"] for a in alerts).lower()
        self.assertIn("unknown person", msgs)

    def test_frame_index_query_by_time(self):
        rows = query_frames(TEST_DB, time="12:00")
        self.assertEqual(len(rows), 1)
        self.assertIn("F150", rows[0]["objects"])

    def test_summary_and_question(self):
        summary = summarize_video(TEST_DB)
        self.assertIn("frames", summary.lower())
        ans = answer_question("What objects were in the video?", TEST_DB)
        self.assertIn("Objects seen", ans)

if __name__ == "__main__":
    unittest.main()
