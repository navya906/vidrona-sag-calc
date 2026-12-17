# CLAUDE.md

Demo "Sag & Clearance Analyser" for overhead power lines (Vidrona assignment). React frontend + FastAPI backend, plus an `ml/` pipeline for a wire-segmentation model. README.md is the user-facing description; this file is working context.

## Run

```powershell
cd backend; pip install -r requirements.txt; uvicorn main:app --port 8000   # serves the committed frontend/dist at :8000
cd frontend; npm run dev        # :5173, proxies /api to :8000 (listens on [::1] only, use localhost not 127.0.0.1)
cd frontend; npm run build      # refresh frontend/dist; commit it after any frontend change
```

No venv: `backend/venv` does not exist, use the system `python` (3.11, Windows). No GPU; torch is CPU-only.

## Layout

- `backend/engine.py`: sag (parabolic, state-change equation), CEA Reg. 58 ground clearance, MoEF tree clearance, severity 1–5.
- `backend/vision.py`: side-view / diagram mode (ridge masks, RANSAC parabola, ground line).
- `backend/vision_drone.py`: drone-photo mode. Rule-based candidates + Hough + parabola fit, LSD-based lattice-tower mask (`_lattice`) to drop tower members, contact / "Possible encroachment" / Clear / Unverified status.
- `backend/wire_model.py`: optional ONNX model (`backend/models/wires.onnx`). If the file and `onnxruntime` are present, `vision_drone.analyze` uses the model's wire mask instead of the rule candidates and its structure mask instead of `_lattice`. Session is `lru_cache`d, so restart the server after adding/replacing the model.
- `backend/main.py`: `/api/meta`, `/api/calculate`, `/api/vectorize`, `/api/analyze-photo`, `/health`.
- `frontend/src/components/DronePhoto.jsx`: drone view; draws conductors, pole boxes, attachment points only (structures from the model are not returned or drawn).
- `ml/`: `prepare.py` (LabelMe JSON → masks), `train.py`, `evaluate.py`, `export_onnx.py`, `model.py` (small U-Net, widths 8–128, ~0.5M params, classes background/wire/structure). See `ml/README.md`.
- `samples/`: demo photos; `samples/failures/` is a screenshot, not training data.
- `*_report.md` in the root: EGM review reports of README.md.

## ML state (as of 2026-12-17)

- 6 photos labelled in `labels/` (git-ignored; copies of `samples/drone*.jpg` + LabelMe `.json`). Open with `labelme labels --config ml/labelme.yaml` from the repo root (the config avoids a `~/.labelmerc` write failure). Don't use LabelMe's AI tools: they crash (osam 0.12.2 incompatible).
- drone3–6 started as drafts from the rule detector, then hand-corrected. drone6 still has two long draft wire lines ~50 px off the real wires, no `pole` and no `ignore` over the burned-in red box.
- Run `ml/runs/own1` (git-ignored): 60 epochs, ~47 s/epoch on CPU, train = 5 photos, val = drone5. Best wire F1 0.635 (P 0.64, R 0.63). Exported and committed as `backend/models/wires.onnx`.
- In the app on drone5 (the only held-out photo) the model drops all tower-leg false wires (rules: 7 conductors, low confidence; model: 4, ok) but misses some thin wires. drone1/2 results barely change; they were training photos.
- Next: more labelled photos (30–50, more lattice towers) and/or the TTPLA dataset (ask before downloading), then retrain with `--init runs/own1/best.pt`. Possible feature: return and draw the model's structure mask in the drone view.

## Known gaps

- Docker image (`backend/Dockerfile`) has no `onnxruntime` in `backend/requirements.txt`, so containers ignore the model; it also doesn't include `frontend/dist`.
- Side-view mode fails on the infographic sample (ground line lands on text).

## Conventions

- Commit messages: conventional style (`feat(ml): …`, `fix(drone): …`), ending with the Co-Authored-By line. Push only when asked.
- Ask before downloading datasets or large files.
- Results are illustrative; never present drone statuses as verified clearance.
