# niwface WebSocket receiver

The receiver accepts two WebSocket routes:

- `/ws/arkit/<session-id>` for recorded sessions. These messages are persisted to `data/arkit-sessions/raw/` and acknowledged with the record UUID.
- `/ws/arkit/live-preview` for preview mode. These packets are processed only in memory and are never written to JSONL. Start calibration from the Control Panel before sending preview frames.

The receiver also exposes `GET /live/status` and `POST /live/calibrate` for the local Control Panel. Live inference uses 180 calibration frames, a 60-frame window, stride 15, the configured 21 upper-face features, ONNX Runtime CPU inference, and majority smoothing window 5.

## Run on Ubuntu

From the repository root:

```bash
services/arkit-receiver/websocket/scripts/start.sh
```

The script creates a virtual environment, installs the packages in `requirements.txt`, then listens on `0.0.0.0:8000`. Keep it running while recording. Find the Ubuntu Wi-Fi address with:

```bash
hostname -I
```

If UFW is enabled, allow port 8000 from the phone's LAN subnet (replace the example subnet):

```bash
sudo ufw allow from 192.168.1.0/24 to any port 8000 proto tcp
```

In the iOS app, tap **Server**, enter `ws://<UBUNTU_WIFI_IP>:8000`, and tap **Save & Test**. The app connects to `/ws/arkit/<session UUID>` for each session. The receiver writes raw sessions to `data/arkit-sessions/raw/<session UUID>.jsonl`; `/health` is available over HTTP on port 8000.

To create canonical clean files and a processed ML dataset after recording:

```bash
python3 -I scripts/remap_arkit_sessions.py --config configs/arkit_pipeline.yaml
python3 -I scripts/build_arkit_dataset.py
```

Clean sessions are written to `data/arkit-sessions/clean/subj_01/`; processed NumPy files are written to `data/arkit-sessions/processed/`.

The current WebSocket endpoint has authentication disabled in `config/server.yaml`, matching its implementation. Keep it on a trusted LAN and do not expose port 8000 to the public internet.
