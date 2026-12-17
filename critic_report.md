# EGM Stage 7: Critic Review (round 1)

- **Target:** `README.md`, FeatureRange lines 1-95 (the whole file)
- **Goldfish context:** none supplied
- **Reviewers (each in a fresh context, all completed):**
  - `egm-design`, against `feature-spec-standard`
  - `egm-structural`, against `feature-spec-standard`
  - `egm-style`, with no standard
- **Failed reviewers:** none.
- **Isolation note:** the style reviewer also opened `.gitignore` (its finding style-1-6) despite being told to use no context. It used that only to confirm that `frontend/dist` is committed on purpose.

## Genre mismatch: read this first

Both spec reviewers say the same thing: `README.md` is a user and operator README, not a feature spec. Most of the Blockers and Majors come from checking a README against the feature-spec standard (Problem Statement, Goals and Non-Goals, Architecture, Alternatives, Risks). Before fixing anything, decide whether to:

- add those sections to the README, or
- leave the README as a user guide and put the design reasoning in a separate design document.

## Summary

| Reviewer | Blocker | Major | Nit |
| :--- | :---: | :---: | :---: |
| egm-design | 2 | 9 | 8 |
| egm-structural | 2 | 5 | 7 |
| egm-style | 0 | 4 | 9 |

Findings that several reviewers raised are noted with "Also raised by". Findings are listed in full under each reviewer below.

## egm-design (feature-spec-standard)

**Verdict:** fails the feature-spec standard as written.

### Blockers

