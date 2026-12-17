"""Optional learned wire / structure segmentation (trained with ml/, see ml/README.md).

Used only when backend/models/wires.onnx exists and onnxruntime is installed; otherwise available() is False
and vision_drone keeps its hand-tuned detectors. Normalisation and padding must match ml/common.py.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / "models" / "wires.onnx"
WIRE, STRUCTURE = 1, 2


@lru_cache(maxsize=1)
def _session():
    if not MODEL_PATH.is_file():
        return None
    try:
        import onnxruntime as ort
    except ImportError:
        return None
    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def available() -> bool:
    return _session() is not None


def segment(img_bgr: np.ndarray) -> np.ndarray:
    """Per-pixel class map (0 background, 1 wire, 2 structure) for an image already at the working size."""
    h, w = img_bgr.shape[:2]
    pad = np.pad(img_bgr, ((0, -h % 16), (0, -w % 16), (0, 0)), mode="symmetric")   # = cv2.BORDER_REFLECT
    x = ((pad[..., ::-1].astype(np.float32) / 255.0 - 0.5) / 0.25).transpose(2, 0, 1)[None]
    logits = _session().run(None, {"image": np.ascontiguousarray(x)})[0][0]
    return logits.argmax(0)[:h, :w].astype(np.uint8)
