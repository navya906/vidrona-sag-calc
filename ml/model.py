"""Small U-Net for thin-structure segmentation (about 0.5 M parameters).

Plain PyTorch, no pretrained encoder, so it trains and runs anywhere (CPU included). Wires are 2-4 px wide,
so the first stage keeps full resolution. Widths are kept small for CPU inference: a whole 1600 x 900 photo
takes about 3 s with onnxruntime on a 12-thread laptop CPU, the same as the rule-based wire masks it
replaces (1.6 M parameters at double width took 5.5 s). Fully convolutional: any H, W that are multiples of 16.
"""
from __future__ import annotations

import torch
from torch import nn


def _block(cin: int, cout: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv2d(cin, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
        nn.Conv2d(cout, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
    )


class WireUNet(nn.Module):
    def __init__(self, n_classes: int = 3, widths: tuple[int, ...] = (8, 16, 32, 64, 128)):
        super().__init__()
        self.down = nn.ModuleList()
        cin = 3
        for w in widths:
            self.down.append(_block(cin, w))
            cin = w
        self.pool = nn.MaxPool2d(2)
        self.up = nn.ModuleList()
        self.dec = nn.ModuleList()
        for w_hi, w_lo in zip(widths[::-1][:-1], widths[::-1][1:]):
            self.up.append(nn.ConvTranspose2d(w_hi, w_lo, 2, stride=2))
            self.dec.append(_block(2 * w_lo, w_lo))
        self.head = nn.Conv2d(widths[0], n_classes, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:   # input H, W must be multiples of 16
        skips = []
        for i, blk in enumerate(self.down):
            x = blk(x if i == 0 else self.pool(x))
            skips.append(x)
        for up, dec, skip in zip(self.up, self.dec, skips[-2::-1]):
            x = dec(torch.cat([up(x), skip], dim=1))
        return self.head(x)


if __name__ == "__main__":
    m = WireUNet()
    print(f"{sum(p.numel() for p in m.parameters()) / 1e6:.2f} M parameters")
    print(m(torch.zeros(1, 3, 512, 512)).shape)
