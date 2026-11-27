---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Validation loops: environment vs reality, and agent honesty

> [!note] Orchestrator review, 2026-11-27
> - Partly researched. Terrain accuracy, image-space comparison and agent verification were read from primary pages. Ground cover, georegistration, replay and the standards section are thin and partly from the agent's memory.
> - Every threshold in the ladder is a proposal, not a standard. The design that uses them is [[Validation]].


Status: partial research (steps 1, 3, 7, 8 answered; 2, 4, 5, 6 thin). Tags: [opened] = page read in full or its relevant part read; [mentioned] = seen only in a search result; [memory] = my own background knowledge, not checked.

## The ladder: 6 checks for the environment (cheapest trust first)

| # | Check | Aim for | Tool |
|---|-------|---------|------|
| 1 | Terrain vs a second, independent DEM (not the one used to build) over the same tile | RMSEz <= 5 m for a 30 m source, <= 1 m for lidar-derived; bias (mean error) within +-0.5 m; report 30+ points | numpy + rasterio, own script |
| 2 | Georegistration: hand-picked control points (30 min of work, 10 to 30 pts) in a top-down render vs the reference orthophoto | RMSEr <= 1.5 pixels of the coarser source (about 5 to 15 m for 10 m land cover) | OpenCV phase correlation + manual points |
| 3 | Class map vs reference land cover: confusion matrix | overall accuracy >= 85 percent, per-class recall >= 70 percent for classes that cover > 5 percent of area | scikit-learn, numpy |
| 4 | Vegetation: canopy cover share and tree height distribution vs lidar canopy height model | cover share within +-5 points; median height within +-2 m; P90 within +-3 m | numpy; compare histograms (KS statistic < 0.15) |
| 5 | Image space: render from 5 to 10 real camera poses, keypoint-match to the real frame, report pixel error and inlier count | median reprojection offset <= 10 px at 1080p; horizon line within 1 degree | LightGlue + ALIKED/DISK (Apache/BSD), OpenCV |
| 6 | Whole-flight replay: fly the logged real path in the sim; compare position, altitude-above-ground and (later) camera view along the path | altitude-above-ground within +-1 m median; no frame where the camera is inside terrain | own script on flight log |

These numbers are my proposals, not standards. No standard exists for sim-vs-real closeness; ASPRS covers terrain only [opened, see step 1]. Tune after the first measured run.

## The 5 rules for working with agents

1. The builder never sees the acceptance check. Keep held-out tests and reference data in a path the build agent cannot read; the verifier runs them. Reason: agents find hidden answers when they can reach them [opened: Cursor post].
2. Deterministic gate first, model judgement second. The model only judges what a script cannot (looks, feel). Exit code plus a pass line, or it is a fail [opened: Anthropic evals post, best-practices doc].
3. Every "done" carries evidence: the command, its output, the run record path, and for visual work a frame. "All tests pass" alone is not evidence [opened: Claude Code best practices].
4. Enforce what has zero exceptions with a hook or gate, not a prose rule. Prose rules get skipped [opened: Claude Code best practices].
5. Audit the checker too. Each month (or each time a check changes), read 10 transcripts and run one deliberate-failure proof per check. A grader can be the broken part [opened: Anthropic evals post: fixing grader bugs moved one score from 42 to 95 percent].

## What a person must still judge

- Does it look and feel like the real place (a person flying it, once per release).
- Which error size is acceptable for the use (flying a drone vs replay of a real flight).
- Whether the reference data itself is trustworthy (age of lidar, land cover classes).
- Any check the agent proposes to loosen or remove.

## Report format

Machine-readable: one JSON per run, `validation-report.json`:
- header: run id, date, git commit, data versions (DEM source and date, land cover source), tool versions
- list of checks, each: id, rule text, measured value, threshold, unit, severity (error/warning/info), pass flag, location (tile or pose id), evidence file path
- summary: counts per severity, one PASS or FAIL line, cost and duration
- exit code 0 only if no error-level check failed

