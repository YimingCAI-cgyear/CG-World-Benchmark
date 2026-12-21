# CG-World Benchmark

**[📄 Paper](https://arxiv.org/abs/2607.26452)** | **[🗂️ Dataset](https://github.com/YimingCAI-cgyear/CG-World-Dataset)** | **[🤗 Benchmark Data](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark)** | **[🤖 Application](https://github.com/YimingCAI-cgyear/CG-World-Bumi-Motion-Tracking)** | **[中文版](readme_zh.md)**

*The benchmark component of [CG-World: A Large-Scale World-State Dataset for World Model Research](https://arxiv.org/abs/2607.26452).*

## Overview

CG-World consists of three components: **a protocol, a dataset, and a benchmark**. The protocol defines how world states, observations, actions, and intervention branches are represented and verified. The dataset instantiates this protocol using industrial computer graphics (CG) production projects. The benchmark builds upon a selected subset of the dataset to establish evaluation tasks, data splits, metrics, and reference baselines.

This repository provides the benchmark component. For details on the protocol and the full dataset, please refer to the [CG-World paper](https://arxiv.org/abs/2607.26452).

CG-World Benchmark evaluates a model's ability to **recover, understand, generate, and predict explicit world states** from cinematic footage. Unlike approaches that rely primarily on model-estimated states or subjective judgments, CG-World derives its ground truth from verifiable records of actual CG production processes, including scene geometry, rendering conditions, per-frame object states, fluid simulations, and character skeletal states.

The benchmark covers three task families:

- **Scene Understanding**: Recovering and interpreting spatial, geometric, functional, and physical states from visual observations.
- **Geometry-conditioned Video Generation**: Generating subsequent video frames under explicit geometric conditions and camera configurations.
- **Multi-step Action Prediction**: Predicting future character trajectories and full-body motion from historical observations and optional task instructions.

Together, these tasks evaluate world models across complementary aspects of world-state understanding, conditional generation, and temporal prediction.

## Benchmark at a Glance

| Task Family | Evaluation Groups | Core Evaluation Capabilities |
| --- | --- | --- |
| Scene Understanding | Geometry, Affordance, Fluid | Spatial and geometric reasoning, object and part localization, functional affordance understanding, metric estimation, temporal reasoning, and quantitative fluid understanding |
| Geometry-conditioned Video Generation | — | Video generation conditioned on metric depth, instance masks, and camera poses |
| Multi-step Action Prediction | — | Long-horizon prediction of root trajectories and full-body skeletal motion |

## Task Definitions

### 1. Scene Understanding

Scene Understanding evaluates a model's ability to recover scene geometry, interpret spatial and functional relationships between entities, and reason about dynamic physical states from cinematic footage.

The evaluation is organized into three groups: **Geometry**, **Affordance**, and **Fluid**.

#### 1.1 Geometry

**Tasks**

- **Object Localization**: Predict the 2D bounding box or region of a specified entity in an image.
- **Grounded Localization**: Localize an entity described by a referring expression as a bounding box or region.
- **Spatial Relations & Layout**: Identify spatial relationships between entities, such as left/right, near/far, and front/behind.
- **Egocentric Spatial Relations**: Determine the positions of other entities relative to a person's heading, rather than using image coordinates as the reference frame.
- **Metric Distance**: Estimate the actual spatial distance between entities in meters.
- **Cross-frame Tracking**: Identify and localize a specified entity across consecutive frames while maintaining instance identity.
- **Future Trajectory Prediction**: Predict an entity's future motion path and spatial positions based on the current scene state.
- **Instance Counting**: Count the number of instances satisfying a specified criterion.
- **Depth Relation**: Determine the relative depth ordering of entities.
- **Visibility Reasoning**: Determine whether an entity is visible or occluded.
- **Temporal Change**: Identify whether and how a scene attribute changes over time.

**Ground Truth and Evaluation**

Ground truth is derived from the 4D scene state and production camera parameters, including entity world coordinates, per-frame object poses, and calibrated camera intrinsics and extrinsics.

Evaluation metrics are selected according to the answer type:

- Bounding-box localization and tracking: IoU.
- Point-based localization and spatial relations: point-in-mask accuracy.
- Multiple-choice and Boolean questions: exact match, with balanced accuracy additionally reported for binary tasks.
- Numerical questions, including metric distance and instance counting: absolute error within predefined tolerance thresholds.
- Future trajectory prediction: displacement error between predicted and ground-truth waypoints.

#### 1.2 Affordance

**Tasks**

- **Object Localization**: Localize the task-relevant object specified in the prompt.
- **Part Localization**: Localize a specified part of an object.
- **Affordance Grounding**: Given a task description, identify the visible region that should be contacted or operated to accomplish the task, and describe the corresponding action category.
- **Functional Part Segmentation**: Identify the functional or operable parts of an object and describe their respective functions.
- **Spatial Affordance**: Identify action-relevant spatial properties, such as the region, direction, or width of a traversable or usable route.

**Ground Truth and Evaluation**

Ground truth is derived from instance- and part-level masks, reference points, bounding boxes, route annotations, and corresponding action and function descriptions.

Evaluation metrics depend on the output type:

- Bounding-box localization: IoU.
- Region localization: point-in-mask localization F1.
- Action and function descriptions: LLM-based evaluation, with scores of 0, 0.5, or 1.
- Multiple-choice questions: exact match.
- Numerical questions, such as route-width estimation: absolute error within predefined tolerance thresholds.

#### 1.3 Fluid

Fluid evaluates a model's quantitative understanding of liquid states and their temporal changes. It covers three types of questions:

- **Liquid-column Thickness**: Estimate the thickness of a liquid column inside a container, measured in centimeters.
- **Liquid-level Change**: Calculate the rise or fall in liquid level relative to a specified reference frame.
- **Visible-stream Event**: Determine whether a visible liquid stream exists between two containers.

**Ground Truth and Evaluation**

Fluid ground truth is primarily derived from audited particle simulations. Numerical tasks are subject to four physical admissibility checks to verify the physical consistency of the underlying simulation results. Visible-stream events are independently reviewed and verified by human reviewers.

Evaluation is based on answer type:

- Numerical predictions: absolute error in centimeters, evaluated against predefined tolerance thresholds.
- Free-form fluid descriptions: LLM-based evaluation.
- Visible-stream events: exact match, with balanced accuracy additionally reported for binary classification.

### 2. Geometry-conditioned Video Generation

This task family evaluates a model's ability to generate subsequent video frames that remain consistent with explicit scene geometry and camera motion.

**Input Conditions**

The model receives an observed frame together with three types of geometric conditions. All conditions are obtained directly from production scene-state records rather than estimated by the evaluated model:

- **Metric Depth**: Depth maps rendered directly from scene geometry, preserving real-world scale.
- **Instance Masks**: Instance-level segmentation masks rasterized from scene entities.
- **Camera Poses**: Per-frame camera-space transformations obtained from production camera records and calibration data.

**Prediction Target**

The prediction target consists of subsequent rendered frames from the same production shot, paired frame by frame with the observed input and its corresponding geometric conditions.

Because depth maps, instance masks, and camera poses are derived from production records, this task provides explicit geometric conditions independently of the evaluated model's perception. It therefore focuses on the model's ability to generate scene geometry, object motion, and viewpoint changes under fixed conditions, without conflating condition-estimation errors with video-generation quality.

**Ground Truth and Evaluation**

Ground truth consists of the corresponding production-rendered frames.

Generated videos are evaluated using:

- **LPIPS**: Measures perceptual differences between generated and ground-truth frames.
- **FVD**: Measures differences between the spatiotemporal feature distributions of generated and real videos.

### 3. Multi-step Action Prediction

This task family evaluates a model's ability to predict future continuous character motion from historical observations and optional task instructions. Unlike single-frame pose estimation, it focuses on long-horizon motion prediction and the evolution of full-body dynamic states.

**Input**

The model receives a sequence of historical observations, optionally accompanied by a task instruction specifying the target action or behavior.

**Prediction Target**

Future motion is represented by two complementary components:

- **Root Trajectory**: The continuous trajectory of the character's root node in world coordinates, measured in meters.
- **Per-joint Pose**: Per-frame poses of the character skeleton, comprising 94 joints, including fine-grained structures such as finger joints.

**Ground Truth and Evaluation**

Ground truth is derived from per-frame skeletal states and root-motion records captured during production. Evaluation covers a fixed future prediction horizon rather than a single target frame.

Three complementary metrics are used:

- **MPJPE (Mean Per Joint Position Error)**: Measures the average positional error across predicted and ground-truth joint positions.
- **Root Displacement Error**: Measures the difference between predicted and ground-truth root displacements.
- **Joint Rotation Error**: Measures the angular difference between predicted and ground-truth joint rotations, in degrees.

By evaluating both root trajectories and per-joint poses, this task captures future character dynamics at both the global-motion and local-articulation levels.

## Evaluation Results

The following table reports the results of 12 vision-language models on the current benchmark test sample. Results are reported separately for the three Scene Understanding groups: **Geometry**, **Affordance**, and **Fluid**.

Task-type scores are item-level means over the questions in each group. Free-form fluid-text answers are scored by the LLM judge (Qwen3-VL-8B-Instruct); action/function answers are also assessed by the LLM judge as a separate breakdown.

Deterministic metric implementations are available in `eval/scoring.py`, judge prompts in `eval/judge.py`, and detailed per-metric summaries are generated by `eval/summarize_results.py`.

**No aggregated overall score is defined.** The three group scores are reported independently.

| Model | Geometry | Affordance | Fluid |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9173 | 0.7521 | 0.7778 |
| GPT 6.2 Sol | 0.8739 | 0.7591 | 0.7222 |
| Claude Opus 5.5 | 0.7694 | 0.6354 | 0.6389 |
| Claude Sonnet 5.5 | 0.7571 | 0.6341 | 0.6944 |
| Claude Fable 5.2 | 0.7678 | 0.6744 | 0.7500 |
| Gemini 4 Argon | 0.6454 | 0.4369 | 0.7222 |
| Kimi K3.1 Pro | 0.8217 | 0.6769 | 0.6944 |
| Doubao Seed 2.1 Pro | 0.7561 | 0.6845 | 0.5833 |
| Doubao Seed 2.2 Turbo | 0.7592 | 0.4799 | 0.7778 |
| DeepSeek v4.1 Flash | 0.6981 | 0.4066 | 0.6944 |
| GLM-5.4 | 0.7800 | 0.6696 | 0.6667 |
| Qwen3-VL-8B-Instruct | 0.5290 | 0.4127 | 0.5556 |

**Key Findings**

- **Top-performing models**: GPT 6.3 Astra achieves the highest score in Geometry (0.9173) and shares the highest Fluid score (0.7778) with Doubao Seed 2.2 Turbo. GPT 6.2 Sol achieves the highest Affordance score (0.7591), followed by GPT 6.3 Astra (0.7521), and ranks second in Geometry (0.8739).
- **Capability gaps**: Models perform relatively well on basic spatial relations, object localization, cross-frame tracking, and visible liquid-stream detection. However, future trajectory prediction remains challenging (best score: 0.4035), as does metric distance estimation (only GPT 6.3 Astra exceeds 0.90, while most models score below 0.50) and liquid-level change estimation.
- **Performance by answer type**: Binary questions and bounding-box localization are generally more reliable, whereas numerical estimation and point-based localization remain challenging. GPT 6.3 Astra achieves the highest score for `number` (0.8529, MAE 0.7235) and shares the highest judged `text` score (0.8182) with Doubao Seed 2.2 Turbo, while GPT 6.2 Sol obtains the highest `grounding` F1 (0.9081).

For detailed per-task and per-answer-type results, response-distribution analysis, and evaluation caveats, see [Evaluation Results Analysis](eval/results_analysis.md) ([中文版](eval/results_analysis_zh.md)).

## Examples

### Scene Understanding: Metric Distance

![Metric distance](assets/img/spatial/metric_distance.jpg)

*Ground truth: The actual spatial distance between pedestrian A and pedestrian B is 1.41 m, calculated from 4D scene geometry.*

### Scene Understanding: Egocentric Spatial Relations

![Person view](assets/img/spatial/person_view.jpg)

*Question: Relative to the leftmost pedestrian's heading, is the fourth pedestrian on their left or right?*

### Scene Understanding: Fluid Physical Quantities

![Level rise](assets/img/fluid/fill_rise.png)

*Question: How much did the liquid level rise at frame 24 relative to frame 1? Ground truth: 0.72 cm. The orange line indicates the liquid level at frame 1, and the bar on the right represents 2 cm.*

### Geometry-conditioned Video Generation

![Video generation](assets/img/video_gen/sample.jpg)

*The input consists of an observed frame and its corresponding metric depth, instance mask, and other geometric conditions. The target is the subsequent frame, evaluated against the corresponding production-rendered result.*

### Multi-step Action Prediction

![Action prediction](assets/img/action/trajectory.jpg)

*Green indicates the observed motion derived from per-frame object poses, while orange indicates the predicted future root trajectory. Only the root-trajectory component of the full-body prediction target is visualized; per-joint poses are not shown.*

## Related Benchmarks

The following table compares CG-World with three representative world-model benchmarks across observation inputs, geometric representations, dynamic states, physical understanding, and evaluation mechanisms.

| Evaluation Dimension | WorldModelBench | WorldScore | WorldLens | CG-World Benchmark |
| --- | --- | --- | --- | --- |
| Image / video observation | ✅ | ✅ | ✅ | ✅ |
| Text prompt / task instruction | ✅ | ✅ | ✅ | ✅ |
| Camera parameters / trajectory | ❌ | ✅ Camera trajectory control | △ Multi-view and novel-view evaluation | ✅ Camera intrinsics and per-frame poses |
| Depth information | ❌ | △ SLAM-estimated depth | △ Model-estimated depth | ✅ Metric depth ground truth |
| 3D boxes and object detection | ❌ | ❌ | ✅ 3D object detection | ✅ 3D bounding-box ground truth |
| Object tracking and instance identity | ❌ | ❌ | ✅ 3D multi-object tracking | ✅ Cross-frame instance IDs |
| 3D geometry / reconstruction / occupancy | ❌ | △ SLAM-based 3D consistency | ✅ 4D reconstruction and occupancy prediction | ✅ Per-frame scene meshes |
| Skeleton and full-body motion | ❌ | ❌ | ❌ | ✅ 94-joint skeletons and root trajectories |
| Quantitative fluid physics | △ Physical plausibility judgment | △ Dynamics and motion metrics | △ Physical plausibility evaluation | ✅ Centimeter-level physical quantities |
| Physical plausibility evaluation | ✅ Model-judged | △ Dynamic consistency evaluation | ✅ Human evaluation with model-assisted scoring | ✅ Simulation admissibility audits and human verification |

**Notes**

- ✅ Indicates that the benchmark explicitly includes the corresponding evaluation task, data condition, or evaluation capability.
- △ Indicates that a related capability is involved, but its implementation or data representation differs from CG-World and does not provide equivalent explicit ground truth.
- ❌ Indicates that the corresponding capability is not an explicit component of the benchmark.

**Evaluation Dimensions**

- **Image / video observation**: Visual observations provided as model inputs.
- **Text prompt / task instruction**: Textual conditions for generation tasks or instructions specifying target behaviors.
- **Camera parameters / trajectory**: Camera intrinsics and extrinsics, per-frame poses, multi-view geometric relationships, and camera-trajectory control during generation. Implementations vary across benchmarks.
- **Depth information**: Explicit depth conditions, estimated depth maps, and their temporal consistency. CG-World provides production-derived metric depth ground truth with real-world scale.
- **3D boxes and object detection**: 3D object localization, detection tasks, and their associated evaluation capabilities.
- **Object tracking and instance identity**: Cross-frame object association, motion continuity, and instance identity consistency.
- **3D geometry / reconstruction / occupancy**: Scene meshes, 4D scene reconstruction, 3D occupancy prediction, and geometric consistency evaluation.
- **Skeleton and full-body motion**: Per-frame skeletal poses, root-node motion, and future full-body motion prediction.
- **Quantitative fluid physics**: Measurable physical states, including liquid-column thickness, liquid-level changes, and liquid-stream events. Evaluating whether fluid motion appears plausible is not equivalent to providing quantitative physical ground truth.
- **Physical plausibility evaluation**: Assessing whether generated scenes or dynamic processes conform to physical laws through automated models, human evaluation, or simulation-data auditing.

**CG-World's Core Positioning**

Existing world-model benchmarks evaluate capabilities across multiple dimensions, including visual quality, generation controllability, temporal consistency, spatial reconstruction, physical plausibility, and downstream tasks. However, their evaluation mechanisms often rely on model-estimated states, automated evaluators, or subjective human judgments.

CG-World takes a different approach: **it transforms explicit world-state records from industrial CG production processes into traceable, verifiable, and reusable evaluation ground truth.**

By leveraging production records of scene geometry, camera parameters, per-frame object states, fluid simulations, and character skeletal animations, CG-World provides unified state-level supervision and evaluation across scene understanding, geometry-conditioned video generation, and multi-step action prediction. This extends world-model evaluation beyond visual-result comparison toward quantitative verification of world states and their dynamic evolution.

## Availability

This repository provides the benchmark description, task definitions, visual examples, evaluation scripts ([`eval/`](eval/)), and detailed evaluation results analysis ([`eval/results_analysis.md`](eval/results_analysis.md)).

The current test sample (`test_data_sample/`, 106 MB) is hosted on Hugging Face:

**[YimingCAI-cgyear/CG-World-Benchmark](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark)**

Download it using:

```bash
hf download --repo-type dataset YimingCAI-cgyear/CG-World-Benchmark --local-dir .
```

After downloading, the `test_data_sample/` directory will be available at the repository root and can be used directly with the evaluation scripts in `eval/`.

The full benchmark release is planned to include:

- Benchmark test items and corresponding ground-truth answers.
- Audited geometric and physical condition data.
- Frozen data splits and evaluation sets.
- Unified model submission specifications and evaluation instructions.
- A public model leaderboard.

## Citation

If you use CG-World Benchmark in your research or model comparisons, please cite the CG-World paper:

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

Sample images are sourced from the CG-World dataset and are used solely to illustrate benchmark tasks and display examples. The full benchmark data and its usage are subject to the license terms of the CG-World dataset.