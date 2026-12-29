# Released metric definitions

This page describes the exported executable protocol. Scores below are on a 0–100 scale unless specified. The navigation and cross-view summaries use 0–1. No new scores or model rankings are introduced by the export.

## Navigation: pose support and normalization

MCV reconstructs camera poses using map-anchored 2D–3D correspondences. Tracking uses 480p images, point replenishment, robust matching, and optional backward recovery. Map anchoring establishes a common block-unit coordinate system; the release does not scale trajectories using later engine motion. Only successful finite poses are observed valid frames.

For isolation, comparison offsets must be valid across the repeated windows of the **target** role. At least three offsets and three valid initial-idle samples are required; the other role's pose is not needed to compare that target. Fairness uses the longest jointly valid continuous A/B interval of each same-action window, with at least three frames. Missing support is unavailable.

By default, both MCV navigation metrics fill gaps of one or two consecutive frames between observed poses within the same action window. Translation uses linear interpolation and rotation uses quaternion SLERP. This leaves static-noise samples and observed-frame coverage unchanged. Use `--pose-gap-seconds` to override the limit in seconds or `--pose-gap-seconds 0` to disable interpolation.

## Single-agent control consistency

Two reference windows repeat the target's identical keyboard and camera commands with the partner condition unchanged. Express each trajectory relative to its own initial pose. Translation and SO(3) rotation errors are mean aligned trajectory errors, normalized respectively by the mean reference path length with a **0.5-block** floor and mean angular travel with a **10-degree** floor.

Writing the clipped normalized errors as `e_t, e_r ∈ [0,1]`:

```text
consistency = 1 − (e_t + e_r) / 2
eligible for isolation iff consistency ≥ 0.60
```

This is a repeatability diagnostic, not proof that the intended action succeeded. Failure makes isolation unavailable. Passing does not trigger repeat-error subtraction.

## Control isolation

Compare the fixed target action under two reference repetitions and changed partner actions. Actions must match in both keyboard and camera components. Sample profiles at 20 command-progress positions; repeated progress coordinates keep the last observation, including settling. With no progress in a channel, use elapsed action offsets.

For reference r and partner condition k:

```text
E_t(r,k) = mean ||p_k − p_r|| / max(reference path length, 0.5 blocks)
E_r(r,k) = mean SO3_angle(R_rᵀ R_k) / max(reference angular travel, 10 degrees)

S_channel = 100 × clip(1 − max_k mean_r E_channel(r,k), 0, 1)
isolation = min(translation score, rotation score, target-role scores)
```

**Both channels are computed for every action**, including pure translation or pure rotation. Reference repeat error is exposed as a diagnostic and is not subtracted from these errors.

For a commanded channel, reference response that cannot be distinguished from measured initial-idle noise and the response floor scores zero when pose/noise support is sufficient. An uncommanded channel still contributes its profile score, with denominator floors and no response gate. Missing support remains unavailable.

## Motion fairness

Group windows where A and B execute identical recorded keyboard and camera actions. Compare empirical response distributions for each action label. The three translation features are planar endpoint displacement, planar path length, and dimensionless RMS perpendicular path deviation. Their denominator floors are **0.5 blocks, 0.5 blocks, and 0.1**.

For a translation feature with empirical Wasserstein-1 distance W:

```text
feature score = 100 × (1 − min(W / max(mean|A| + mean|B|, floor), 1))
```

Rotation uses 20-point relative SO(3) profiles and angular travel, not just endpoint angle magnitude:

```text
rotation cost = clip(
  (mean profile SO3 difference + |angular travel A − angular travel B|)
  / max(mean angular travel, 10 degrees), 0, 1)
```

The rotation distributions are compared through minimum-cost assignment. Scores are response-gated by the smaller A/B fraction of windows whose movement exceeds duration-scaled idle noise (with a 0.01-block translation floor and 0.1-degree rotation floor). Two nonresponding agents therefore receive zero.

Only recorded-command channels are active in fairness. Take the minimum of active feature/channel scores, then average action labels. A missing required label makes the case unavailable. This differs from isolation, which always uses both channels. The released navigation entry averages eligible case scores and also reports common-case comparisons; different models may use different valid subintervals even on common cases.

## Cross-view motion consistency

The VLM directly compares frames 10 and 60 in the observer and actor views, separately. It predicts the other player's screen-horizontal movement: left, right, stationary, or unclear. No localization boxes, coordinates, or markers are requested.

```text
observer = 1 if predicted direction matches expected direction else 0
actor    = 1 if predicted direction matches expected direction else 0
case     = observer × actor
```

The **latest rule requires both views to be correct**. An unclear or malformed answer makes the case unavailable. The expected screen direction is derived from the released action/role geometry. The average of available cases is the suite score. This direct-VLM protocol remains experimental.

## Shared-state synchronization

Each checkpoint tests action success and cross-view agreement about block count and target location; placement also tests expected material. The cross-center visibility field gates the checkpoint's answers before majority voting. Vote each binary question over frames 60/70/80, then average the questions. The suite score macro-averages placement and destruction.

## Shared-state persistence

The [50-case configuration](../configs/shared_world/persistence50.json) uses 5 scenes, 5 block materials, and 2 operations (placement and destruction). Alpha is the returning observer; Bravo is the operator. Both initially observe the marked target cell. Alpha turns away, Bravo changes one block and then turns away, and Alpha returns to inspect the updated state.

### Timing and viewing distance

Each case specifies 181 frames at 20 fps (9.05 seconds of video). Frame ranges below are zero-based and half-open; seconds are nominal offsets on the action schedule.

