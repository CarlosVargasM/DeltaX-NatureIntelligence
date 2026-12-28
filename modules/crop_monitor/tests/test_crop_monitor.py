import hashlib
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from modules.crop_monitor.monitor import analyze

T = "2026-12-28T12:00:00Z"
class CropMonitorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.image = Path(self.tmp.name)/"frame.png"
        Image.new("RGB", (100, 100), (20, 180, 20)).save(self.image)
        self.config = {"territory_id":"SV-test","camera_id":"cam","mode":"synthetic_test","prompts":{"leaf":"leaf","green leaf":"leaf","fruit":"fruit"},
                       "zones":[{"id":"a","crop":"coffee","box":[0,0,.5,1],"sensor_id":"s","moisture_min_pct":25},
                                {"id":"b","crop":"coffee","box":[.5,0,1,1]}]}
        self.vision = {"schema":"deltax-vision-v1","image_sha256":hashlib.sha256(self.image.read_bytes()).hexdigest(),"width":100,"height":100,
                       "segments":[{"prompt":"leaf","box":[.1,.1,.3,.3],"score":.9,"mask":"1"*4096},
                                   {"prompt":"green leaf","box":[.1,.1,.3,.3],"score":.8},
                                   {"prompt":"fruit","box":[.1,.1,.3,.3],"score":.9},
                                   {"prompt":"fruit","box":[.6,.1,.8,.3],"score":.3}]}
        self.sensor = {"sensor_id":"s","zone_id":"a","metric":"soil_vwc","unit":"percent_vwc","value":20,
                       "calibrated":True,"quality":"valid","observed_at":"2026-12-28T11:59:00Z"}
    def run_report(self, sensors=None):
        return analyze(self.image,self.vision,self.config,[self.sensor] if sensors is None else sensors,T)
    def test_dedup_and_counts(self):
        r=self.run_report()
        self.assertEqual(r["visible_counts"],{"leaf":1,"fruit":1})
        self.assertEqual(r["zones"][0]["visible_counts"],{"leaf":1,"fruit":1})
        self.assertEqual(r["detections"][0]["rgb"]["green_color_fraction"],1.)
    def test_measured(self):
        self.assertEqual(self.run_report()["zones"][0]["soil"]["state"],"below_configured_threshold")
    def test_no_sensor(self):
        self.assertEqual(self.run_report([])["zones"][0]["soil"]["state"],"not_measured")
    def test_wrong_zone(self):
        self.sensor["zone_id"]="b"
        self.test_no_sensor()
        self.assertEqual(self.run_report()["zones"][0]["soil"]["state"],"not_measured")
    def test_uncalibrated(self):
        self.sensor["calibrated"]=False
        self.assertEqual(self.run_report()["zones"][0]["soil"]["reason"],"uncalibrated_or_invalid_reading")
    def test_stale(self):
        self.sensor["observed_at"]="2026-12-27T12:00:00Z"
        self.assertEqual(self.run_report()["zones"][0]["soil"]["reason"],"stale_reading")
    def test_future(self):
        self.sensor["observed_at"]="2026-12-28T13:00:00Z"
        self.assertEqual(self.run_report()["zones"][0]["soil"]["state"],"not_measured")
    def test_conflicting(self):
        r=self.run_report([self.sensor,{**self.sensor,"value":24}])
        self.assertEqual(r["zones"][0]["soil"]["reason"],"conflicting_readings")
    def test_newest_invalid_not_old_valid(self):
        r=self.run_report([self.sensor,{**self.sensor,"quality":"invalid","observed_at":T}])
        self.assertEqual(r["zones"][0]["soil"]["reason"],"uncalibrated_or_invalid_reading")
    def test_hash(self):
        self.vision["image_sha256"]="bad"
        with self.assertRaises(ValueError): self.run_report()
    def test_ambiguous_zone(self):
        self.config["zones"][1]["box"]=[0,0,1,1]
        self.assertEqual(self.run_report()["unassigned_detections"],2)
    def test_bad_box(self):
        self.vision["segments"][0]["box"]=[0,0,0,0]
        with self.assertRaises(ValueError): self.run_report()
    def test_bad_mask(self):
        self.vision["segments"][0]["mask"]="bad"
        with self.assertRaises(ValueError): self.run_report()
    def test_no_threshold(self):
        del self.config["zones"][0]["moisture_min_pct"]
        self.assertEqual(self.run_report()["zones"][0]["soil"]["state"],"measured_no_threshold")
    def test_no_false_physiology(self):
        r=self.run_report()
        self.assertNotIn("nitrogen",r["detections"][0])
        self.assertNotIn("hydration",r["detections"][0])
    def test_unknown_label(self):
        self.vision["segments"][0]["prompt"]="other"
        with self.assertRaises(ValueError): self.run_report()

if __name__ == "__main__":
    unittest.main()
