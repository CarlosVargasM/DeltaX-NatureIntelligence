"""Capture a real frame from an operator-selected local USB camera; no remote upload."""
import argparse
from datetime import datetime, timezone
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera",type=int,required=True)
    p.add_argument("--output",required=True,help="Local new .jpg file")
    a=p.parse_args()
    import cv2
    camera=cv2.VideoCapture(a.camera)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        ok,frame=camera.read()
        if not ok:
            raise RuntimeError("Capture failed")
        captured_at=datetime.now(timezone.utc).isoformat()
        ok, encoded=cv2.imencode(".jpg",frame)
        if not ok:
            raise RuntimeError("JPEG encoding failed")
        with Path(a.output).open("xb") as f:
            f.write(encoded.tobytes())
        print(captured_at)
    finally:
        camera.release()
if __name__=="__main__": main()
