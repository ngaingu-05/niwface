"""Load the configured ONNX model once for CPU inference."""
from __future__ import annotations

import onnxruntime as ort


class ModelRunner:
    def __init__(self, model_path):
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])

    def run(self, batch):
        return self.session.run(["logits"], {"input": batch})[0]