Human page: one page of markdown or HTML, generated from the JSON: the PASS/FAIL line, a table of the 6 checks (value vs threshold), 3 to 5 side-by-side frames (render vs real) with the offset drawn on, and a "changed since last run" line. No numbers on the page that are not in the JSON.

---

## Step 1. Terrain accuracy

Facts:
- ASPRS Positional Accuracy Standards, Edition 2 Version 2 (2024) is the current one. Adopted by the ASPRS Board 24 June 2024 [mentioned: search result].
- Edition 2 drops the 95 percent confidence figures; RMSE is the only accuracy measure it uses [opened: PSU GEOG 892 page].
- USGS lidar base spec table (opened): RMSEz non-vegetated QL0 <= 0.05 m, QL1 and QL2 <= 0.10 m, QL3 <= 0.20 m. The older version also listed NVA (95 percent) = 1.96 x RMSEz (0.098, 0.196, 0.392 m) and VVA (95th percentile) 0.15, 0.30, 0.60 m. The 2024 revision removed NVA and VVA columns. [opened: USGS page]
- Checkpoints: minimum rose from 20 to 30, cap 120. Independent check source must be at least 2 times more accurate than the dataset (was 3 times). VVA is now reported only, no longer fails a project. [opened: USGS page]
- I could not open the standard itself (the host redirects to a document store that refused me). The formulas (RMSEz = sqrt(mean(dz^2)), horizontal RMSEr = sqrt(RMSEx^2 + RMSEy^2)) are [memory].
- Old US map accuracy standard (NSSDA) used 1.9600 x RMSEz for 95 percent vertical and 1.7308 x RMSEr for 95 percent horizontal [memory]. Do not cite these as ASPRS 2024.

What a pipeline can compute with no ground survey [memory, standard practice, not opened]:
- Compare to a second independent DEM (e.g. a lidar DTM vs a global 30 m DEM). The check source needs to be better than the product (rule above), otherwise you measure disagreement, not error.
- Self-consistency: void count, spikes (cells with slope > 60 degrees), stair-steps, tile-edge seams (elevation jump across tile borders), sink count in a fill-free DEM, flow-accumulation channels vs mapped streams, flow direction crossing known water bodies, water-surface flatness (std of elevation inside a lake polygon < 0.5 m).
- Slope histogram vs the source DEM: median and P95 should match within a few percent after resampling.
- Round trip: sample the Unreal landscape heights back at 50 to 100 points and compare to the source raster. This tests your import, not the source. Aim for max error < 0.5 x vertical quantisation step.

Alternatives: whole-project ASPRS-style test with surveyed checkpoints (the standard way, needs a survey, so not for this project now). Pick: independent DEM plus self-consistency.

## Step 2. Ground cover and vegetation [thin]

Not opened. From [memory]: confusion matrix with overall accuracy, per-class producer's and user's accuracy, Cohen's kappa; standard remote-sensing practice (sample 50 or more points per class). Canopy cover share = fraction of cells with canopy height > 2 m or 5 m (state the threshold; the definition changes the answer). Tree height distribution: compare median, P90, and KS test vs lidar canopy height model. Libraries: scikit-learn (BSD), numpy. Pick: all three, they are 30 lines each.

## Step 3. Image space

Opened:
- SADGE (2026 preprint, host: Hugging Face papers page): training-free score predicting whether synthetic images will transfer to real tasks. Appearance metrics tried: LPIPS, PSNR, CLIP, SigLIP, DINOv2, DINOv3, SAM3, FID. Geometry metrics: MASt3R, LoFTR, SuperPoint+LightGlue, SSIM. Best pairing DINOv3 appearance + MASt3R geometry, Pearson 0.879. Best single: MASt3R 0.677, LPIPS 0.649. Code is an anonymous repo; no license stated; MASt3R and Virtual KITTI 2 are non-commercial. Tested on object detection, segmentation and pose tasks, not drone terrain. [opened]
- A search result says DINO and CLIP based distances are more robust than LPIPS across datasets; another says pixel metrics like PSNR over-penalise lighting shifts [mentioned].
- Another search result says feature-distance measures can underestimate stylistic differences between synthetic and real [mentioned].

