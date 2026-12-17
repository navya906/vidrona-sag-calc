# EGM Stage 5: Initial Zoom Out Review

- **Target:** `README.md` (lines 1-95, full file)
- **Goldfish context:** none supplied; the README links to no other files.
- **Reviewers:** `egm-zoom-out` (standard: `zoom-out-standard`) and `egm-inventive-catalyst` (mode: REVIEW), each run in a fresh context.
- **Isolation note:** this session ran on Claude Code 2.1.263, below the 2.1.271 that EGM needs for verified instruction-file isolation. The reviewers did not see the conversation.

## Part A: Zoom Out (scope and simplicity)

**Verdict:** passes with revisions. No blockers, 4 major findings, 4 nits.

**Limit:** the reviewer did not search the code, because none was supplied as context. Reuse claims were not checked against the real code.

**Prerequisite check (context sufficiency):** passes, though only just. The "what" is clear: a demo that checks sag, clearance and phase ratios for 11/33/220 kV lines. The "why" depends on context outside the document (findings A1 and A2).

### A1. Missing purpose, users and success criteria (Major)
- **Scope:** lines 1-5 (title and intro), line 57 ("as in the brief"), line 65 ("matching the Vidrona fault card format")
- The README points to a brief and a fault card format but does not include or summarise either. A new reader can't tell who uses the demo, what decision it supports, or what counts as success, so it is impossible to judge whether each feature is needed.
- **Fix:** add 2-4 lines on the users, the goal, and what the brief requires as opposed to what was added.

### A2. The scope statement contradicts drone mode (Major)
- **Scope:** line 3 against line 33 and the "How the drone photo is analysed" section
- Line 3 says that from an uploaded image the app checks sag, ground clearance, tree clearance and B-R-Y phase ratios. Line 33 says drone mode does no sag calculation, and it gives no ground clearance or phase ratio either, only vegetation contact flags. Drone mode is really a separate capability (vegetation encroachment detection), with its own CV pipeline, confidence heuristic, unsupported-background list and endpoint.
- **Fix:** state it as an explicitly separate capability with its own outputs, or question whether the demo needs it.

### A3. Algorithm detail but no system structure (Major)
- **Scope:** both "How the ... is analysed" sections; no architecture section exists
- The document goes deep on CV algorithms (black-hat morphology, RANSAC, Hough clustering, a 35% coverage threshold) but never shows where the sag, clearance and severity logic lives, or how data moves from image to measured sag to calculation (for example, whether `/api/vectorize` output goes back through the client to `/api/calculate`).
- **Fix:** replace most of the step-by-step CV text with a short component and data-flow view (frontend, API, vision modules, calculation engine, reference data). Move algorithm detail into the module docstrings.

### A4. Possible duplicated preprocessing and no stable interface for the roadmap model (Major)
- **Scope:** lines 38 and 47 (shared techniques), line 95 (roadmap)
- (a) Both pipelines describe a ridge filter for bright wire and excess-green foliage rejection. The document doesn't say whether these are shared or built twice.
- (b) The roadmap plans to replace the hand-tuned detectors with a trained segmentation model, but names no stable boundary (for example, the `VectorizeResult` / `PhotoResult` schemas) behind which detectors can change. Without one, heuristic-specific fields could leak into the API and UI.
- **Fix:** state whether preprocessing is shared, and name the interface. Nothing on the roadmap needs to be built now.

### A5. Features that may not be needed (Nit)
- **Scope:** lines 31-32, 44, 67 (advanced text inputs, four-point homography and viewing-angle estimate, phase-fault simulation)
- Without the brief, these read as extra. Tie each one to a requirement, or mark it as optional.

### A6. Catenary output with no stated purpose (Nit)
- **Scope:** line 57 ("with catenary shown for comparison")
- Two sag models are computed, but only one drives the verdict. Say why the catenary is shown (for example, validation).

### A7. Run steps depend on a committed frontend build (Nit)
- **Scope:** lines 9-16
- The run step works only if `frontend/dist` is committed. That build can drift from the source, and the README doesn't say who rebuilds it or when. Also, the "# 1. Backend" comment has no step 2.

### A8. Reference data location not stated (Nit)
- **Scope:** lines 80-85 (Assumptions to confirm), lines 61-62 (regulatory tables)
- State whether the clearance values and conductor data come from one reference-data module (what `/api/meta` returns), so there is one place to change them once the open assumptions are confirmed.

### Keep as they are
- Judging clearance at maximum temperature, with photo-time sag carried forward to it.
- Rejecting implied tension at or above UTS.
- Showing low-confidence results as "Unverified" rather than "Clear".
- The explicit list of open assumptions and the cited sources.
- Keeping the roadmap out of current scope.

## Part B: Inventive Catalyst (false compromises)

**Real limits, not false compromises (not flagged):** drone mode has no sag (one photo can't recover depth); ground clearance is checked in still air; the spans are assumed level and sag uses the parabola; low-confidence drone results are marked Unverified, and tension at or above UTS is rejected.

### B1. User corrections are thrown away while the roadmap waits for an external dataset (Major)
- **Scope:** "How the drone photo is analysed" (step 4, confidence check), "How the side-view image is vectorised" (step 5), and "Roadmap"
- **False compromise:** the README treats weak detection on lattice towers and grey-olive forest as something only an external model (trained on TTPLA) can fix. Meanwhile:
  - In drone mode, a low-confidence result shows a warning but gives the user no way to correct the detection. Drag-to-correct exists only in side-view mode.
  - Side-view corrections are applied once and thrown away, though each one is exactly the in-domain label the roadmap model lacks.
- **Proposed resolution:** offer drag-to-correct in drone mode too (editable conductor endpoints and pole attachment points). Optionally include the corrected geometry in the JSON export, so corrections become labelled training examples from this deployment.
- **Secondary costs:** keeping corrections conflicts with the "no database" scope (storage, retention, consent); drone originals carry GPS and asset location metadata (a privacy exposure); user labels vary in quality; drone mode would need an editable overlay and to re-run its checks on the corrected geometry.

### B2. Camera metadata is read but only displayed (Nit)
- **Scope:** the camera metadata paragraph (line 35) and the side-view "Perspective correction" section
- **False compromise:** perspective correction relies on four hand-marked tower points and a viewing-angle estimate from foreshortening, while gimbal pitch, altitude and focal length are already available as an independent estimate.
- **Proposed resolution:** when metadata is present, use it to pre-place the T1/T2 points or cross-check the foreshortening estimate. Flag disagreement between the two as a low-confidence signal.
- **Secondary costs:** metadata is often stripped or wrong, so the manual path must stay; per-camera intrinsics need a lookup table; when the two estimates disagree, it is unclear which should win.

**Inventive Catalyst summary:** the core design (stateless, single process, fails toward Unverified rather than Clear) is balanced for a demo. B1 changes the roadmap from "obtain an external model" to "use the app's own corrections as the data source", but it conflicts with the "no database" scope. That is a scope decision for the author.
