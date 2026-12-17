# CG-World Benchmark

[**📄 Paper**](https://arxiv.org/abs/2607.26452) | [**🗂️ Dataset**](https://github.com/YimingCAI-cgyear/CG-World-Dataset) | [**🤗 Benchmark Data**](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark) | [**🤖 Application**](https://github.com/YimingCAI-cgyear/CG-World-Bumi-Motion-Tracking) | [**中文版**](readme_zh.md)

*The benchmark part of [CG-World: A Large-Scale World-State Dataset for World Model Research](https://arxiv.org/abs/2607.26452).*

## Overview

CG-World consists of three parts: **a protocol, a dataset, and a benchmark**. The protocol defines how world states, observations, actions, and intervention branches are represented and verified. The dataset instantiates the protocol on industrial computer-graphics production projects. The benchmark defines evaluation tasks, data splits, metrics, and reference baselines on a specific subset of the dataset.

This repository corresponds to the benchmark part. For the protocol and the full dataset, please refer to the paper.

CG-World Benchmark aims to evaluate whether a model can recover, understand, and predict the explicit world state of a scene from cinematic footage. Its core characteristic is that verifiable evaluation ground truth is built from actual records of the production process — including scene geometry, rendered conditions, per-frame object states, and character skeletal states — rather than relying on the evaluated model or other models to make subjective judgments about predictions.

The benchmark covers three task families: **scene understanding, geometry-conditioned video generation, and multi-step action prediction**, which respectively examine the model's understanding of spatial state, its adherence to geometric conditions, and its ability to predict future dynamic state.

## Benchmark at a glance

| Task family | Input | Prediction target | Ground truth | Metric |
| --- | --- | --- | --- | --- |
| Scene understanding | Video frame, camera parameters, and task question | Entity localization, spatial relations, scene layout, person-centric orientation, metric distance, cross-frame identity, future trajectory, and fluid physical quantities | 4D scene geometry, per-frame object state, and audited particle simulations | IoU, exact match, balanced accuracy, absolute error, displacement error |
| Geometry-conditioned video generation | First frame, metric depth, instance mask, and camera pose | Subsequent video frames under the given geometric conditions | Rendered frames paired exactly with the input conditions | LPIPS, FVD |
| Multi-step action prediction | Observation history, with task instruction where applicable | Future full-body motion, including root trajectory and per-joint poses | Per-frame skeletal state and root motion in production animation | MPJPE, root displacement error, joint rotation error |

## Task definitions

### 1. Scene Understanding

This task family evaluates a model's ability to recover the spatial state of a scene from cinematic footage, understand relations between entities, and infer dynamic changes in the scene. It contains two groups of tasks: geometric understanding and fluid understanding.

**1.1 Geometric Understanding**

Six task types:

- **Object Localization**: given a target entity, predict its 2D bounding box in the image.
- **Spatial Relations & Layout**: judge spatial relations such as left/right, near/far, and front/behind between entities.
- **Egocentric Spatial Relations**: using the person's own heading as the reference, judge the spatial position of other entities relative to that person, rather than judging in image coordinates.
- **Metric Distance**: predict the actual spatial distance between entities in meters.
- **Cross-frame Tracking**: identify and localize the specified entity in later frames, maintaining identity consistency across frames.
- **Future Trajectory Prediction**: predict the entity's future motion path and spatial position from the current scene state.

**Ground truth and evaluation.**

Ground truth is computed jointly from the 4D scene state and the delivery camera parameters, using entity world coordinates, per-frame object poses, and calibrated camera intrinsics and extrinsics.

Different tasks use corresponding metrics:

- Bounding-box localization: IoU measures the overlap between the predicted and ground-truth boxes.
- Spatial relations and egocentric spatial relations: exact match; for binary classification tasks, balanced accuracy is additionally reported.
- Metric distance: absolute error, with a preset tolerance used to decide whether the prediction is correct.
- Cross-frame tracking: IoU measures the match between the predicted box and the corresponding ground-truth box.
- Future trajectory: displacement error between predicted and ground-truth waypoints.

**1.2 Fluid Understanding**

This group evaluates a model's quantitative understanding of liquid state and its dynamic changes, and contains three types of questions:

- **Liquid-column thickness**: predict the thickness of the liquid column inside a container, in centimeters.
- **Liquid-level change**: compute the rise or fall of the liquid level relative to a specified reference frame.
- **Visible-stream event**: judge whether a visible liquid stream exists between two containers.

**Ground truth and evaluation.**

Fluid ground truth comes from audited particle simulations. Numerical questions must pass four physical admissibility checks to ensure the simulation results have reliable physical consistency; visible-stream events are reviewed and signed off by human reviewers.

Numerical tasks are evaluated by absolute error in centimeters, with a preset tolerance used to decide whether a prediction is correct. Visible-stream tasks use exact match; for binary questions, balanced accuracy is additionally reported.

### 2. Geometry-conditioned Video Generation

This task family evaluates a model's ability to generate subsequent video frames that follow the specified scene structure and camera motion, given explicit geometric conditions.

**Input conditions.**

The model receives the observed frame and three types of geometric conditions. All conditions come directly from scene-state records of the production process, rather than being estimated by a model from the image:

- **Metric Depth**: rendered directly from the scene geometry, with real scale.
- **Instance Masks**: rasterized from scene entities, preserving instance-level segmentation information.
- **Camera Poses**: obtained from camera records and calibration in the production process, providing per-frame camera-space transforms.

**Ground truth and evaluation.**

The prediction target is the actual rendered result of subsequent frames of the same shot, paired frame by frame with the input observed frame and its geometric conditions.

Because depth, instance masks, and camera poses come from production records rather than being estimated by the evaluated model, this task can independently evaluate the model's ability to generate scene structure, object motion, and viewpoint changes under fixed geometric conditions, avoiding mixing condition-estimation error into video-generation quality evaluation.

Generated results are scored with the following metrics:

- **LPIPS**: perceptual difference between generated frames and ground-truth frames.
- **FVD**: difference between the spatiotemporal feature distributions of generated video and real video.

### 3. Multi-step Action Prediction

This task family evaluates a model's ability to predict the character's future continuous motion state from historical observations and task instructions, focusing on long-horizon motion prediction rather than single-frame pose estimation.

**Input.**

The model receives a sequence of historical observations, optionally accompanied by a task instruction that specifies the action or behavioral target the character should perform.

**Prediction target.**

Future motion consists of two related parts:

- **Root Trajectory**: the continuous motion trajectory of the character's root node in world coordinates, in meters.
- **Per-joint Pose**: per-frame joint poses of the character skeleton, with 94 joints covering fine-grained structures such as the five-finger joints.

**Ground truth and evaluation.**

Prediction ground truth comes from per-frame skeletal state and root-motion data recorded during production, covering a fixed future time window rather than a single target frame.

Evaluation metrics:

- **MPJPE (Mean Per Joint Position Error)**: average error between predicted and ground-truth joint positions.
- **Root Displacement Error**: error between the predicted and true displacement of the character root.
- **Joint Rotation Error**: angular error between predicted and true joint rotations, in degrees.

By evaluating both root trajectory and per-joint poses, this task measures the model's ability to predict the character's dynamic state at both the global-motion and local-limb levels.

## Related Benchmarks

The table compares CG-World with three representative world-model benchmarks in terms of observation input, geometric state, dynamic state, physical understanding, and evaluation mechanism.

| Evaluation dimension | WorldModelBench | WorldScore | WorldLens | CG-World Benchmark |
| --- | --- | --- | --- | --- |
| Image / video observation | ✅ | ✅ | ✅ | ✅ |
| Text prompt / task instruction | ✅ | ✅ | ✅ | ✅ |
| Camera parameters / trajectory | ❌ | ✅ Camera trajectory control | △ Multi-view and novel-view evaluation | ✅ Intrinsics and per-frame pose |
| Depth information | ❌ | △ SLAM-estimated depth | △ Model-estimated depth | ✅ Metric depth ground truth |
| 3D boxes and object detection | ❌ | ❌ | ✅ 3D object detection | ✅ 3D bounding-box ground truth |
| Object tracking and instance identity | ❌ | ❌ | ✅ 3D multi-object tracking | ✅ Cross-frame instance ID |
| 3D geometry / reconstruction / occupancy | ❌ | △ SLAM-based 3D consistency | ✅ 4D reconstruction and occupancy prediction | ✅ Per-frame scene mesh |
| Skeleton and full-body motion | ❌ | ❌ | ❌ | ✅ 94 joints and root trajectory |
| Quantitative fluid physics | △ Physical plausibility judgment | △ Dynamics and motion metrics | △ Physical plausibility evaluation | ✅ Centimeter-level physical quantities |
| Physical plausibility evaluation | ✅ Model-judged | △ Dynamic consistency evaluation | ✅ Human evaluation with model-assisted scoring | ✅ Simulation admissibility audit and human confirmation |

**Notes:**

- ✅ indicates that the benchmark explicitly includes the corresponding evaluation task, data condition, or evaluation capability.
- △ indicates that it involves a related capability, but the implementation or data attribute differs from CG-World and does not represent the same kind of explicit ground truth.
- ❌ indicates that the item is not an explicit benchmark component of that benchmark.

The meaning and comparison basis of each dimension:

- **Image / video observation**: the visual observation input used by the benchmark.
- **Text prompt / task instruction**: textual conditions for generation tasks, or instructions describing a target behavior.
- **Camera parameters / trajectory**: camera intrinsics and extrinsics, per-frame pose, multi-view geometric relations, and camera-trajectory control during generation. The specific form differs across benchmarks.
- **Depth information**: explicit depth conditions, depth estimation results, and their temporal consistency. CG-World uses production-level depth ground truth with real scale.
- **3D boxes and object detection**: 3D object localization, object-detection tasks, and corresponding evaluation capabilities.
- **Object tracking and instance identity**: cross-frame object association, motion continuity, and instance identity consistency.
- **3D geometry / reconstruction / occupancy**: scene meshes, 4D scene reconstruction, 3D occupancy prediction, and geometric consistency evaluation.
- **Skeleton and full-body motion**: per-frame joint poses of a character skeleton, root-node motion, and future full-body motion prediction.
- **Quantitative fluid physics**: quantifiable physical states such as liquid-column thickness, level change, and liquid flow. Evaluating whether fluid motion is plausible is not equivalent to providing quantitative physical ground truth.
- **Physical plausibility evaluation**: evaluating whether a generated scene or dynamic process follows physical laws, which may use automatic models, human evaluation, or simulation-data auditing.

**CG-World's core positioning:**

Existing benchmarks evaluate world models along multiple dimensions such as visual quality, generation controllability, temporal consistency, spatial reconstruction, physical plausibility, and downstream tasks, but these evaluations usually rely on model estimation, automatic evaluators, or human subjective judgment.

CG-World's distinction: **explicit world state from the industrial graphics production process is turned into traceable, verifiable, and reusable evaluation ground truth.**

Through scene geometry, camera parameters, per-frame object states, fluid simulation, and character skeletal animation in production records, CG-World provides unified state-level supervision and evaluation for scene understanding, geometry-conditioned generation, and multi-step action prediction, extending world-model evaluation from comparison of visual results to quantitative verification of real scene state and its dynamic evolution.

## Examples

### Scene understanding: metric distance

![Metric distance](assets/img/spatial/metric_distance.jpg)

*Ground truth: the actual spatial distance between pedestrian A and pedestrian B is 1.41 m, computed from 4D scene geometry.*

### Scene understanding: person-centric orientation

![Person view](assets/img/spatial/person_view.jpg)

*Question: relative to the leftmost pedestrian's own heading, is the 4th pedestrian to his left or right?*

### Scene understanding: fluid physical quantity

![Level rise](assets/img/fluid/fill_rise.png)

*Question: how much did the liquid level rise at frame 24 relative to frame 1? Ground truth: 0.72 cm. The orange line marks the frame-1 liquid level; the bar on the right is 2 cm.*

### Geometry-conditioned video generation

![Video generation](assets/img/video_gen/sample.jpg)

*Input observed frame with corresponding metric depth, instance mask, and other geometric conditions; the target subsequent frame is generated and compared with the actual rendered result of the production process.*

### Multi-step action prediction

![Action prediction](assets/img/action/trajectory.jpg)

*Green shows observed motion derived from per-frame object poses; orange shows the root-node trajectory in the future prediction target. Only the root-trajectory part of the full-body target is drawn; per-joint poses are not plotted.*

## Availability

The current repository provides the benchmark description, task definitions, and visual examples.

A 901-question cleaned test sample (`test_data_sample/`, 106 MB) is hosted on Hugging Face: [**YimingCAI-cgyear/CG-World-Benchmark**](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark). Download it with:

```bash
hf download --repo-type dataset YimingCAI-cgyear/CG-World-Benchmark --local-dir .
```

After downloading, `test_data_sample/` is at the repository root and can be used directly with the scripts in [`eval/`](eval/).

The full version plans to release:

- Benchmark test items and corresponding answers;
- Audited geometric and physical condition data;
- Frozen data splits and evaluation sets;
- Unified model submission specifications and evaluation instructions;
- A public model leaderboard.

## Citation

If you use this benchmark in research or comparisons, please cite the CG-World paper:

```bibtex
@article{cai2026cgworld,
  title   = {CG-World: A Large-Scale World-State Dataset for World Model Research},
  author  = {Cai, Yiming and Yu, Fangjie and Yu, Meiqing and Shi, Ziyue and Guo, Yong and Yuan, Pengfei},
  journal = {arXiv preprint arXiv:2607.26452},
  year    = {2026}
}
```

## License

This repository is released under the [MIT License](LICENSE).

Sample images are taken from the CG-World dataset and are used only for benchmark task illustration and visual display. The full benchmark data and its use will follow the data license terms of the CG-World dataset.
