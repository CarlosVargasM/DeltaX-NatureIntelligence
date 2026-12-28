"""Periodic, local-only camera monitoring; numerical JSON Lines, no saved images by default."""
import argparse
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from .monitor import analyze, read_json, shared_sam, validate_config, number

def analyze_frame(jpeg, captured_at, detector, config, sensors, output):
    # Same bytes for inference and analysis; temporary image disappears after each capture.
    with tempfile.TemporaryDirectory() as tmp:
        image=Path(tmp)/"frame.jpg"
        image.write_bytes(jpeg)
        report=analyze(image,detector(image),config,sensors,captured_at)
    output.write(json.dumps(report,ensure_ascii=False,allow_nan=False)+"\n")
    output.flush()
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera",type=int,required=True)
    p.add_argument("--config",required=True)
    p.add_argument("--interval-seconds",type=float,required=True,help="Operator-chosen minimum interval between captures")
    p.add_argument("--sensors",help="Calibration-checked sensor readings JSON; refreshed every capture")
    p.add_argument("--output",required=True,help="New local JSONL file; stop with Ctrl-C")
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--sam")
    modes.add_argument("--rf-checkpoint")
    p.add_argument("--peopleops")
    p.add_argument("--authorization")
    p.add_argument("--rf-manifest")
    a=p.parse_args()
    interval=number(a.interval_seconds,.01,86400)
    config=validate_config(read_json(a.config))
    if a.sam:
        if not a.peopleops or not a.authorization:
            p.error("SAM requires PeopleOps and local authorization")
        detector=lambda image: shared_sam(image,config,a.peopleops,a.sam,a.authorization)
    else:
        if not a.rf_manifest:
            p.error("RF-DETR requires the local manifest")
        from .rf_adapter import load_detector
        detector=load_detector(a.rf_checkpoint,read_json(a.rf_manifest),config["prompts"])
    import cv2
    camera=cv2.VideoCapture(a.camera)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        with Path(a.output).open("x",encoding="utf-8") as out:
            while True:
                start=time.monotonic()
                ok,frame=camera.read()
                if not ok:
                    raise RuntimeError("Capture failed; no fabricated observation")
                captured_at=datetime.now(timezone.utc).isoformat()
                ok,jpeg=cv2.imencode(".jpg",frame)
                if not ok:
                    raise RuntimeError("JPEG encoding failed")
                sensors=read_json(a.sensors) if a.sensors else []
                if not isinstance(sensors,list):
                    raise ValueError("Sensor observations must be JSON array")
                report=analyze_frame(jpeg.tobytes(),captured_at,detector,config,sensors,out)
                print(json.dumps({"captured_at":captured_at,"visible_counts":report["visible_counts"],
                                  "zones":report["zones"],"elapsed_seconds":round(time.monotonic()-start,3)},ensure_ascii=False),flush=True)
                time.sleep(max(0,interval-(time.monotonic()-start)))
    except KeyboardInterrupt:
        print("Stopped by operator.")
    finally:
        camera.release()

if __name__=="__main__": main()
