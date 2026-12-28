import unittest
from modules.crop_monitor.benchmark import evaluate
class BenchmarkTest(unittest.TestCase):
    def record(self):
        truth={"image_sha256":"a","evaluated_categories":["fruit","plant"],"objects":[{"category":"fruit","box":[0,0,.4,.4]},{"category":"fruit","box":[.5,.5,1,1]}]}
        report={"schema":"deltax-crop-monitor-v1","image_sha256":"a","detections":[{"category":"fruit","box":[0,0,.4,.4],"detector_score":.9},{"category":"fruit","box":[0,.5,.4,1],"detector_score":.8}]}
        return {"ground_truth":truth,"report":report}
    def test_match(self):
        m=evaluate([self.record()])["metrics"]
        self.assertEqual(m["fruit"],{"tp":1,"fp":1,"fn":1,"precision":.5,"recall":.5,"count_mae":0.,"images":1})
        self.assertIsNone(m["plant"]["recall"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):evaluate([self.record(),self.record()])
