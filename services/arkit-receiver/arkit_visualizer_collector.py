#!/usr/bin/env python3
"""ARKit Face Tracking WebSocket collector and 2D visualizer.

Chạy:
    python arkit_visualizer_collector.py

ARKit gửi JSON tới ws://<may-chay-script>:8765. Cửa sổ OpenCV nhận dữ liệu ở
thread chính, còn WebSocket server chạy trong event loop riêng để giao diện không
bị chặn khi iPhone mất kết nối hoặc kết nối lại.
"""

from __future__ import annotations

import asyncio
import json
import math
import queue
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import websockets

HOST = "0.0.0.0"
PORT = 8765
WINDOW_NAME = "ARKit Face Visualizer"
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 600
MAX_QUEUE_SIZE = 120
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SESSION_DIR = PROJECT_ROOT / "data" / "arkit-sessions"

LABELS = {
    ord("0"): "neutral",
    ord("1"): "happy",
    ord("2"): "angry",
    ord("3"): "surprised",
    ord("4"): "tired",
}

# Các blendshape cần lấy từ payload. Các giá trị thiếu được coi là 0.0.
BLENDSHAPE_NAMES = (
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft",
    "browOuterUpRight", "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft",
    "eyeSquintRight", "eyeWideLeft", "eyeWideRight", "eyeLookInLeft",
    "eyeLookOutLeft", "eyeLookUpLeft", "eyeLookDownLeft", "eyeLookInRight",
    "eyeLookOutRight", "eyeLookUpRight", "eyeLookDownRight", "noseSneerLeft",
    "noseSneerRight",
)


class SharedState:
    """Trạng thái dùng chung giữa thread WebSocket và thread giao diện."""

    def __init__(self) -> None:
        self.payloads: queue.Queue[tuple[float, dict[str, Any]]] = queue.Queue(MAX_QUEUE_SIZE)
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.connected_clients = 0
        self.received_frames = 0
        self.last_packet_at = 0.0
        self.server_error = ""


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _number(value: Any) -> float:
    try:
        return _clamp(float(value))
    except (TypeError, ValueError):
        return 0.0


def extract_blendshapes(payload: dict[str, Any]) -> dict[str, float]:
    """Đọc cả dạng {blendShapes: {...}} và dạng key trực tiếp ở root."""
    nested = payload.get("blendShapes")
    source = nested if isinstance(nested, dict) else payload
    return {name: _number(source.get(name, 0.0)) for name in BLENDSHAPE_NAMES}


def _make_output_path() -> Path:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return SESSION_DIR / f"dataset_arkit_{stamp}.jsonl"


async def _websocket_handler(websocket: Any, state: SharedState, path: str | None = None) -> None:
    """Nhận từng JSON message; mỗi client có thể ngắt/kết nối lại độc lập."""
    del path
    with state.lock:
        state.connected_clients += 1
    try:
        async for raw_message in websocket:
            try:
                payload = json.loads(raw_message)
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(payload, dict):
                continue
            received_at = time.time()
            with state.lock:
                state.received_frames += 1
                state.last_packet_at = received_at
            try:
                state.payloads.put_nowait((received_at, payload))
            except queue.Full:
                # Bỏ frame cũ nhất để giao diện luôn hiển thị dữ liệu mới.
                try:
                    state.payloads.get_nowait()
                    state.payloads.put_nowait((received_at, payload))
                except queue.Empty:
                    pass
    except (websockets.ConnectionClosed, ConnectionError, OSError):
        pass
    finally:
        with state.lock:
            state.connected_clients = max(0, state.connected_clients - 1)


async def _server_main(state: SharedState) -> None:
    """WebSocket event loop chạy cho tới khi người dùng nhấn q/Esc."""
    async def handler(websocket: Any, path: str | None = None) -> None:
        await _websocket_handler(websocket, state, path)

    try:
        async with websockets.serve(handler, HOST, PORT, max_size=2**20, ping_interval=20):
            while not state.stop_event.is_set():
                await asyncio.sleep(0.1)
    except Exception as exc:  # hiển thị lỗi ở GUI thay vì làm crash thread
        with state.lock:
            state.server_error = str(exc)


def websocket_thread(state: SharedState) -> None:
    try:
        asyncio.run(_server_main(state))
    except Exception as exc:
        with state.lock:
            state.server_error = str(exc)


