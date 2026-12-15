# ARKit Inference Panel

Run the local panel with:

```bash
.venv/bin/python services/control-panel/run.py
```

Open `http://127.0.0.1:8080`. The one-time bearer token is printed only in the terminal.

The panel can monitor receiver live inference without starting it. Run the receiver separately, then unlock the panel and use **Start/Reset 3s Neutral Calibration** in the Live inference section. The panel polls the receiver's in-memory `/live/status` endpoint and shows calibration progress, raw/smoothed labels, and rolling counts.

Every prediction displays these warnings:

- The model was trained on one participant. Results for other people are not validated.
- Research prototype. Not for diagnosis.

Run tests with:

```bash
.venv/bin/python -m pytest services/control-panel/tests -q
```
