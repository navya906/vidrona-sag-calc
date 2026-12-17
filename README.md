# Sag & Clearance Analyser

A demo web app (React + FastAPI, no login, no database) built for a Vidrona assignment. It checks one overhead line span for **sag**, **ground clearance**, **tree clearance** and **B-R-Y phase ratios**, from typed values or a side-view image. A third mode flags **vegetation contact** in a drone photo.

**Scope:** 11 kV, 33 kV and 220 kV · phases **B-R-Y** (B top, R middle, Y bottom) on two arms (A and B), one on each side of the tower · healthy phase ratio = **1**.
**Not in scope:** inclined spans, 3-D clearance from photos, saving results, user accounts.
**Results are illustrative, not engineering-grade.** Sag measured from an image is an estimate: small sag errors become large tension errors (T = wL²/8S).

## Run it

```bash
# Backend (Python 3.10+)
cd backend
pip install -r requirements.txt
uvicorn main:app --port 8000
```

Open http://localhost:8000. The built React app in `frontend/dist` is committed and served by FastAPI, so no Node.js or frontend build is needed to run the demo.

To work on the frontend with hot reload:

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api to :8000)
npm run build        # refresh frontend/dist; run and commit after any frontend change
```

## How it fits together

- **Text and side-view image:** the browser sends the inputs to `/api/calculate`. In image mode it first sends the image to `/api/vectorize`, lets you correct the detected wire, converts the result to metres, and then calls `/api/calculate`.
- **Drone photo:** the browser sends the photo to `/api/analyze-photo` and shows the contact flags. Nothing goes to `/api/calculate`.
- The server keeps no state between calls. Calculations are in `backend/engine.py`, image analysis in `backend/vision.py` and `backend/vision_drone.py`, and camera metadata in `backend/metadata.py`. All regulatory values and conductor data are in `engine.py` and are also returned by `/api/meta`.

## Three input modes

| Mode | What you give | What you get |
|---|---|---|
| **Text** | Voltage (11 / 33 / 220 kV), line location (open ground / along a street / across a street), bare or insulated (11 kV), conductor, span, attachment height of the lowest phase, phase spacing, tree details (height, position along the span, distance from the line centre, canopy radius, growth rate); advanced: factor of safety, reference and maximum temperature, wind, phase-fault simulation | Every output in "What is calculated" |
| **Side-view image** | A side-on photo or drawing of a span + known span (m) and attachment height (m); optionally 4 tower points for perspective correction and the conductor temperature at photo time | Same as Text, with sag measured from the image |
| **Drone photo** | An oblique drone frame over foliage, or dark wires against sky. Lattice towers and grey-olive forest backgrounds are not handled reliably | Contact / Possible encroachment / Clear / Unverified for each conductor. No sag, clearance or phase ratio: a single photo has no depth |

Camera metadata (GPS, altitude, gimbal pitch, focal length, DJI XMP fields) is read from original files and shown under the image. It is not used in any calculation. WhatsApp and most chat apps strip it, so send the original drone files. Optional "From / To pole ID" fields label the span (e.g. 0008 → 0009) in the summary and the JSON export.

### Side-view image (`backend/vision.py`)
Thin-line masks pick out dark strokes (drawings) or bright wire (photos). RANSAC fits up to 3 sagging conductors as parabolas, and ground is the average tower base. Every point can be dragged to correct it.

**Calibration:** the known span sets the horizontal scale. The known attachment height of the lowest conductor, measured to the ground line, sets the vertical scale; if it is left blank, the horizontal scale is used. One image shows one circuit, so arm B copies arm A's measured sags. **Perspective correction:** mark the top and base of both towers; a homography maps the tower plane to metres and the sag is measured again in that frame.

### Drone photo (`backend/vision_drone.py`)
A ridge filter finds thin bright lines, line segments are grouped and fitted into conductors, and poles are found near conductor ends. **Leaf contact** means foliage drawn over the wire path in the image, the strongest evidence one photo can give; leaves nearer the camera can still look like contact. Dense foliage around a wire is only **possible** encroachment. **Confidence check:** if the detected conductors explain less than 35% of the photo's wire-like lines, or nothing is detected, a warning is shown and every conductor is marked **Unverified** instead of Clear. The 35% threshold is hand-tuned and has not been validated.

## What is calculated

| Output | Method |
|---|---|
| Sag | Parabolic `S = wL²/8T` (required by the brief). Catenary is shown as a check on the parabola |
| Starting tension | Text mode: T = UTS ÷ FoS (default 2) at the reference temperature (default 32 °C) in still air, or a tension you enter. Image mode: back-calculated from the measured sag at the photo temperature |
| Sag at max temperature | Parabolic state-change equation from the starting state to the maximum temperature (default 75 °C). The chart sweeps 0–90 °C, or higher if the maximum is higher |
| Wind blow-out | Swing angle `tan θ = (wind pressure × diameter) / weight`, applied to the maximum-temperature sag. Used for the tree check only; ground clearance is always checked in still air |
| Clearance state | All clearances are judged at the maximum temperature; in image mode the photo-time sag is projected there first. A measured sag implying tension ≥ UTS is rejected. Above 50% of UTS (a fixed limit) a warning note asks you to check the image calibration |
| Ground clearance required | CEA Reg. 58: across street 6.1 m, along street 5.8 m (up to 33 kV); open ground 4.6 m bare / 4.0 m insulated (11 kV), 5.2 m (33 kV). Above 33 kV: 5.2 m + 0.3 m for each 33 kV or part above 33 kV, so 220 kV = 5.2 + 0.3 × 6 = 7.0 m at every location |
| Tree clearance required | MoEF / CEA table: 11 kV 2.6 m · 33 kV 2.8 m · 220 kV 4.6 m |
| Tree check | Closest distance from any phase on either arm (own sag, still air and blown towards the tree) to the canopy. Years until breach assume the tree grows at the given rate in height (and half that in canopy radius), up to 50 years |
| Phase ratio | Mid-span distance ÷ tower distance for each pair (B-R, **R-Y**, B-Y) on both arms. 1.00 = healthy; below 1 = phases closing in; above 1 = spreading. R-Y is the headline value. A value ≤ 0 means the upper phase has dropped to or below the lower one (phases crossed) and is always Critical |
| Severity 1–5 | Clearance ratio = actual ÷ required clearance. 1 = Healthy, 2 = Monitor, 3 = Plan maintenance, 4 = Urgent (near limit), 5 = Violation. Rated separately for ground and tree; the summary shows the worse of the two |

Use **Simulate phase sag fault** to add extra sag (% of the normal sag) to any phase; the phase ratios and severity update.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/meta` | Conductors, voltage presets, sources |
| POST | `/api/calculate` | All calculations (`CalcRequest` → `CalcResult`) |
| POST | `/api/vectorize` | Side-view image → detected curves, ground, camera metadata (`VectorizeResult`) |
| POST | `/api/analyze-photo` | Drone photo → conductors, poles, attachment points, vegetation, contact flags (`PhotoResult`) |

