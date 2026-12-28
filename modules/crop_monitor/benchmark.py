"""Evaluate visible detection and counting on independent, manually annotated images."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .monitor import iou, rectangle, number, required_text

def evaluate(records, match_iou=.5):
    number(match_iou,.01,1)
    counts=Counter()
    error=Counter()
    images=Counter()
    identities=set()
    if not records:
        raise ValueError("No evaluation records")
    for item in records:
        ground=item["ground_truth"]
        report=item["report"]
        if report.get("schema")!="deltax-crop-monitor-v1":
            raise ValueError("Invalid report")
        if ground["image_sha256"]!=report["image_sha256"] or ground["image_sha256"] in identities:
            raise ValueError("Missing/mismatched/duplicate evaluated image")
        identities.add(ground["image_sha256"])
        pred=report["detections"]
        truth=ground["objects"]
        for obj in pred+truth:
            rectangle(obj["box"])
            required_text(obj["category"])
        categories=set(ground["evaluated_categories"])
        if not categories or not all(isinstance(c,str) and c for c in categories):
            raise ValueError("Use explicit, exhaustively annotated evaluation categories")
        for c in categories:
            p=sorted((x for x in pred if x["category"]==c),key=lambda x:-number(x["detector_score"],0,1))
            t=[x for x in truth if x["category"]==c]
            matched=set()
            for x in p:
                available=[(iou(x["box"],y["box"]),i) for i,y in enumerate(t) if i not in matched]
                best=max(available,default=(0,None))
                if best[0]>=match_iou:
                    matched.add(best[1]);counts[c,"tp"]+=1
                else: counts[c,"fp"]+=1
            counts[c,"fn"]+=len(t)-len(matched)
            error[c]+=abs(len(p)-len(t))
            images[c]+=1
    metrics={}
    for c in sorted(images):
        tp,fp,fn=(counts[c,k] for k in ("tp","fp","fn"))
        metrics[c]={"tp":tp,"fp":fp,"fn":fn,"precision":tp/(tp+fp) if tp+fp else None,
                    "recall":tp/(tp+fn) if tp+fn else None,"count_mae":error[c]/images[c],"images":images[c]}
    return {"schema":"deltax-crop-benchmark-v1","match_iou":match_iou,"images":len(identities),"metrics":metrics,
            "limits":"Single-threshold greedy matching, not COCO mAP; ground truth completeness and train/test independence require external verification."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",required=True,help="JSON array; each entry contains ground_truth and report objects")
    p.add_argument("--output",required=True)
    p.add_argument("--match-iou",type=float,default=.5)
    a=p.parse_args()
    with Path(a.output).open("x",encoding="utf-8") as f:
        json.dump(evaluate(json.loads(Path(a.records).read_text()),a.match_iou),f,indent=2,allow_nan=False)