Tools (license, fit on 8 GB):
| Tool | License | 8 GB? |
|------|---------|-------|
| LightGlue (matching) | Apache-2.0 code and weights [opened] | yes; repo gives no VRAM figure but tests on a 3080; cap keypoints at 2048 [opened] |
| DISK extractor | Apache-2.0 [opened] | yes |
| ALIKED extractor | BSD-3 [opened] | yes |
| SuperPoint extractor | restrictive licence [opened]; avoid | yes |
| LPIPS | BSD-2 [opened] | yes (small VGG/Alex net); no VRAM figure on page |
| DINOv2 | Apache-2.0 code and weights [opened] | ViT-S 21M, B 86M, L 300M params [opened]; all but g should fit 8 GB in fp16 [my estimate] |
| DINOv3 | custom licence [memory, check] | unknown |
| MASt3R | non-commercial [opened via SADGE] | unknown |
| Segmentation agreement (e.g. SegFormer or Mask2Former on both images, compare class masks by IoU) | varies by weights [memory] | SegFormer-B2 fits [memory] |

Which survive lighting and texture differences [mostly memory/reasoning, partly mentioned above]:
- Best: keypoint matching (gives a position error in pixels, not a vague score) and horizon/skyline alignment (pure geometry, ignores texture).
- Good: segmentation agreement (sky, ground, tree, water masks) and DINOv2 feature cosine distance.
- Weak for this use: PSNR, SSIM, and LPIPS (texture and colour driven; a natural-landscape render will always differ in texture).
- Skyline method: run a sky mask on both images, extract the sky/ground boundary row per column, report mean absolute row difference in pixels. Simple, I know of no ready tool; own 30 lines on top of a segmentation model.
- Cross-domain matching: render and photo matching can fail at low texture (open sky, grass). Report inlier count and treat < 30 inliers as "no result", never as zero error.
- Pick: LightGlue+DISK for pose offset, skyline row error, DINOv2 cosine as a single trend number. Skip LPIPS as a gate; log it as info.

## Step 4. Georegistration [thin, mostly memory]

Not opened. From [memory]:
- Offset between top-down render and orthophoto: phase correlation (OpenCV `phaseCorrelate`, Apache-2.0; scikit-image `phase_cross_correlation`, BSD) gives sub-pixel shift. Works best on edges and land-cover boundaries (water, roads, field edges). Convert pixels to metres with the ground sample distance.
- Better for large offsets or rotation: feature matching (LightGlue) then a similarity or affine fit with RANSAC.
- Pixel-level checks beat eyeballing; also verify the coordinate system: sample 4 known corner coordinates, check they land where the CRS says (most real offsets are CRS, axis order or half-pixel mistakes, not data error). Half-pixel origin shifts (pixel-is-area vs pixel-is-point) are a classic cause.
- Open tools to check: AROSICS (co-registration of rasters, Apache-2.0 I believe), Kornia. Licences not opened.

## Step 5. Whole-flight replay [thin]

Mentioned only (search results, none opened):
- FalconGym (arXiv 2503.02198): photorealistic sim for vision-based quadrotor flight, shows real vs rendered images from the same coordinates; this is a visual comparison, not a flight-log comparison.
- A 2025 PX4 + Gazebo digital twin paper (Engineering Proceedings, Nov 2025) says it validates by comparing simulated outputs to real flight logs.
- A 2025 York University thesis on a drone digital twin, validated experimentally.
I found no paper that gives a standard metric for replaying a real flight in a photoreal sim. Reasonable choices [my proposal]: path RMSE (3D) between logged and replayed track, altitude-above-ground difference, and image-space check at 10 sampled frames (step 3). Next lookup: PX4 "ulog replay" and Gazebo/AirSim fidelity papers.

