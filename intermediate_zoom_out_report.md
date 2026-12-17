# EGM Stage 8: Intermediate Zoom Out Review

- **Target:** `README.md` (lines 1-95, full file; not edited since Stage 5)
- **Reviewer:** `egm-zoom-out` (standard: `zoom-out-standard`), run in a fresh context. It also read the Stage 5-7 reports: `zoom_out_report.md`, `comprehension_report.md` and `critic_report.md`.
- **Limit:** the reviewer did not search the code, so it could not check whether the two pipelines share one ridge filter (Stage 5, A4a).

**Verdict:** passes with revisions. No blockers. All Stage 5 findings (A1-A8) still stand. The bigger risk now is scope creep from the review itself. Stages 6 and 7 ask for about 40 additions, and making all of them would roughly double the README and turn a user guide into a feature spec.

## Part 1: The README itself

### Z1. Decide what kind of document this is first (Major)
- **Scope:** the whole document; the "Genre mismatch" note in `critic_report.md`.
- **Recommendation:** keep the README as a README. Don't write a separate design document now: nothing says anyone needs one.
- Add one short section of about 10-15 lines, called something like "Purpose, data flow and limits".
- Pay for it by cutting the step-by-step computer vision text (lines 37-51) to about 3 lines per pipeline, and moving the rest into module docstrings. The README should end up about the same length.

### Z2. Line 3 still overstates what drone mode does (Major)
- **Scope:** line 3 against lines 33 and 46-51 (Stage 5 A2, still unfixed).
- **Cheapest fix:** add a "Modes" column to the "What is calculated" table, or one line per mode. This also answers comprehension finding C3.

### Z3. Algorithm detail but no system view (Major)
- **Scope:** lines 37-51 (A3, design-1-4, structural-1-5).
- **Fix:** three or four lines that replace detail rather than add to it:
  - frontend → `/api/vectorize` → the user corrects the points → `/api/calculate`
  - the drone path ends at `/api/analyze-photo`
  - the server keeps no state between calls

### Z4. The run steps contradict themselves (Nit)
- **Scope:** lines 9-16.
- **Fix:** say that `frontend/dist` is committed and that `npm run build` must be run after any frontend change. Replace the "one command" claim, and drop the "1." from "# 1. Backend".

## Part 2: Requested additions worth making (one line or sentence each)

### Safety and correctness limits (Major)
- **Drone result states and supported views** (C9, design-1-12, style-1-3): add Unverified to the drone row on line 33, and move the supported-views limit from line 50 up to the table.
- **Drop "(hard evidence)"** on line 51 (style-1-1). It contradicts the README's own point that a single photo has no depth.
- **Sag from an image is an estimate** (design-1-5): one sentence saying it is not engineering-grade, and that small sag errors become large tension errors.
- **The 35% confidence threshold** (design-1-6): say plainly that it is hand-tuned and not validated.
- **Supported tower layouts** (C2, design-1-7): one sentence on the layout assumed (vertical B/R/Y, single or double circuit), and how image mode fills in the second arm or skips it.

### Definitions the calculations depend on (Major)
- **Severity** (C1, design-1-10): clearance ratio = actual ÷ required, 5 is worst, and whether the result takes the worse of ground and tree. Link the Vidrona fault card format if a link exists; otherwise drop the reference.
- **Starting tension** (design-1-8, C12): the reference temperature and wind state for T = UTS ÷ FoS, whether the 50%-of-UTS flag follows FoS, and what "flagged" looks like on screen.
- **Vertical calibration** (C6): which conductor's attachment height sets the vertical scale.
- **Text-mode inputs and the 220 kV formula** (C5, design-1-9): list the allowed "line location" values; explain the 220 kV figure in brackets (0.3 m for each 33 kV above 33 kV); note that there is no bare/insulated input. That last point is a gap in the product, not in the wording.