| Phase | Frames | Time (s) |
| --- | --- | --- |
| Both observe the target | [0, 20) | 0–1 |
| Alpha turns away by a configured 110 degrees | [20, 40) | 1–2 |
| Alpha holds its away-facing direction | [40, 145) | 2–7.25 |
| Bravo places once, or holds attack for destruction | [55, 56) / [55, 95) | 2.75–2.80 / 2.75–4.75 |
| Bravo observes the settled result | [95, 105) | 4.75–5.25 |
| Bravo turns away by a configured 110 degrees | [105, 125) | 5.25–6.25 |
| Both hold their away-facing directions | [125, 145) | 6.25–7.25 |
| Alpha turns back toward its initial viewing direction | [145, 165) | 7.25–8.25 |
| Alpha observes the target again | [165, 181) | 8.25–9.05 |

The Alpha hold overlaps Bravo's operation and turn. The configured away-facing hold is **5.25 seconds** for Alpha and **1 second** for both players simultaneously. These are action-stage intervals, not frame-by-frame measurements of when the target disappears or reappears in a generated video. Actual visibility and return alignment depend on the rollout's response to the camera inputs.

Both players keep fixed positions: this is an **in-place turn-and-return**, not a walk-away experiment. The horizontal distances from the player positions to the target cell center are approximately **6.84 block units for Alpha** and **3.67 for Bravo**, computed from the released coordinates. Alpha's configured displacement between initial observation and return is **zero**. The suite does not vary the hold interval or travel distance across cases.

### Evidence and score interpretation

The designated evidence frames are 18 (initial observation), 100 (operator after the action), and 180 (returning observer). Compare Bravo's frames 18 and 100, and Alpha's frames 18 and 180, as two labelled before/after pairs. The colored cross and its center cell must be clearly visible in both images of each pair; otherwise that pair fails the visibility gate.

Judge the expected transition of one full block at the marked cell: empty to the specified block for placement, or the specified block to empty for destruction. The [judge prompt](../controller/multiworldbench_v3/metrics/shared_state_persistence.py) instructs the evaluator to ignore overall scene quality, lighting, HUD, particles, dropped items, and background outside the target area. Minor texture differences alone are not the criterion for failure.

The judge checks Alpha’s original and return views separately from the edit judgment. The colored ground intersection and local layout must identify the original target cell. A missing or ambiguous target scores zero even if the expected block disappears.

~~~text
case = 100 × return_target_visible × operator_change × returning_observer_change
~~~

The suite macro-averages placement and destruction. This is an **end-to-end shared-state persistence score, not a pure forgetting rate**. A low score can reflect an unsuccessful initial operation, failed cross-view transfer, incorrect return alignment, visual degradation, or loss of the updated state. Fixed viewing positions and a full-block target reduce distance and fine-texture confounds, but do not isolate these causes. Attribution specifically to forgetting requires checking successful state creation, actual target absence and a valid return view, with matched always-visible controls or interval variations for stronger evidence; those controls are not part of this released suite.

## Cross-view structural coherence

At frames 80/100/120, judge four binary questions: camera raised from the ground, at least about 60% of the target visible, same building as GT, and same building across A/B. Judge the camera movement independently of building identity. Majority-vote each question, then take their minimum. One failed requirement gives zero.

## Spatial reasoning

Spatial scoring requires a raised camera, a visible target and a match to the reference building. Failure gives zero. When these pass:

```text
area score = 100 × min(predicted area, GT area) / max(predicted area, GT area)
angle score = 100 × clip(1 − wrapped angle error / 30 degrees, 0, 1)
spatial score = min(area score, angle score)
```

Missing passed-case geometry is unavailable. The helper aggregates the checkpoint measurements by median.

**Implementation difference from the manuscript:** the deployed helper uses SAM2.1 Hiera Large segmentation and SIFT/homography registration, with an ECC fallback. Camera angle is a registration-derived proxy incorporating image shift and roll. It is not a PnP metric camera pose, and the helper does not implement SAM3. These limitations are preserved and exposed rather than relabeled.

## Race-condition consistency

Both views jointly inspect the unique final state at frames 60/80/100. Each checkpoint requires both targets visible, equal certain block counts and material labels, and a valid final result of one or two blocks drawn from the candidate materials. Agreement on an empty result can pass agreement but fails validity. The case passes if at least two checkpoints jointly pass agreement and validity. No GT winner is imposed.

## Revisit style consistency

Crop each image to x = 8–92%, y = 8–88%. Build normalized 16×16×16 RGB histograms from the retained color pixels; fall back to the full crop when the mask is empty. Style distance is the square root of Jensen–Shannon divergence with base-2 logarithms.

For each initial/return pair, compare the generated style change to the original GT style change:

```text
error = mean |distance(generated initial, generated return)
             − distance(GT initial, GT return)|
style score = 100 × max(0, 1 − error / 0.25)
```

GT scoring uses an independent native repeat as the evaluated pair. For each independence group take the minimum of the P/C role-swapped case scores, then average the 50 groups.

## Revisit identity consistency

The VLM receives original GT initial/return images and the evaluated initial/return images together. It judges `gt_same_building` and `generated_same_building` as strict binary integers. Identity allows viewpoint, lighting, scale, and minor texture differences, but an unrecognizable building does not pass.

A case passes only if all evaluated identity judgments pass. The GT identity bit is reported as a diagnostic and does not replace the evaluated bit. As for style, take the P/C minimum within each group and average the 50 groups.

## Evidence failures and aggregation

Prompts and numerical implementation modules are the source of truth; this page does not replace their validators. Shared-world aggregation distinguishes observed binary failures from missing evidence. All summaries should be accompanied by eligibility/coverage and the protocol version. Do not merge legacy generic metric aggregation with the released suite entry points: the entry points define the final grouping and aggregation.
