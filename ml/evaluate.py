"""Score a checkpoint on a prepared split, and the metric used during training.

    python ml/evaluate.py --ckpt ml/runs/own/best.pt --data ml/data/own --split val

Wire precision = share of predicted wire pixels within TOL px of a labelled wire.
Wire recall    = share of the labelled wire centre-line within TOL px of a predicted wire.
A tolerance is used because a wire drawn 1-2 px off is still the right wire.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
import torch
from skimage.morphology import skeletonize

from common import IGNORE, WIRE, normalise, pad16

TOL = 3


@torch.no_grad()
def predict_image(model: torch.nn.Module, img: np.ndarray, dev: torch.device | str = "cpu") -> np.ndarray:
    """Class map for a whole image in one pass (same as the backend)."""
    h, w = img.shape[:2]
    x = torch.from_numpy(normalise(pad16(img)))[None].to(dev)
    return model(x)[0].argmax(0)[:h, :w].cpu().numpy().astype(np.uint8)


def wire_scores(pred: np.ndarray, gt: np.ndarray) -> dict:
    valid = gt != IGNORE
    p, g = (pred == WIRE) & valid, gt == WIRE
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * TOL + 1, 2 * TOL + 1))
    g_near = cv2.dilate(g.astype(np.uint8), k) > 0
    p_near = cv2.dilate(p.astype(np.uint8), k) > 0
    g_line = skeletonize(g)
    precision = float((p & g_near).sum() / p.sum()) if p.sum() else (1.0 if not g.any() else 0.0)
    recall = float((g_line & p_near).sum() / g_line.sum()) if g_line.sum() else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def main() -> None:
    from model import WireUNet
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--split", default="val")
    a = ap.parse_args()
    model = WireUNet()
    model.load_state_dict(torch.load(a.ckpt, map_location="cpu")["model"])
    model.eval()
    rows = []
    for ip in sorted((a.data / a.split).glob("*.jpg")):
        s = wire_scores(predict_image(model, cv2.imread(str(ip))), cv2.imread(str(ip.with_suffix(".png")), 0))
        rows.append(s)
        print(f"{ip.name:40s} P={s['precision']:.3f} R={s['recall']:.3f} F1={s['f1']:.3f}")
    if rows:
        print(f"{'mean':40s} P={np.mean([r['precision'] for r in rows]):.3f} "
              f"R={np.mean([r['recall'] for r in rows]):.3f} F1={np.mean([r['f1'] for r in rows]):.3f}")


if __name__ == "__main__":
    main()
