"""Turn LabelMe-style JSON annotations into training masks.

    python ml/prepare.py --src <folder with images + .json> --out ml/data/own --val 0.2

Each JSON is LabelMe format (TTPLA ships in this format; CVAT and Label Studio can export it). Shapes:
  - wires: "linestrip" / "line" (drawn WIRE_WIDTH px wide) or "polygon" (filled)
  - structures: "polygon" or "rectangle" (filled)
Label names are mapped by common.LABEL_MAP; unknown labels are skipped and reported.
Output: <out>/{train,val}/<name>.jpg and <name>.png (mask: 0 background, 1 wire, 2 structure, 255 ignore),
all resized to MAX_SIDE so pixel widths match what the backend sees.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from common import IGNORE, LABEL_MAP, STRUCTURE, WIRE, WIRE_WIDTH, resize_to_working

IMAGE_EXT = (".jpg", ".jpeg", ".png")


def render_mask(ann: dict, shape: tuple[int, int], scale: float, unknown: Counter) -> np.ndarray:
    mask = np.zeros(shape, np.uint8)
    lines: list[np.ndarray] = []
    # structures first, then ignore regions, then wires on top: a wire crossing a tower stays a wire
    order = {STRUCTURE: 0, IGNORE: 1, WIRE: 2}
    shapes = []
    for s in ann.get("shapes", []):
        cls = LABEL_MAP.get(s.get("label", "").strip().lower())
        if cls is None:
            unknown[s.get("label", "")] += 1
            continue
        shapes.append((order[cls], cls, s))
    for _, cls, s in sorted(shapes, key=lambda t: t[0]):
        pts = np.round(np.asarray(s["points"], np.float64) * scale).astype(np.int32)
        kind = s.get("shape_type", "polygon")
        if kind in ("linestrip", "line") and len(pts) >= 2:
            cv2.polylines(mask, [pts], False, cls, WIRE_WIDTH if cls == WIRE else 3)
            if cls == WIRE:
                lines.append(pts)
        elif kind == "rectangle" and len(pts) == 2:
            cv2.rectangle(mask, tuple(pts[0]), tuple(pts[1]), cls, -1)
        elif len(pts) >= 3:
            cv2.fillPoly(mask, [pts], cls)
    return mask


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--val", type=float, default=0.2, help="share of images held out for validation")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    pairs = []
    for js in sorted(a.src.rglob("*.json")):
        img = next((p for ext in IMAGE_EXT for p in [js.with_suffix(ext)] if p.exists()), None)
        if img is not None:
            pairs.append((img, js))
    if not pairs:
        raise SystemExit(f"No image + .json pairs found under {a.src}")
    random.Random(a.seed).shuffle(pairs)
    n_val = max(1, round(a.val * len(pairs))) if len(pairs) > 1 else 0

    unknown: Counter = Counter()
    stats = Counter()
    for i, (img_path, js) in enumerate(pairs):
        split = "val" if i < n_val else "train"
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        if img is None:
            print(f"skip (cannot read): {img_path}")
            continue
        small, scale = resize_to_working(img)
        mask = render_mask(json.loads(js.read_text(encoding="utf-8")), small.shape[:2], scale, unknown)
        out = a.out / split
        out.mkdir(parents=True, exist_ok=True)
        name = f"{js.parent.name}_{js.stem}" if js.parent != a.src else js.stem
        cv2.imwrite(str(out / f"{name}.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 95])
        cv2.imwrite(str(out / f"{name}.png"), mask)
        stats[split] += 1
        stats["wire_px"] += int((mask == WIRE).sum())
        stats["structure_px"] += int((mask == STRUCTURE).sum())
    print(f"train={stats['train']} val={stats['val']} wire_px={stats['wire_px']} structure_px={stats['structure_px']}")
    if unknown:
        print("skipped unknown labels:", dict(unknown))


if __name__ == "__main__":
    main()
