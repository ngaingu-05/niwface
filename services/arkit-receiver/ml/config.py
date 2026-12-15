"""Canonical labels, feature order, and repository-local output paths."""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SESSION_ROOT = REPO_ROOT / "data" / "arkit-sessions" / "clean"
SYNTHETIC_ROOT = REPO_ROOT / "data" / "arkit-sessions" / "synthetic"
MODEL_ROOT = REPO_ROOT / "artifacts" / "models"
ABLATION_ROOT = REPO_ROOT / "artifacts" / "logs" / "ablation"

CLASS_NAMES = ["neutral", "happy", "angry", "surprised", "tired"]
UPPER21 = [
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight",
    "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight",
    "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight",
    "eyeLookUpLeft", "eyeLookUpRight", "eyeLookDownLeft", "eyeLookDownRight",
    "noseSneerLeft", "noseSneerRight",
]
# Apple ARKit's standard 52 blend-shape locations.
FULL52 = [
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight",
    "cheekPuff", "cheekSquintLeft", "cheekSquintRight", "eyeBlinkLeft", "eyeBlinkRight",
    "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft",
    "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight", "eyeSquintLeft", "eyeSquintRight",
    "eyeWideLeft", "eyeWideRight", "jawForward", "jawLeft", "jawOpen", "jawRight", "mouthClose",
    "mouthDimpleLeft", "mouthDimpleRight", "mouthFrownLeft", "mouthFrownRight", "mouthFunnel",
    "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight", "mouthPressLeft", "mouthPressRight",
    "mouthPucker", "mouthRight", "mouthRollLower", "mouthRollUpper", "mouthShrugLower",
    "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight", "mouthStretchLeft", "mouthStretchRight",
    "mouthUpperUpLeft", "mouthUpperUpRight", "noseSneerLeft", "noseSneerRight", "tongueOut",
]
WINDOW_SIZE = 30
BASELINE_FRAMES = 150


def features_for(mode: str) -> list[str]:
    if mode == "upper21": return UPPER21
    if mode == "full52": return FULL52
    raise ValueError(f"Unsupported feature mode: {mode}")
