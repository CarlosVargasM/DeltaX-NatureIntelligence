"""Local crop monitoring using the shared PeopleOps SAM3 output or a detector adapter."""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def timestamp(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Timestamp must include timezone")
    return t.astimezone(timezone.utc)


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Expected numeric value in [{low}, {high}]")
    return float(value)


def rectangle(b):
    if not isinstance(b, (list, tuple)) or len(b) != 4:
        raise ValueError("Four normalized box coordinates required")
    x1, y1, x2, y2 = (number(v, 0, 1) for v in b)
    if x1 >= x2 or y1 >= y2:
        raise ValueError("Degenerate box")
    return (x1, y1, x2, y2)


def iou(a, b):
    inter = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / union if union else 0.


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def required_text(x):
    if not isinstance(x, str) or not x.strip():
        raise ValueError("Nonempty identifier required")
    return x.strip()


def validate_config(config):
    required_text(config["territory_id"])
    required_text(config["camera_id"])
    prompts = config["prompts"]
    if not isinstance(prompts, dict) or not prompts:
        raise ValueError("Configure detector prompt -> category mapping")
    for prompt, category in prompts.items():
        required_text(prompt)
        required_text(category)
    ids = set()
    for z in config["zones"]:
        ident = required_text(z["id"])
        if ident in ids:
            raise ValueError("Duplicate zone ID")
        ids.add(ident)
        rectangle(z["box"])
        required_text(z["crop"])
        if "moisture_min_pct" in z:
            number(z["moisture_min_pct"], 0, 100)
        if "sensor_id" in z:
            required_text(z["sensor_id"])
    number(config.get("min_score", .5), 0, 1)
    number(config.get("dedup_iou", .7), .01, 1)
    number(config.get("sensor_max_age_seconds", 3600), 1, 864000)
    return config


def zones_for_box(box, zones):
    x, y = (box[0]+box[2])/2, (box[1]+box[3])/2
    candidates = [z["id"] for z in zones if z["box"][0] <= x < z["box"][2] and z["box"][1] <= y < z["box"][3]]
    return candidates[0] if len(candidates) == 1 else None


def rgb_features(image, mask):
    # PeopleOps supplies a 64x64 downsampled full-frame mask, not a precise lesion boundary.
    if not isinstance(mask, str) or len(mask) != 4096 or set(mask) - {"0", "1"}:
        raise ValueError("Invalid 64x64 mask")
    bits = np.array([x == "1" for x in mask], dtype=bool)
    if not bits.any():
        return None
    pixels = np.asarray(image.resize((64, 64), Image.Resampling.BOX), dtype=np.float32).reshape(-1, 3)[bits] / 255
    r, g, b = pixels.T
    # Descriptive RGB color ratios, never disease/nutrient or hydration classifiers.
    colorful = (np.max(pixels, axis=1)-np.min(pixels, axis=1)) > .08
    yellow = colorful & (r > .30) & (g > .30) & (r > 1.3*b) & (g > 1.3*b) & (np.abs(r-g) < .22)
    green = colorful & (g > 1.10*r) & (g > 1.10*b)
    return {"visible_frame_fraction": round(float(bits.mean()), 5),
            "green_color_fraction": round(float(green.mean()), 4),
            "yellow_color_fraction": round(float(yellow.mean()), 4),
            "mean_rgb_0_1": [round(float(v), 4) for v in pixels.mean(axis=0)],
            "mask_pixels_64x64": int(bits.sum()),
            "interpretation": "approximate visible RGB descriptors; lighting dependent"}


def soil_status(zone, sensors, capture_time, max_age):
    """Only calibrated, fresh, explicitly mapped volumetric water-content data are evaluated."""
    sid = zone.get("sensor_id")
    if not sid:
        return {"state": "not_measured", "reason": "no_sensor_mapping"}
    candidates = []
    for s in sensors:
        if s.get("sensor_id") != sid or s.get("zone_id") != zone["id"] or s.get("metric") != "soil_vwc":
            continue
        observed = timestamp(s["observed_at"])
        if observed <= capture_time:
            candidates.append((observed, s))
    if not candidates:
        return {"state": "not_measured", "reason": "no_pre_capture_reading"}
    observed = max(t for t, _ in candidates)
    latest = [s for t, s in candidates if t == observed]
    if len(latest) > 1 and any(s != latest[0] for s in latest):
        return {"state": "not_measured", "reason": "conflicting_readings"}
    s = latest[0]
    age = (capture_time-observed).total_seconds()
    if age > max_age:
        return {"state": "not_measured", "reason": "stale_reading", "age_seconds": age}
    if s.get("unit") != "percent_vwc" or s.get("calibrated") is not True or s.get("quality") != "valid":
        return {"state": "not_measured", "reason": "uncalibrated_or_invalid_reading"}
    value = number(s["value"], 0, 100)
    out = {"state": "measured_no_threshold", "metric": "soil_vwc", "value": value, "unit": "percent_vwc",
           "sensor_id": sid, "observed_at": observed.isoformat(), "age_seconds": age}
    if "moisture_min_pct" in zone:
        threshold = number(zone["moisture_min_pct"], 0, 100)
        out.update(state="below_configured_threshold" if value < threshold else "at_or_above_configured_threshold",
                   threshold_pct=threshold)
    return out


def analyze(image_path, vision, config, sensors, captured_at):
    config = validate_config(config)
    captured = timestamp(captured_at)
    with Image.open(image_path) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    if vision.get("schema") != "deltax-vision-v1" or vision.get("image_sha256") != fingerprint(image_path):
        raise ValueError("Vision schema/image digest mismatch")
    if (vision.get("width"), vision.get("height")) != image.size:
        raise ValueError("Vision/image dimensions mismatch")
    if not isinstance(vision.get("segments"), list):
        raise ValueError("Missing detection list")
    mapped = []
    for d in vision["segments"]:
        if d.get("prompt") not in config["prompts"]:
            raise ValueError("Unconfigured class/prompt: " + str(d.get("prompt")))
        score = number(d["score"], 0, 1)
        box = rectangle(d["box"])
        if score >= config.get("min_score", .5):
            mapped.append((score, box, config["prompts"][d["prompt"]], d))
    kept = []
    for score, box, category, d in sorted(mapped, key=lambda t: -t[0]):
        # Conservative same-category duplicate suppression; never compare fruits vs plants.
        if any(category == k["category"] and iou(box, k["box"]) >= config.get("dedup_iou", .7) for k in kept):
            continue
        record = {"id": f"frame-{len(kept)+1}", "category": category, "prompt": d["prompt"], "box": list(box),
                  "detector_score": score, "zone_id": zones_for_box(box, config["zones"])}
        if "mask" in d:
            record["rgb"] = rgb_features(image, d["mask"])
            record["mask_64x64"] = d["mask"]
        kept.append(record)
    zones = []
    for z in config["zones"]:
        counts = Counter(k["category"] for k in kept if k["zone_id"] == z["id"])
        zones.append({"zone_id": z["id"], "crop": z["crop"], "box": z["box"], "visible_counts": dict(counts),
                      "soil": soil_status(z, sensors, captured, config.get("sensor_max_age_seconds", 3600))})
    return {"schema": "deltax-crop-monitor-v1", "territory_id": config["territory_id"], "camera_id": config["camera_id"],
            "captured_at": captured.isoformat(), "image_sha256": vision["image_sha256"], "width": image.width,
            "height": image.height, "detector": vision.get("detector", {"provider": "imported_deltax_vision", "verification": "external_unverified"}),
            "mode": config.get("mode", "unspecified"), "detections": kept, "zones": zones,
            "visible_counts": dict(Counter(k["category"] for k in kept)),
            "unassigned_detections": sum(k["zone_id"] is None for k in kept),
            "limits": ["Counts are visible detections per frame, not inventory or unique counts across frames.",
                       "IDs are frame-local; zone IDs persist only for calibrated fixed camera positions.",
                       "RGB color and detector scores are not diagnoses or calibrated disease probabilities.",
                       "Soil VWC is not plant hydration; nitrogen, disease and ripeness require separate validation."]}


def shared_sam(image, config, peopleops, snapshot, authorization):
    # Enforce local operator declaration; the declaration is not independent verification.
    auth = read_json(authorization)
    if auth.get("model") != "facebook/sam3" or auth.get("authorized") is not True or not auth.get("license_revision") or not auth.get("snapshot_revision"):
        raise ValueError("Local authorization and model revision record required")
    root = Path(snapshot).resolve(strict=True)
    engine = Path(peopleops).resolve(strict=True) / "vision/run.py"
    # Reuse the existing model runner. Do not duplicate Meta weights or inference code.
    from model_preflight import inventory
    inv = inventory("sam3", root)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)/"vision.json"
        cmd = [sys.executable, str(engine), "--sam", str(root), "--image", str(Path(image).resolve()), "--output", str(raw)]
        for prompt in config["prompts"]:
            cmd.extend(["--prompt", prompt])
        subprocess.run(cmd, check=True)
        result = read_json(raw)
    result["detector"] = {"provider": "DeltaX-PeopleOps/vision/run.py", "model": "facebook/sam3",
                          "snapshot_revision": auth["snapshot_revision"], "license_revision": auth["license_revision"],
                          "weights": inv["files"], "config_sha256": inv["config_sha256"],
                          "engine_sha256": fingerprint(engine), "attribution": "SAM 3",
                          "authorization": "operator_declared", "verification": "local_runner_completed"}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--captured-at", required=True, help="ISO 8601 with timezone; actual image capture time")
    p.add_argument("--sensors", help="JSON array of calibrated readings (optional)")
    p.add_argument("--output", required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--vision-json", help="Existing deltax-vision-v1 output")
    mode.add_argument("--sam", help="Authorized local SAM3 snapshot directory")
    mode.add_argument("--rf-checkpoint", help="Local crop-trained RF-DETR checkpoint")
    p.add_argument("--peopleops", help="Local checkout of existing shared engine")
    p.add_argument("--authorization", help="Private local model authorization record")
    p.add_argument("--rf-manifest", help="Private checkpoint hash, classes and rights manifest")
    args = p.parse_args()
    config = validate_config(read_json(args.config))
    if args.vision_json:
        vision = read_json(args.vision_json)
    elif args.sam:
        if not args.peopleops or not args.authorization:
            p.error("--sam requires --peopleops and --authorization")
        vision = shared_sam(args.image, config, args.peopleops, args.sam, args.authorization)
    else:
        if not args.rf_manifest:
            p.error("--rf-checkpoint requires --rf-manifest")
        from .rf_adapter import run
        vision = run(args.image, args.rf_checkpoint, read_json(args.rf_manifest), config["prompts"])
    sensors = read_json(args.sensors) if args.sensors else []
    if not isinstance(sensors, list):
        raise ValueError("Sensor readings must be an array")
    result = analyze(args.image, vision, config, sensors, args.captured_at)
    with Path(args.output).open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, allow_nan=False, ensure_ascii=False)


if __name__ == "__main__":
    main()
