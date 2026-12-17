"""Train the wire / structure segmentation model.

    python ml/train.py --data ml/data/own --out ml/runs/own --epochs 60
    python ml/train.py --data ml/data/own --init ml/runs/ttpla/best.pt --out ml/runs/own_ft --epochs 40 --lr 3e-4

--data may be given more than once to mix datasets (e.g. TTPLA and your own frames).
Uses a GPU when one is available. Keeps the checkpoint with the best wire F1 on the val split.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from common import IGNORE, TILE, WIRE, normalise
from model import WireUNet
from evaluate import predict_image, wire_scores


# ---------- data ----------
def _pairs(dirs: list[Path], split: str) -> list[tuple[Path, Path]]:
    out = []
    for d in dirs:
        out += [(p, p.with_suffix(".png")) for p in sorted((d / split).glob("*.jpg")) if p.with_suffix(".png").exists()]
    return out


def _augment(img: np.ndarray, mask: np.ndarray, rng: random.Random) -> tuple[np.ndarray, np.ndarray]:
    h, w = mask.shape
    # any rotation: wires run at every angle in drone frames
    ang, sc = rng.uniform(0, 360), rng.uniform(0.8, 1.25)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
    img = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    mask = cv2.warpAffine(mask, M, (w, h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT,
                          borderValue=IGNORE)
    if rng.random() < 0.5:
        img, mask = img[:, ::-1], mask[:, ::-1]
    # light, colour, haze and blur: shade, overcast sky and dusty air are common in these frames
    hsv = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 0] = (hsv[..., 0] + rng.uniform(-6, 6)) % 180
    hsv[..., 1] *= rng.uniform(0.7, 1.3)
    hsv[..., 2] = hsv[..., 2] * rng.uniform(0.7, 1.3) + rng.uniform(-20, 20)
    img = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    if rng.random() < 0.3:
        a = rng.uniform(0.1, 0.35)
        img = cv2.addWeighted(img, 1 - a, np.full_like(img, 220), a, 0)
    if rng.random() < 0.3:
        img = cv2.GaussianBlur(img, (0, 0), rng.uniform(0.5, 1.2))
    return np.ascontiguousarray(img), np.ascontiguousarray(mask)


class TileSet(Dataset):
    """Random TILE x TILE crops. Most crops are centred near a wire, because wires are under 1% of pixels."""

    def __init__(self, pairs: list[tuple[Path, Path]], tiles_per_image: int):
        self.items = [(cv2.imread(str(ip)), cv2.imread(str(mp), cv2.IMREAD_GRAYSCALE)) for ip, mp in pairs]
        self.n = len(self.items) * tiles_per_image
        self.rng = random.Random(0)

    def __len__(self) -> int:
        return self.n

    def __getitem__(self, i: int):
        rng = self.rng
        img, mask = self.items[i % len(self.items)]
        img, mask = _augment(img, mask, rng)
        h, w = mask.shape
        pad_y, pad_x = max(0, TILE - h), max(0, TILE - w)
        if pad_y or pad_x:
            img = cv2.copyMakeBorder(img, 0, pad_y, 0, pad_x, cv2.BORDER_REFLECT)
            mask = cv2.copyMakeBorder(mask, 0, pad_y, 0, pad_x, cv2.BORDER_CONSTANT, value=IGNORE)
            h, w = mask.shape
        ys, xs = np.nonzero(mask == WIRE)
        if xs.size and rng.random() < 0.7:
            k = rng.randrange(xs.size)
            cx, cy = xs[k] + rng.randint(-TILE // 3, TILE // 3), ys[k] + rng.randint(-TILE // 3, TILE // 3)
        else:
            cx, cy = rng.randrange(w), rng.randrange(h)
        x0 = int(np.clip(cx - TILE // 2, 0, w - TILE))
        y0 = int(np.clip(cy - TILE // 2, 0, h - TILE))
        img, mask = img[y0:y0 + TILE, x0:x0 + TILE], mask[y0:y0 + TILE, x0:x0 + TILE]
        return torch.from_numpy(normalise(img)), torch.from_numpy(mask.astype(np.int64))


# ---------- loss ----------
def _soft_skeleton(p: torch.Tensor, iters: int = 8) -> torch.Tensor:
    erode = lambda t: -F.max_pool2d(-t, 3, 1, 1)
    dilate = lambda t: F.max_pool2d(t, 3, 1, 1)
    skel = F.relu(p - dilate(erode(p)))
    for _ in range(iters):
        p = erode(p)
        delta = F.relu(p - dilate(erode(p)))
        skel = skel + F.relu(delta - skel * delta)
    return skel


def loss_fn(logits: torch.Tensor, target: torch.Tensor, class_w: torch.Tensor) -> torch.Tensor:
    ce = F.cross_entropy(logits, target, weight=class_w, ignore_index=IGNORE)
    valid = (target != IGNORE).float()
    p = logits.softmax(1)[:, WIRE] * valid
    g = (target == WIRE).float()
    dice = 1 - (2 * (p * g).sum() + 1) / (p.sum() + g.sum() + 1)
    # clDice: rewards an unbroken centre-line, so a wire found as dashes is penalised
    sp, sg = _soft_skeleton(p), _soft_skeleton(g)
    tprec = ((sp * g).sum() + 1) / (sp.sum() + 1)
    tsens = ((sg * p).sum() + 1) / (sg.sum() + 1)
    cldice = 1 - 2 * tprec * tsens / (tprec + tsens)
    return ce + dice + 0.5 * cldice


# ---------- main ----------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--tiles-per-image", type=int, default=16)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--init", type=Path, help="checkpoint to start from (fine-tuning)")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--max-steps", type=int, default=0, help="stop after this many steps (smoke tests)")
    a = ap.parse_args()

    torch.manual_seed(0)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_pairs, val_pairs = _pairs(a.data, "train"), _pairs(a.data, "val")
    if not train_pairs:
        raise SystemExit("No training images found (expected <data>/train/*.jpg + *.png from prepare.py)")
    ds = TileSet(train_pairs, a.tiles_per_image)
    dl = DataLoader(ds, batch_size=a.batch, shuffle=True, num_workers=a.workers, drop_last=len(ds) > a.batch)

    model = WireUNet().to(dev)
    if a.init:
        model.load_state_dict(torch.load(a.init, map_location=dev)["model"])
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
    total = a.epochs * max(1, len(dl))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=total, pct_start=0.1)
    class_w = torch.tensor([1.0, 4.0, 1.5], device=dev)        # background, wire, structure

    a.out.mkdir(parents=True, exist_ok=True)
    best, step, log = -1.0, 0, []
    print(f"device={dev} train_images={len(train_pairs)} val_images={len(val_pairs)} steps={total}")
    for epoch in range(a.epochs):
        model.train()
        t0, run = time.time(), 0.0
        for x, y in dl:
            x, y = x.to(dev), y.to(dev)
            loss = loss_fn(model(x), y, class_w)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            run += loss.item()
            step += 1
            if a.max_steps and step >= a.max_steps:
                break
        model.eval()
        scores = [wire_scores(predict_image(model, cv2.imread(str(ip)), dev), cv2.imread(str(mp), 0))
                  for ip, mp in val_pairs]
        f1 = float(np.mean([s["f1"] for s in scores])) if scores else math.nan
        rec = {"epoch": epoch + 1, "loss": run / max(1, len(dl)), "val_wire_f1": f1, "sec": round(time.time() - t0, 1)}
        log.append(rec)
        print(json.dumps(rec))
        ckpt = {"model": model.state_dict(), "epoch": epoch + 1, "val_wire_f1": f1}
        torch.save(ckpt, a.out / "last.pt")
        if not scores or f1 > best:
            best = f1 if scores else best
            torch.save(ckpt, a.out / "best.pt")
        if a.max_steps and step >= a.max_steps:
            break
    (a.out / "log.json").write_text(json.dumps(log, indent=1))
    print(f"best val wire F1 = {best:.3f}  ->  {a.out / 'best.pt'}")


if __name__ == "__main__":
    main()