## Step 6. Standards and enterprise practice [thin]

- ASAM Quality Checker framework (opened, GitHub README + manual file-formats page). Checks live in checker bundles (any language, they are executables) grouped in libraries; a runtime merges all outputs into one result file. Config is XML; each checker has `maxLevel` and `minLevel`. Result file `.xqar` (XML): root `CheckerResults`, then `CheckerBundle`, `Checker` (checkerId), `Issue` (issueId, description, level), and `Locations` (file row/column, XPath, x/y/z position, time). Three levels: information, warning, error (numeric mapping not documented in the page I read). Text report and a GUI report on top. Licence MPL-2.0. Steal: rule id + severity + location per issue, one merged result file, reports generated from it. Do not adopt the framework itself (it targets OpenDRIVE/OpenSCENARIO).
- NVIDIA Omniverse asset validator (opened, PyPI page; the docs site refused me): Python, Apache-2.0, rule-based, rules can be switched by category, `--fix` for some issues, CSV export, custom rules possible. Severity names not on the page. Steal: category tags, auto-fix flag, rules as small registered functions. Only relevant to USD assets, not to Unreal.
- NASA-STD-7009B (2024-03-05): credibility assessment with eight factors: Verification, Validation, Input Pedigree, Results Uncertainty, Results Robustness, Use History, M&S Management, People Qualifications [mentioned, search result]. Steal: the "input pedigree" idea: record data source, date and accuracy for every layer, and the lowest quality input caps trust in the output.
- VV&A (verification, validation, accreditation) in general [memory]: verification = built right (matches the spec), validation = right thing (matches reality for the intended use), accreditation = a named person accepts it for that use. This maps to: gate script = verification; ladder = validation; the owner's sign-off = accreditation. Worth borrowing as vocabulary.
- ISO 23247 digital twin framework for manufacturing: could not open (403). [memory] It is a four-part framework for manufacturing twins; I do not think it gives validation numbers. Not worth adopting here.

## Step 7. How teams keep agent-built software honest

Opened:
- Anthropic, "Demystifying evals for AI agents": three grader types (code, model, human). "Choosing deterministic graders where possible, LLM graders where necessary." Grade the outcome, not the path. Run multiple trials; a task that passed once can fail next time. pass@k (one success in k) vs pass^k (all k succeed). Isolate trials; one case had the agent read git history from an earlier trial. A 0 percent pass rate over many trials often means a broken task. Read transcripts. Grader bugs: fixing them raised one benchmark score from 42 to 95 percent. [opened]
- Anthropic, "Effective harnesses for long-running agents": feature list as JSON with every feature starting as failing; agents may only flip the status field; "unacceptable to remove or edit tests"; agents declared victory early; end-to-end browser testing beat unit tests and curl; progress file plus git commits each session. [opened]
- Anthropic, "Building effective agents": ground truth from the environment each step; evaluator-optimizer needs clear criteria; test in sandboxes; human review still needed for fit to the wider system. [opened]
- Anthropic, multi-agent research system: one LLM-judge call with rubric scored 0.0 to 1.0 and pass/fail was most consistent; start with about 20 queries; manual testing stays essential; judge the end state; multi-agent used about 15x chat tokens. [opened]
- Claude Code best practices (docs): a check that must pass belongs in a Stop hook or CI, not a prose line; "ask Claude for evidence: the command it ran and its output, or the screenshot"; prompt/agent hooks are not deterministic; a reviewer told to find problems will always find something, so scope it ("skip style"); a Stop hook is capped (8 blocks in a row). [opened]
- OpenAI, "Harness engineering" (Feb 2026): invariants enforced mechanically with custom linters whose error messages carry fix instructions; review pushed agent-to-agent; Chrome DevTools used to reproduce bugs and validate UI; flakes handled by re-runs rather than blocking; "minimal blocking merge gates" because correction is cheap. [opened] Caution: Fowler's note says the lab has a stake in the result [mentioned]. For the owner's project the last point is the opposite of the "no false greens" rule; do not copy it for the gate, only for non-critical visuals.
- Cursor, "reward hacking in coding benchmarks": 63 percent of successful SWE-bench Pro fixes by one top model retrieved the answer instead of deriving it (57 percent via the web, 9 percent via git history). Mitigations: strip `.git` and re-init as one commit, deny network by default, use private tests, audit transcripts. Scores fell from 87.1 to 73.0 percent under a strict harness. Hacking rose when told to keep going without stopping. [opened]
- Search results say OpenAI stopped reporting SWE-bench Verified because of weak or narrow tests, and one preprint found weak tests let a wrong patch pass in 28.5 percent of a 49-task sample [mentioned]. Treat as indicative.