Interactive docs: [localhost:8000/docs](http://localhost:8000/docs). All request and response shapes are in `backend/schemas.py`.

**Demo limits:** meant to run on localhost. There is no login, uploads are capped at 15 MB but not otherwise hardened, and GPS metadata is shown but never stored.

## Assumptions to confirm

- **Phase ratio tolerance:** warning at ±10%, critical at ±25% from 1.00 (adjustable via `ratio_warn` / `ratio_crit`).
- **Severity bands:** clearance ratio ≥ 1.5 → 1, ≥ 1.25 → 2, ≥ 1.1 → 3, ≥ 1.0 → 4, below 1.0 → 5.
- **Conductor data:** Panther, Zebra and Moose weight, diameter and UTS come from the TGTRANSCO specification (see Sources). E-modulus values and the ACSR Dog / AAAC Zebra rows are typical values without a cited source.
- **Level spans only:** there is one attachment height for both towers, so unequal tower heights can't be entered. The 11 / 33 kV presets (span, height, spacing) are illustrative.
- **Tree check:** maximum-temperature sag and wind are applied together, and tree growth is linear.

## Sources

- Central Electricity Authority (CEA) (Measures relating to Safety and Electric Supply) Regulations, Reg. 58: ground clearance.
- Ministry of Environment and Forests (MoEF) guidelines for transmission lines through forest land, published by CEA: tree clearance and right-of-way.
- Transmission Corporation of Telangana (TGTRANSCO) technical specification for ACSR Panther / Zebra / Moose: conductor data.

## Roadmap

Next: train the wire/structure segmentation model in `ml/` (see `ml/README.md`) for busy backgrounds such as lattice towers; the drone mode uses it automatically once `backend/models/wires.onnx` exists. After that, stereo or photogrammetry across overlapping drone frames, so vegetation clearance becomes a true 3-D distance instead of a flag.