- **design-1-1. No alternatives considered.** Scope: whole document (related lines 31, 37-44, 46-51, 57, 95). The standard fails any spec that offers one design without showing that viable alternatives were weighed and rejected for stated reasons. Choices made with no stated alternative:
  - parabolic sag over catenary (line 57)
  - classical CV over a learned segmentation model (U-Net is deferred to the roadmap with no reason why it isn't used now)
  - a 4-point manual homography over other ways to estimate pose (line 44)
  - FastAPI serving the built React app over a separate frontend host (line 16)
  - the stateless, no-database design (line 3)

  *Fix:* add an "Alternatives Considered" section with the rejected option and a concrete trade-off for each choice. *Also raised by:* structural-1-1.
- **design-1-2. No risks and mitigations.** Scope: whole document (limits are scattered at lines 33, 50, 51, 85).
  - *Security:* the API has no login (line 3) but accepts arbitrary image uploads (lines 75-76). There are no stated limits on upload size or file type, no protection against oversized or decompression-bomb images, and no CORS policy. GPS and altitude metadata is shown (line 35) with no privacy statement, and nothing says the app is meant for localhost only.
  - *Failure modes:* nothing says what side-view mode does when it finds 0 conductors, or more than 3 (line 40).
  - *Scalability:* CPU-bound OpenCV and RANSAC work runs inside the FastAPI process, with nothing said about concurrency, timeouts or maximum image resolution.

  *Fix:* add a Risks & Mitigations section, and for each risk either give a mitigation or accept it explicitly for a demo. *Also raised by:* structural-1-2.

### Majors

- **design-1-3. No problem statement, goals or non-goals** (lines 1-5). The README doesn't say who the app is for (for example, inspection triage for Vidrona drone surveys) or whether its outputs are meant to be engineering-grade or illustrative. "Demo" is never defined. Non-goals must be inferred (no login, no 3-D clearance, no inclined spans). *Also raised by:* structural-1-3, structural-1-4.
- **design-1-4. No architecture or data-flow description** (lines 3, 16, 37-51, 69-78). The README doesn't say how the components connect. For example: does the frontend call `/api/vectorize`, let the user correct points, then call `/api/calculate`? What carries over between calls, and is any state kept on the server? *Also raised by:* structural-1-5.
- **design-1-5. No accuracy or uncertainty for sag measured from images** (lines 32, 44, 60). Tension is back-calculated as T = wL²/8S, so small sag errors become large tension errors, which then feed the projection to maximum temperature. There are no accuracy figures or error bars. The viewing-angle estimate assumes equal tower heights, which the README doesn't tie to line 85. The vertical scale assumes no perspective distortion when the 4-point correction is skipped.
- **design-1-6. The 35% drone confidence threshold has no stated basis** (line 50). There is no dataset or miss rate. If the threshold is too low, the app shows Clear on conductors it missed, which is a safety-relevant false negative.
- **design-1-7. The phase layout may not fit 11 kV and 33 kV** (lines 5, 63-64). The README assumes vertical phases (B top, R middle, Y bottom), and "both arms" implies a double circuit. Common 11 kV and 33 kV construction uses horizontal or triangular crossarms, where the vertical ratio and the "≤ 0 means crossed" rule don't apply. The supported configurations are never stated.
- **design-1-8. The starting tension state is not specified** (lines 31, 58, 60). T = UTS ÷ FoS is given with no reference temperature or wind state, and the state-change result depends entirely on that. The 50%-of-UTS flag matches FoS = 2, but FoS can be changed, and the README doesn't say whether the flag follows it.
- **design-1-9. Ground clearance rules are incomplete for 220 kV** (line 61). Street clearances are given only "up to 33 kV". The 5.2 + 0.3 × 6 formula is not explained (it is the "0.3 m per 33 kV above 33 kV" rule). No clause numbers or edition years are cited.
- **design-1-10. Severity bands and phase tolerances are unconfirmed, and the scale's direction is unclear** (lines 65, 80-83). The values that decide Critical or Warning are listed as open assumptions. A clearance ratio of exactly 1.0, which is legally compliant, scores severity 4, and the meaning of each level is never defined. The fault-card format is not linked.
- **design-1-11. Tree-check modelling assumptions are not stated** (lines 59, 62-63). The README doesn't say whether maximum-temperature sag and maximum wind are applied at the same time. The design wind pressure has no source. "Years until breach" implies linear, unbounded growth. The tree clearance table has no table or clause reference.

### Nits

- **design-1-12.** The drone states listed on line 33 omit Unverified (line 50).
- **design-1-13.** "Level spans only" (line 85): the README doesn't say whether unequal heights are rejected or silently treated as level.
- **design-1-14.** The ACSR Dog, AAAC and E-modulus values have no source (line 84).
- **design-1-15.** Nothing says how `frontend/dist` is kept in step with the frontend source (line 16).
- **design-1-16.** No Node version is given, and "# 1. Backend" has no step 2 (lines 9-24).
- **design-1-17.** No range of span and sag is given in which the parabolic approximation is acceptable, which matters for long 220 kV spans (line 57).
- **design-1-18.** The 0-90 °C sweep is fixed, and its relation to the user's maximum temperature (line 31) is not explained (line 58).
- **design-1-19.** The sources have no edition, year, clause or link (lines 89-91).

## egm-structural (feature-spec-standard)

**Verdict:** fails the feature-spec standard. None of its five required sections (Problem Statement, Goals & Non-Goals, Proposed Architecture, Alternatives Considered, Risks & Mitigations) is present.

**Passes:** the heading levels are sequential, all tables are well formed, and all code blocks are closed and tagged with a language.

### Blockers

- **structural-1-1.** No Alternatives Considered section (whole document). Same issue as design-1-1.
- **structural-1-2.** No Risks & Mitigations section (whole document; partial content at lines 34, 50, 51, 85). Security, scalability and mitigations are missing. Same issue as design-1-2.

### Majors

- **structural-1-3.** No problem statement (lines 3-5). Same issue as design-1-3.
- **structural-1-4.** No goals or non-goals (line 5 and lines 93-95). "Scope (confirmed)" is a fragment. Examples of missing non-goals: no inclined spans, no other voltages, no 3-D clearance, no persistence or authentication.
- **structural-1-5.** No architecture section (lines 16, 27-51, 69-78). The request path (upload → vision → calculation → result) is never shown end to end, and the modules behind `/api/calculate` are not named. Same issue as design-1-4.
- **structural-1-6.** The sections follow operator order, not spec order (lines 7-25 against 27-67). "Run it" comes before any explanation of the problem or the design.
- **structural-1-7.** "Assumptions to confirm" (lines 80-85) has no owner, link to a risk, or decision path. "Scope (confirmed)" (line 5) also sits awkwardly next to a list of unconfirmed items.

### Nits

- **structural-1-8.** "Three input modes" (lines 27-51) is uneven. Text mode has no method sub-section, line 35 has no heading, and line 44 packs two topics into one paragraph.
- **structural-1-9.** The H3 headings at lines 37 and 46 have no blank line after them.
- **structural-1-10.** "# 1. Backend" is numbered, but there is no step 2 (lines 9-14).
- **structural-1-11.** The bullets in lines 82-85 don't follow one label pattern.
- **structural-1-12.** The URLs at lines 16 and 78 are bare (line 16 is bold).
- **structural-1-13.** The sources (lines 89-91) have no links or document identifiers.
- **structural-1-14.** The phase label is written three ways: "B-R-Y" (line 3), "BRY" (line 5), and "B-R, R-Y, B-Y" (line 64).

## egm-style (no standard)

**Verdict:** changes requested. The README is mostly dry and factual. The findings are about claims stated with too much certainty and about terms a new reader can't resolve.

### Majors

- **style-1-1. "Hard evidence" claims too much** (line 51). Foliage drawn over the wire in a single photo has the same depth problem the README admits elsewhere ("one photo cannot tell beside from behind"). An operator could send a crew out on a "Contact" result. *Fix:* drop "(hard evidence)", for example "(strongest indication available from a single photo)".
- **style-1-2. "Scope (confirmed)" sits beside "Assumptions to confirm"** (line 5 against line 80). The README doesn't say who confirmed the scope. *Fix:* name who confirmed it and when, or drop "(confirmed)". *Also raised by:* structural-1-7.
- **style-1-3. The supported-views caveat is buried** (line 50). The main limit on which drone photos to upload is in step 4 of the algorithm, not where the user decides (the drone row on line 33). *Fix:* move it to the table or a note under it, and drop "yet" or link it to the Roadmap.
- **style-1-4. The conductor data sources are vague** (line 84). "Typical values" and "a utility specification" are vague, while line 91 names TGTRANSCO. *Fix:* name the source, or say plainly that the values are unsourced placeholders.

### Nits

- **style-1-5.** Remove the "1." from "# 1. Backend" (line 10).
- **style-1-6.** "This one command is the whole demo" comes after three commands (line 16). *Fix:* "No Node.js or frontend build is needed to run the demo."
- **style-1-7.** "(as in the brief)": the brief is never introduced (line 57).
- **style-1-8.** "Vidrona fault card format" is not defined; point to the bands on line 83 or link the format (line 65).
- **style-1-9.** "Watch the ratios and severity react" is informal (line 67).
- **style-1-10.** "Carried to the maximum temperature" (line 31): use the same term as line 58, the state-change equation.
- **style-1-11.** "Flagged" (line 60) doesn't say what the user sees, and "35% of it" (line 50) has no measurable unit.
- **style-1-12.** "Told apart … by texture" (line 38) doesn't name the measure.
- **style-1-13.** The same idea is called vegetation clearance, tree clearance and tree check (lines 3, 62-63, 95).

**Keep as is:** the WhatsApp metadata note (line 35), and the arithmetic on line 61.
