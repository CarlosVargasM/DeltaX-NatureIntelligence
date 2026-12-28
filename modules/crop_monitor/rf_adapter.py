"""Optional RF-DETR detector: no default generic COCO checkpoint, no automatic downloads."""
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from .monitor import fingerprint, required_text

def load_detector(checkpoint, manifest, prompts):
    if manifest.get("license") != "Apache-2.0" or manifest.get("rights_verified") is not True:
        raise ValueError("Use a specifically rights-reviewed Apache-2.0 checkpoint")
    if manifest.get("variant") not in ("nano", "small", "medium", "large", "seg-nano", "seg-small", "seg-medium", "seg-large"):
        raise ValueError("Only explicitly listed permissive variants accepted")
    classes = manifest["classes"]
    if not classes or not set(classes.values()).issubset(prompts):
        raise ValueError("Checkpoint label map must match configured crop prompts")
    required_text(manifest["revision"])
    path = Path(checkpoint).resolve(strict=True)
    digest = fingerprint(path)
    if digest != manifest.get("sha256"):
        raise ValueError("Checkpoint hash mismatch")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from rfdetr import RFDETR
    import importlib.metadata
    # Recent official RF-DETR API; refuse unsafe pickle loading.
    model = RFDETR.from_checkpoint(str(path), trust_checkpoint=False)
    expected = {"nano":"RFDETRNano","small":"RFDETRSmall","medium":"RFDETRMedium","large":"RFDETRLarge","seg-nano":"RFDETRSegNano","seg-small":"RFDETRSegSmall","seg-medium":"RFDETRSegMedium","seg-large":"RFDETRSegLarge"}[manifest["variant"]]
    if type(model).__name__ != expected:
        raise ValueError("Checkpoint architecture does not match rights-reviewed variant")
    provenance = {"provider":"RF-DETR","variant":manifest["variant"],"revision":manifest["revision"],
                  "checkpoint_sha256":digest,"package_version":importlib.metadata.version("rfdetr"),
                  "rights":"operator_declared","verification":"local_runner_completed"}
    return lambda image_path: predict(image_path, model, classes, provenance)

def predict(image_path, model, classes, provenance):
    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    w, h = image.size
    detections = model.predict(image, threshold=0.05)
    segments = []
    for i, (box, score, cls) in enumerate(zip(detections.xyxy, detections.confidence, detections.class_id)):
        label = classes.get(str(int(cls)))
        if label is None:
            raise ValueError("Unknown checkpoint class ID")
        coords = [max(0., min(1., float(x)/n)) for x, n in zip(box, (w,h,w,h))]
        if coords[0] >= coords[2] or coords[1] >= coords[3]:
            continue
        seg = {"prompt": label, "score": float(score), "box": coords}
        if detections.mask is not None:
            mask = Image.fromarray(np.asarray(detections.mask[i], dtype=np.uint8)*255).resize((64,64), Image.Resampling.NEAREST)
            seg["mask"] = "".join("1" if v else "0" for v in np.asarray(mask).ravel())
        segments.append(seg)
    return {"schema":"deltax-vision-v1","image_sha256":fingerprint(image_path),"width":w,"height":h,"segments":segments,
            "detector":provenance}

def run(image_path, checkpoint, manifest, prompts):
    return load_detector(checkpoint, manifest, prompts)(image_path)