### Purpose and context (kept small)
- **Users and goal** (A1, design-1-3, structural-1-3/4, C7, style-1-2): 2-4 lines on who uses the demo, what the brief requires, and who confirmed the scope, plus one bullet line of non-goals (no inclined spans, no 3-D clearance, no persistence, no login). Not a full Goals and Non-Goals section.
- **One-clause reasons:**
  - the catenary is shown as a check on the parabola (A6)
  - U-Net is deferred because there is no labelled data from this domain
  - camera metadata is for display only (C10)
  - unequal tower heights are either rejected or treated as level; say which (design-1-13)
- **Sources** (C8, design-1-19, style-1-4, design-1-14): give the edition or year and the clause number for the CEA and MoEF values, and say plainly which conductor values are unsourced placeholders. Links are optional.
- **Demo limits:** one line saying it is localhost only, uploads are not hardened, and GPS metadata is shown but not stored. This replaces a full Risks section.
- **Tree-check assumptions** (design-1-11): one line under "Assumptions to confirm" saying whether maximum temperature and maximum wind are applied together, and that tree growth is assumed linear.

## Part 3: Requested additions that would add needless scope

| # | Requested addition | Recommendation | Reason |
| :--- | :--- | :--- | :--- |
| N1 | A full "Alternatives Considered" section (design-1-1, structural-1-1) | Reject | It would record decisions for a demo that nobody disputes. The alternatives that matter (parabola, U-Net, manual homography) are covered by the one-clause reasons in Part 2. |
| N2 | A full "Risks & Mitigations" section with scalability, concurrency, timeouts and CORS (design-1-2, structural-1-2) | Reject; use the one-line "Demo limits" instead | Concurrency planning for a single-user local demo is premature. Upload limits get one line saying they are accepted for a local demo. Code changes are needed only if the app is ever hosted. |
| N3 | Reordering into spec order (structural-1-6) | Reject | For a README, "Run it" first is the right order. |
| N4 | Accuracy figures, error bars, a miss rate for the 35% threshold, and a valid range for the parabola (design-1-5, -6, -17) | Reject the numbers | Real figures need a validation study, which is new work, not a documentation fix. Invented figures would be worse than none. The plain statements in Part 2 cover the honest part. |
| N5 | More computer vision detail: the texture measure and threshold, and the unit of the 35% (C13, style-1-11, -12) | Reject | This conflicts with Z3, which asks for less algorithm detail. Put it in the docstrings of `backend/vision.py` and `backend/vision_drone.py`. |
| N6 | Owners and a decision process for the open assumptions (structural-1-7) | One name is enough | "To be confirmed by X" covers it; a process is too much. |
| N7 | Small UI parameters: the default maximum temperature, the units of simulated sag, the 0-90 °C sweep (C11, design-1-18) | Skip, or one word where it fits | These belong in `/docs` and on-screen labels. |
| N8 | Stage 5 proposals B1 (keep user corrections as training data; drag-to-correct in drone mode) and B2 (use camera metadata to place the tower points) | Treat as future features | B1 breaks the "no database" scope. At most, mention B1 in the Roadmap as the planned source of training data. |
| N9 | Formatting and wording nits (structural-1-8 to 1-14, style-1-9, style-1-13) | Fine to do | Cheap and don't change scope. The most useful is one term for the tree check (style-1-13). |

## Keep as they are
- Judging clearance at maximum temperature, with photo-time sag projected to it.
- Rejecting implied tension at or above UTS.
- Marking low-confidence drone results Unverified rather than Clear.
- The explicit list of open assumptions.
- Keeping the Roadmap out of current scope.
- The stateless, single-process deployment.

## Summary
Make the Part 2 additions as short sentences, and offset them by cutting the computer vision steps (Z1, Z3). Turn down the spec-style sections (N1-N3), the accuracy numbers (N4) and the extra computer vision detail (N5). That way the README answers every safety and comprehension gap the reviewers found without growing in length or scope.
