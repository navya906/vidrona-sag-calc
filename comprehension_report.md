# EGM Stage 6: Comprehension Test

- **Target:** `README.md` (FeatureRange: lines 1-95; DetailedRange: N/A)
- **Reviewer:** `egm-comprehension`, run in a fresh context with no document standard and no context files. It read only README.md.
- **Result:** no blockers, 6 major findings, 7 nits. Every section could be paraphrased.

## What this proposes

The document describes a demo web app called "Sag & Clearance Analyser". It has a React frontend and a FastAPI backend, with no login and no database. For one overhead power-line span at 11, 33 or 220 kV, it estimates conductor sag, ground clearance, tree clearance and phase-spacing ratios. Phases are labelled B (top), R (middle) and Y (bottom). Input comes in one of three ways:

- **Typed values:** sag is computed from tension, where tension is ultimate tensile strength divided by a factor of safety.
- **Side-view image:** the wires are found by computer vision, fitted to parabolas, converted to metres using the known span and attachment height, and optionally corrected for perspective.
- **Drone photo:** no sag is calculated. Each conductor is only flagged Contact, Possible encroachment, Clear or Unverified against nearby foliage.

Results are scored against Indian rules for ground and tree clearance (CEA, MoEF) and given a severity from 1 to 5. The README itself names the next steps: a trained segmentation model and multi-frame 3-D measurement.

## How the existing system works, per this document

The document is a README for a system that already exists, not a proposal for changes, so "existing system" and "proposal" are the same thing here. Running `uvicorn` in `backend/` serves the API under `/api/*` (four endpoints) and also serves a pre-built React app from `frontend/dist` on port 8000. Two backend modules do the image work: `backend/vision.py` handles side-view images and `backend/vision_drone.py` handles drone photos. All sag is projected to the maximum conductor temperature, and every clearance is judged there. Clearance gaps are turned into severity bands, and the phase ratio (mid-span gap divided by gap at the tower) is turned into warning or critical states using thresholds the README lists as "Assumptions to confirm".

## Findings

### C1. Severity, "clearance ratio" and the fault card format are not defined (Major)
- **Scope:** line 65 ("Severity 1–5", "Vidrona fault card format"); line 83
- "Vidrona" and its "fault card format" are never defined or linked. "Clearance ratio" is also never defined. A reader has to guess that it is actual clearance divided by required clearance, and that 5 is the worst level. It is unclear whether severity rates ground and tree clearance separately or takes the worse of the two.

### C2. "Both arms" implies six conductors, but image mode finds at most three (Major)
- **Scope:** lines 63–64 ("either arm", "both arms") against line 40 ("Up to 3 conductors")
- The tree check and the phase ratio work on two sets of B/R/Y phases, but the tower layout is never described. The reader can't tell how the second arm is filled in image mode, or whether the phase ratio is computed in that mode at all.

### C3. The outputs table doesn't say which input mode produces each output (Major)
- **Scope:** lines 27–33 against line 53 ("What is calculated")
- Drone mode does no sag calculation, so it is unclear whether it gives any ground clearance, tree clearance, phase ratio or severity, or only the contact flags.

### C4. The run steps are incomplete (Major)
- **Scope:** lines 9–16 ("Run it")
- Opening http://localhost:8000 works only if `frontend/dist` exists. The README doesn't say whether it is committed or must first be built with `npm run build`.
- "This one command is the whole demo" comes after three commands.
- No Node/npm version is given.

### C5. Text-mode inputs and the 220 kV clearance formula are not explained (Major)
- **Scope:** line 31 (text-mode inputs), line 61 (ground clearance)
- The allowed values for "line location" are never listed (presumably the CEA categories: across street, along street, open ground).
- The 11 kV rule depends on whether the conductor is bare or insulated, but there is no input for that.
- "5.2 + 0.3 × 6 = 7.0 m" doesn't explain the 0.3 or the 6, or say whether the value applies to every location type.

### C6. Vertical calibration is ambiguous (Major)
- **Scope:** line 44 ("Calibration")
- With up to three conductors at different heights, the README doesn't say which conductor's attachment height sets the vertical scale. "Ground is the average tower base" is the only vertical reference, and nothing says what happens when the tower bases aren't visible.

### C7. The brief and the confirming party are never identified (Nit)
- **Scope:** line 57 ("as in the brief"); line 5 ("Scope (confirmed)"); line 80 ("Assumptions to confirm")

### C8. Acronyms and sources are not expanded or cited precisely (Nit)
- **Scope:** lines 87–91 ("Sources"), lines 61–62
- CEA, MoEF and TGTRANSCO are not expanded. Sources have no links, document numbers or edition years. The "MoEF / CEA table" doesn't say which document it comes from.

### C9. The drone-mode row omits the Unverified state (Nit)
- **Scope:** line 33 against line 50
- The row lists Contact, Possible encroachment and Clear. Unverified appears only in step 4 of the drone pipeline.

### C10. It's unclear whether camera metadata feeds any calculation (Nit)
- **Scope:** line 35
- GPS, altitude, gimbal pitch and focal length are "read and shown". The README doesn't say whether any of them feed perspective correction or scale.

### C11. Some inputs are not spelled out (Nit)
- **Scope:** line 31 ("tree details", "carried to the maximum temperature"); line 67 ("Simulate phase sag fault")
- "Tree details" is not listed out (growth rate appears only on line 63; canopy height and horizontal distance are implied). The default maximum temperature isn't stated. The units of the simulated extra sag aren't given.

### C12. "Flagged" is vague (Nit)
- **Scope:** line 60 ("above 50% of UTS it is flagged")
- The README doesn't say whether this is a warning, a change in severity, or a UI message.

### C13. The texture test for drawing versus photo is not described (Nit)
- **Scope:** line 38 ("Drawings are told apart from photos by texture")
- The texture measure and its threshold aren't given, though they decide which mask is used.
