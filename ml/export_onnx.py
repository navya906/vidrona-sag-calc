"""Export a checkpoint for the backend.

    python ml/export_onnx.py --ckpt ml/runs/own/best.pt --out backend/models/wires.onnx

The backend loads backend/models/wires.onnx when it exists and onnxruntime is installed.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import torch

from common import TILE
from model import WireUNet


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("backend/models/wires.onnx"))
    a = ap.parse_args()
    model = WireUNet()
    model.load_state_dict(torch.load(a.ckpt, map_location="cpu")["model"])
    model.eval()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(model, torch.zeros(1, 3, TILE, TILE), str(a.out), input_names=["image"],
                      output_names=["logits"], dynamic_axes={"image": {2: "h", 3: "w"}, "logits": {2: "h", 3: "w"}},
                      opset_version=17, dynamo=False)
    print(f"wrote {a.out} ({a.out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