def _draw_bar(canvas: np.ndarray, x: int, y: int, width: int, label: str, value: float) -> None:
    cv2.putText(canvas, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (235, 235, 235), 1)
    bar_y = y + 8
    cv2.rectangle(canvas, (x, bar_y), (x + width, bar_y + 14), (55, 55, 55), -1)
    filled = int(width * _clamp(value))
    cv2.rectangle(canvas, (x, bar_y), (x + filled, bar_y + 14), (70, 190, 255), -1)
    cv2.putText(canvas, f"{value:.2f}", (x + width + 8, bar_y + 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (210, 210, 210), 1)


def _draw_face(canvas: np.ndarray, bs: dict[str, float]) -> None:
    """Vẽ mô phỏng mặt trái canvas; chỉ là visualizer, không phải avatar 3D."""
    cx, cy = 285, 285
    face_w, face_h = 205, 275
    cv2.ellipse(canvas, (cx, cy), (face_w, face_h), 0, 0, 360, (210, 210, 210), 3)

    # Lông mày: browDown hạ thấp, browInner/OuterUp nâng các đầu mày.
    for side, sign in (("Left", -1), ("Right", 1)):
        down = (bs[f"browDown{side}"] + (bs["browDownLeft"] if side == "Left" else bs["browDownRight"])) / 2
        outer = bs[f"browOuterUp{side}"]
        inner = bs["browInnerUp"]
        y = cy - 98 + int(38 * down) - int(28 * (outer * 0.65 + inner * 0.35))
        x_inner = cx + sign * 30
        x_outer = cx + sign * 125
        cv2.line(canvas, (x_inner, y - int(16 * inner)), (x_outer, y - int(16 * outer)),
                 (80, 180, 255), 9)

    for side, sign in (("Left", -1), ("Right", 1)):
        blink = bs[f"eyeBlink{side}"]
        squint = bs[f"eyeSquint{side}"]
        wide = bs[f"eyeWide{side}"]
        openness = _clamp(0.52 + 0.45 * wide - 0.62 * blink - 0.25 * squint)
        eye_x = cx + sign * 78
        eye_y = cy - 35
        eye_w = 53
        eye_h = max(2, int(22 * openness))
        cv2.ellipse(canvas, (eye_x, eye_y), (eye_w, eye_h), 0, 0, 360, (235, 235, 235), -1)
        cv2.ellipse(canvas, (eye_x, eye_y), (eye_w, eye_h), 0, 0, 360, (40, 40, 40), 2)
        look_x = bs[f"eyeLookOut{side}"] - bs[f"eyeLookIn{side}"]
        look_y = bs[f"eyeLookDown{side}"] - bs[f"eyeLookUp{side}"]
        pupil_x = eye_x + int(_clamp(look_x, -1, 1) * 20)
        pupil_y = eye_y + int(_clamp(look_y, -1, 1) * 8)
        cv2.circle(canvas, (pupil_x, pupil_y), 10, (25, 25, 25), -1)

    # Mũi và phần miệng mờ phía sau khẩu trang để quan sát nhiễu.
    sneer = (bs["noseSneerLeft"] + bs["noseSneerRight"]) / 2
    nose_y = cy + 45 - int(16 * sneer)
    cv2.line(canvas, (cx, cy - 5), (cx - 5, nose_y), (160, 160, 160), 3)
    cv2.ellipse(canvas, (cx - 25, nose_y), (15, 8), 0, 0, 180, (160, 160, 160), 2)
    cv2.ellipse(canvas, (cx + 25, nose_y), (15, 8), 0, 0, 180, (160, 160, 160), 2)

    # Khẩu trang bán trong suốt: chỉ che nửa dưới mặt.
    mask = canvas.copy()
    cv2.fillPoly(mask, [np.array([[cx - 145, cy + 55], [cx + 145, cy + 55],
                                  [cx + 120, cy + 225], [cx - 120, cy + 225]])],
                 (185, 195, 205))
    cv2.addWeighted(mask, 0.72, canvas, 0.28, 0, canvas)
    cv2.polylines(canvas, [np.array([[cx - 145, cy + 55], [cx + 145, cy + 55],
                                     [cx + 120, cy + 225], [cx - 120, cy + 225]])],
                  True, (225, 225, 225), 2)


def _draw_ui(bs: dict[str, float], state: SharedState, label: str, mask_status: str,
             recording_count: int, fps: float) -> np.ndarray:
    canvas = np.zeros((WINDOW_HEIGHT, WINDOW_WIDTH, 3), dtype=np.uint8)
    canvas[:] = (24, 28, 34)
    _draw_face(canvas[:, :520], bs)
    cv2.line(canvas, (520, 20), (520, WINDOW_HEIGHT - 20), (75, 75, 75), 1)

    with state.lock:
        clients = state.connected_clients
        received = state.received_frames
        server_error = state.server_error
    cv2.putText(canvas, "ARKit 2D FACE PREVIEW", (28, 35), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (245, 245, 245), 2)
    cv2.putText(canvas, f"Mask: {mask_status}", (28, 570), cv2.FONT_HERSHEY_SIMPLEX,
                0.52, (180, 220, 240), 1)

    cv2.putText(canvas, "LIVE BLENDSHAPES", (555, 42), cv2.FONT_HERSHEY_SIMPLEX,
                0.62, (245, 245, 245), 2)
    important = [
        ("browDown", (bs["browDownLeft"] + bs["browDownRight"]) / 2),
        ("browInnerUp", bs["browInnerUp"]),
        ("eyeSquint", (bs["eyeSquintLeft"] + bs["eyeSquintRight"]) / 2),
        ("eyeWide", (bs["eyeWideLeft"] + bs["eyeWideRight"]) / 2),
        ("eyeBlink", (bs["eyeBlinkLeft"] + bs["eyeBlinkRight"]) / 2),
        ("noseSneer", (bs["noseSneerLeft"] + bs["noseSneerRight"]) / 2),
    ]
    for index, (name, value) in enumerate(important):
        _draw_bar(canvas, 555, 70 + index * 38, 215, name, value)

    color = (55, 65, 240) if label != "discard" else (145, 145, 145)
    cv2.rectangle(canvas, (555, 402), (850, 448), color, -1)
    cv2.putText(canvas, f"RECORDING: {label.upper()}", (570, 431),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2)
    cv2.putText(canvas, f"Saved frames: {recording_count}", (555, 480),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1)
    cv2.putText(canvas, f"FPS: {fps:.1f} | WS clients: {clients}", (555, 507),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (190, 210, 220), 1)
    cv2.putText(canvas, f"Packets: {received}", (555, 532),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (190, 210, 220), 1)
    if server_error:
        cv2.putText(canvas, f"WS error: {server_error[:38]}", (555, 560),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (80, 100, 255), 1)
    return canvas


def collect() -> None:
    state = SharedState()
    server_thread = threading.Thread(target=websocket_thread, args=(state,), daemon=True)
    server_thread.start()
    output_path = _make_output_path()
    label = "discard"
    mask_status = "with_mask"
    saved_count = 0
    latest_bs = {name: 0.0 for name in BLENDSHAPE_NAMES}
    last_frame_at = time.perf_counter()
    fps = 0.0

    print(f"WebSocket server: ws://0.0.0.0:{PORT}")
    print(f"Output file: {output_path}")
    print("0-4: label | Space/9: discard | m: toggle mask | q/Esc: quit")

    try:
        with output_path.open("a", encoding="utf-8") as output:
            while not state.stop_event.is_set():
                try:
                    packet_timestamp, payload = state.payloads.get(timeout=1 / 60)
                    latest_bs = extract_blendshapes(payload)
                    if label != "discard":
                        record = {
                            "pc_timestamp": packet_timestamp,
                            "mask_status": mask_status,
                            "label": label,
                            "payload": payload,
                        }
                        output.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
                        output.flush()
                        saved_count += 1
                except queue.Empty:
                    pass

                now = time.perf_counter()
                elapsed = now - last_frame_at
                if elapsed > 0:
                    fps = 0.9 * fps + 0.1 / elapsed
                last_frame_at = now
                frame = _draw_ui(latest_bs, state, label, mask_status, saved_count, fps)
                cv2.imshow(WINDOW_NAME, frame)
                key = cv2.waitKey(1) & 0xFF
                if key in LABELS:
                    label = LABELS[key]
                elif key in (ord(" "), ord("9")):
                    label = "discard"
                elif key == ord("m"):
                    mask_status = "no_mask" if mask_status == "with_mask" else "with_mask"
                elif key in (ord("q"), 27):
                    break
    finally:
        state.stop_event.set()
        server_thread.join(timeout=2)
        cv2.destroyAllWindows()
        print(f"Đã lưu {saved_count} frame vào {output_path}")


if __name__ == "__main__":
    collect()
