import io
import json
import unittest
from PIL import Image
from modules.crop_monitor.monitor import fingerprint
from modules.crop_monitor.stream import analyze_frame
class StreamTest(unittest.TestCase):
    def test_numerical_output_and_cleanup(self):
        f=io.BytesIO()
        Image.new("RGB",(10,10),"green").save(f,format="JPEG")
        images=[]
        def detector(path):
            images.append(path)
            return {"schema":"deltax-vision-v1","image_sha256":fingerprint(path),"width":10,"height":10,"segments":[]}
        config={"territory_id":"test","camera_id":"cam","prompts":{"plant":"plant"},"zones":[]}
        out=io.StringIO()
        for t in ("2026-12-28T12:00:00Z","2026-12-28T12:01:00Z"):
            analyze_frame(f.getvalue(),t,detector,config,[],out)
        rows=[json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual(len(rows),2)
        self.assertNotEqual(rows[0]["captured_at"],rows[1]["captured_at"])
        self.assertTrue(all(not p.exists() for p in images))