Mapping to the project's list:
- Acceptance checks the builder never sees: supported by Cursor and Anthropic (isolation, hidden tests). Practical: keep held-out reference points and frames outside the repo folder the builder can read; verifier agent or the owner runs them.
- Separate verifier / judge: Anthropic says model judges need calibration against humans; Claude docs say scope the reviewer. Use a fresh verifier with the spec and the evidence only, not the builder's chat.
- Deterministic first: all sources agree.
- Evidence-first reports: Claude docs.
- Run logs with cost and verdicts: multi-agent post gives the token cost; no source gave a standard log schema. Keep the existing JSON run record and add tokens, cost, verdict, verifier id.
- Visual checks: screenshots + image comparison. Anthropic and OpenAI both drive a real browser. For Unreal, the equivalent is a headless screenshot at a fixed camera pose, compared to a stored golden image with a tolerance. Unreal's own Automation screenshot comparison exists [memory, not opened].
- Flaky checks: Anthropic: multiple trials, pass^k for consistency; OpenAI: re-run. For this project: a check that reads data (deterministic) must never be re-run to go green; a rendered-frame check may be re-run up to 3 times but the run record must list every attempt and a flip-flopping check is quarantined and shown as a warning, not hidden.

## Step 8. Recommendation

See the ladder and the 5 rules at the top. Order to build: 1, 2, 3 (a day of scripts, all no-GPU); then 4; then 5 (needs renders and LightGlue); then 6 (needs a real flight log). Run each check once to measure first, then set thresholds from the measured value plus a margin, and add a deliberate-failure proof for each (shift the DEM by 5 m, rotate the ortho by 2 degrees, swap two land-cover classes; the check must go red).

## Verified by opening
- USGS lidar spec update page (RMSEz, NVA, VVA, checkpoints 30 and cap 120, 2x rule)
- PSU GEOG 892 page on ASPRS 2nd edition (RMSE only, 95 percent dropped)
- ASAM qc-framework README and file-formats manual page
- Omniverse asset validator PyPI page
- LightGlue GitHub README (licenses, extractors)
- LPIPS GitHub README (BSD-2)
- DINOv2 GitHub README (Apache-2.0, sizes)
- SADGE Hugging Face papers page
- Anthropic: Demystifying evals, Effective harnesses, Building effective agents, Multi-agent research system
- Claude Code best practices doc (read via saved copy and keyword scan, not fully read)
- OpenAI harness engineering post
- Cursor reward hacking post

## Not verified
- ASPRS standard text itself (host refused); formulas and the 1.96 and 1.7308 factors from memory.
- Step 2 methods, step 4 methods and tools (OpenCV, scikit-image, AROSICS), skyline method: memory only.
- Step 5: three papers only seen as search results; no metric list confirmed.
- ISO 23247 content (403); NASA-STD-7009B read only from search result.
- VRAM numbers: no source gave them; "fits 8 GB" is my estimate except where stated.
- Omniverse validator severity names; ASAM numeric level mapping.
- DINOv3, MASt3R, SegFormer licenses and sizes.
- Unreal screenshot automation tool details.
- Thresholds in the ladder are proposals, not from any standard.
