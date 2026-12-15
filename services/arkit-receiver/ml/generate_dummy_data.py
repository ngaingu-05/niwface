"""Generate isolated, deterministic ARKit-like sessions for pipeline verification."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from config import CLASS_NAMES, FULL52, SYNTHETIC_ROOT


def generate(seed=7, sessions=15, frames=1500):
    rng=np.random.default_rng(seed); SYNTHETIC_ROOT.mkdir(parents=True,exist_ok=True)
    for sid in range(sessions):
        mask="with_mask" if sid<8 else "no_mask"; name=f"synth_{sid:02d}_{mask}.jsonl"
        bias=.03 + .09*(sid/(sessions-1)); path=SYNTHETIC_ROOT/name
        with path.open("w",encoding="utf-8") as out:
            for i in range(frames):
                segment=min(4,(i//240)); label=CLASS_NAMES[segment]
                x=np.full(52,bias,dtype=np.float32)+rng.normal(0,.015,52)
                # Distinct upper-face dynamics.
                if label=="happy": x[7:9]=.55; x[19:21]=.25
                elif label=="angry": x[0:2]=.75; x[2]=.2
                elif label=="surprised": x[9:11]=.85; x[2]=.65
                elif label=="tired": x[5:7]=.65; x[7:9]=.35
                x=np.clip(x,0,1)
                # Natural 4-6 frame blinks inside several segments.
                if label in {"neutral","happy","angry"} and (i%173 in range(4)):
                    x[8:10]=.85
                if mask=="with_mask": x[24:47]=rng.uniform(0,.9,23)
                payload={"blendShapes":dict(zip(FULL52,x.astype(float))),"frame_timestamp":i/60,"label":label,"mask_status":mask,"uuid":f"{sid:02d}-{i:04d}"}
                out.write(json.dumps({"session_id":f"synth_{sid:02d}","frame_timestamp":i/60,"mask_status":mask,"label":label,"payload":payload})+"\n")

if __name__=="__main__": generate()
