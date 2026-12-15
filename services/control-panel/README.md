# ARKit Inference Panel

Run the local panel with:

```bash
.venv/bin/python services/control-panel/run.py
```

Open `http://127.0.0.1:8080`. The one-time bearer token is printed only in the terminal.

The panel is a read-only inference prototype. It never starts the receiver, connects to port 8000, writes predictions, or modifies ARKit data. It reads clean sessions, applies the recorded preprocessing contract, and runs the existing ONNX model.

Every prediction displays these warnings:

- The model was trained on one participant. Results for other people are not validated.
- Research prototype. Not for diagnosis.

Run tests with:

```bash
.venv/bin/python -m pytest services/control-panel/tests -q
```
