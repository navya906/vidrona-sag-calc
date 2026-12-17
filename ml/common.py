"""Shared constants and image helpers for wire segmentation. backend/wire_model.py repeats the few it needs
(MAX_SIDE, normalisation, padding) so the backend does not import this folder; keep the two in step."""
from __future__ import annotations

import cv2
import numpy as np

# Same working size as backend/vision_drone.py, so the model sees wires at the width it will see them in use.
MAX_SIDE = 1600
CLASSES = ("background", "wire", "structure")   # structure = lattice tower, pole, crossarm, insulator
WIRE, STRUCTURE, IGNORE = 1, 2, 255
WIRE_WIDTH = 5                                  # px at MAX_SIDE; wires are 2-4 px wide, a little margin helps
TILE = 512                                      # training crop size; inference runs on the whole image

# Label names accepted from LabelMe / CVAT exports, mapped to classes. TTPLA names included.
LABEL_MAP = {
    "wire": WIRE, "cable": WIRE, "conductor": WIRE,
    "tower": STRUCTURE, "tower_lattice": STRUCTURE, "tower_tucohy": STRUCTURE, "tower_wooden": STRUCTURE,
    "pole": STRUCTURE, "insulator": STRUCTURE, "crossarm": STRUCTURE, "structure": STRUCTURE,
    "void": IGNORE, "ignore": IGNORE,
}


def resize_to_working(img: np.ndarray) -> tuple[np.ndarray, float]:
    h, w = img.shape[:2]
    scale = min(1.0, MAX_SIDE / max(h, w))
    if scale < 1:
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    return img, scale


def normalise(img_bgr: np.ndarray) -> np.ndarray:
    """uint8 BGR (H, W, 3) -> float32 (3, H, W), RGB, roughly zero-mean."""
    x = img_bgr[..., ::-1].astype(np.float32) / 255.0
    return ((x - 0.5) / 0.25).transpose(2, 0, 1).copy()


def pad16(img: np.ndarray) -> np.ndarray:
    """Reflect-pad bottom / right so both sides are multiples of 16 (the network downsamples 4 times)."""
    h, w = img.shape[:2]
    return cv2.copyMakeBorder(img, 0, -h % 16, 0, -w % 16, cv2.BORDER_REFLECT)
