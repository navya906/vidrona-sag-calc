# Wire segmentation model

A small U-Net that labels every pixel of a drone photo as **background**, **wire** or **structure** (lattice tower, pole, crossarm, insulator). When a trained model is at `backend/models/wires.onnx`, the drone detector (`backend/vision_drone.py`) uses its wire mask instead of the hand-tuned ridge filters, and its structure mask instead of the lattice-tower rule. Everything after that stays the same: wire fitting, contact flags and the confidence check. Without the file, the app behaves exactly as before.

**Why a model:** on the lattice-tower photos in `samples/` (drone3–5), tower beams are as straight, thin and bright as wires, and thin grey wires over foliage fail the colour tests. The rules can only be tuned so far; a model learns both from examples.

## Design choices

| Choice | Reason |
|---|---|
| 3 classes: background / wire / structure | Separating structure from wire is the main failure on lattice photos. |
| Small plain-PyTorch U-Net (`model.py`, 0.5 M parameters) | No pretrained weights to download, trains on CPU, exports to ONNX. A whole 1600 × 900 photo takes about 3–5 s with onnxruntime on a 12-thread laptop CPU, about the same as the rule-based masks it replaces. The double-width version took 5.5 s. |
| Full resolution (long side 1600 px, as in the backend) | Wires are 2–4 px wide at this size; shrinking the image would erase them. |
| Training on random 512 px crops, 70% centred near a wire | Wires are under 1% of pixels; random crops would be almost all background. |
| Any-angle rotation, scale, colour, haze and blur augmentation | Wires run in every direction in drone frames; light and haze vary. |
| Loss: cross-entropy + Dice + clDice on the wire class | Dice handles the class imbalance; clDice penalises a wire found as broken dashes. |
| Metric: wire precision / recall within 3 px | A wire drawn 1–2 px off is still the right wire. |

## 1. Label your photos

Use [LabelMe](https://github.com/wkentaro/labelme) (or CVAT / Label Studio exported as LabelMe JSON). Put the photos in `labels/` at the project root (git-ignored) and run, from the project root:

```powershell
labelme labels --config ml/labelme.yaml
```

`ml/labelme.yaml` sets the label list and turns on auto-save; passing it also avoids LabelMe failing when it can't create `~/.labelmerc`. For each photo:

- **Wires:** draw a *linestrip* along each conductor, label `wire`. Follow sagging wires with several points. Include jumpers and earth wires.
- **Structure:** draw a *polygon* around the tower body, each pole, crossarm and insulator string, label `tower`, `pole`, `crossarm` or `insulator`.
- **Ignore:** a *polygon* labelled `ignore` over anything you can't judge (heavy blur, burned-in annotations such as the red box in `samples/drone6_11kv_pole_gate.jpg`).

Accepted names are in `LABEL_MAP` in `common.py`. Keep the `.json` next to its image. Don't label `samples/failures/` (app screenshots).

How many: 150–300 frames covering every scene you expect (lattice over urban park, lattice over forest, close side views, concrete poles on streets, dark wires against sky). Put 20% aside for validation; `prepare.py` does this.

## 2. Prepare, train, evaluate

```powershell
pip install -r ml/requirements.txt
cd ml
python prepare.py --src ..\labels --out data\own --val 0.2
python train.py --data data\own --out runs\own --epochs 60
python evaluate.py --ckpt runs\own\best.pt --data data\own --split val
```

Training on CPU is slow. Expect minutes per epoch for a few hundred frames; a GPU (for example a Colab notebook) is much faster, and `train.py` uses one automatically.

### Optional: start from TTPLA

TTPLA is a public aerial dataset of power lines and lattice towers in LabelMe format (labels `cable`, `tower_lattice`, `tower_tucohy`, `tower_wooden`, `void`; all already mapped). It matches the lattice-tower photos closely. Download it from its GitHub page (`R3ab/ttpla_dataset`), then:

```powershell
python prepare.py --src <ttpla folder> --out data\ttpla
python train.py --data data\ttpla --out runs\ttpla --epochs 40                     # GPU recommended
python train.py --data data\own --init runs\ttpla\best.pt --out runs\own_ft --epochs 40 --lr 3e-4
```

## 3. Deploy

```powershell
python export_onnx.py --ckpt runs\own\best.pt --out ..\backend\models\wires.onnx
pip install onnxruntime
```

Restart the backend. The drone mode now uses the model. To go back to the rules, delete `backend/models/wires.onnx`. For Docker, add `onnxruntime` to `backend/requirements.txt` so the image can load the model.

**Before switching for real,** compare the two on the same validation photos. The model should miss fewer wires *and* report no wire as "Clear" that the rules would have flagged. An untrained or weak model finds few wires; the app then reports low confidence (no "Clear"), so it fails safe, but it is not useful.
