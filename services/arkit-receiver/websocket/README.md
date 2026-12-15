# niwface WebSocket receiver

The iOS app streams each Core Data recording as one JSON WebSocket message. The server acknowledges each saved record with `{"success": true, "uuid": "..."}`. If an acknowledgement is lost, the app retries and the receiver uses the record UUID to avoid writing a duplicate JSONL line. The app's **Save & Test** action sends a `ping` message and expects a `pong` response without writing a sample.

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
