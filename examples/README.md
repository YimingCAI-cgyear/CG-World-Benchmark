# Qualitative examples

Illustrative examples for the three task families. They show the form of each item and the
supervision it uses; no model scores are reported here.

## Scene understanding

| Metric distance | Person-centric orientation |
| --- | --- |
| ![Metric distance](../assets/img/spatial/metric_distance.jpg) | ![Person view](../assets/img/spatial/person_view.jpg) |
| Two pedestrians A and B; ground-truth distance 1.41 m, computed from 4D geometry | Is the 4th pedestrian to the left or right of the leftmost pedestrian, in that person's own frame? Ground truth: left |

Both items use scene geometry as supervision: the metric item from 4D positions, the
orientation item from the pedestrian's own heading rather than image left and right.

Fluid-related items are included in this family. Their ground truth comes from audited particle
simulations:

| Cup liquid column, frame 24 | Level rise, frame 24 relative to frame 1 |
| --- | --- |
| ![Liquid column](../assets/img/fluid/cup_poster.png) | ![Level rise](../assets/img/fluid/fill_rise.png) |
| Thickness along gravity: 1.33 cm, from the 5th–95th percentile particle span | Rise relative to frame 1: 0.72 cm; orange line marks the frame-1 level |

## Conditioned video generation

![Video generation sample](../assets/img/video_gen/sample.jpg)

Given the observed frame and a set of conditions — in this example metric depth, instance mask, and
camera pose from the production data — the task is to generate subsequent frames. Conditions are
rendered from the scene state rather than estimated from the image; geometry is one kind of
condition, and physical parameters, text, and other signals can serve as conditions as well.

## Action prediction

![Action prediction](../assets/img/action/trajectory.jpg)

Root motion over a 170-frame clip: observed frames 1–85 (green) and future frames 86–170 (orange),
derived from the per-frame object poses. The root trajectory is one component of the full-body
target; per-joint poses of the character skeleton are predicted over the same window but are not
drawn here.
