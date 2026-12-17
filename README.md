# CG-World Benchmark

[**📄 Paper**](https://arxiv.org/abs/2607.26452) | [**🗂️ Dataset**](https://github.com/YimingCAI-cgyear/CG-World-Dataset) | [**🤗 Benchmark Data**](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark) | [**🤖 Application**](https://github.com/YimingCAI-cgyear/CG-World-Bumi-Motion-Tracking) | [**中文版**](readme_zh.md)

*The benchmark component of [CG-World: A Large-Scale World-State Dataset for World Model Research](https://arxiv.org/abs/2607.26452).*

## Overview

CG-World comprises three components: **a protocol, a dataset, and a benchmark**. The protocol specifies how world states, observations, actions, and intervention branches are represented and verified. The dataset instantiates this protocol using industrial computer graphics (CG) production projects. The benchmark defines evaluation tasks, data splits, metrics, and reference baselines on a selected subset of the dataset.

This repository provides the benchmark component. For details on the protocol and the full dataset, please refer to the paper.

CG-World Benchmark evaluates a model's ability to recover, understand, and predict explicit world states from cinematic footage. Its key distinction is that evaluation ground truth is derived from verifiable records of actual production processes—including scene geometry, rendering conditions, per-frame object states, and character skeletal states—rather than from subjective judgments by the evaluated model or external evaluators.

The benchmark covers three task families:

- **Scene Understanding**: evaluating the recovery and interpretation of spatial and physical states from visual observations.
- **Geometry-conditioned Video Generation**: evaluating whether generated videos adhere to explicit geometric conditions and camera configurations.
- **Multi-step Action Prediction**: evaluating the prediction of future character motion and full-body dynamic states.

Together, these tasks assess a model's ability to understand, generate, and predict the evolving state of the physical world.

## Benchmark at a Glance

| Task Family | Evaluation Groups | Evaluation Capability |
| --- | --- | --- |
| Scene Understanding | Geometry, Affordance, Fluid | Recovering and interpreting spatial and physical states from visual observations, including geometric relations, scene layout, object and part affordance, metric quantities, dynamic changes, and fluid phenomena |
| Geometry-conditioned Video Generation | — | Generating subsequent video frames that adhere to explicit geometric conditions and camera configurations |
| Multi-step Action Prediction | — | Predicting future character motion and full-body dynamic states from observation history and optional task instructions |

## Task Definitions

### 1. Scene Understanding

This task family evaluates a model's ability to recover scene geometry, understand spatial and functional relationships between entities, and infer dynamic changes from cinematic footage. Evaluation is organized into three groups corresponding to the benchmark test-set task groups: **Geometry** (`geometry_understanding`), **Affordance** (`affordance_understanding`), and **Fluid** (`fluid_understanding`).

#### 1.1 Geometry (`geometry_understanding`)

**Tasks**

- **Object Localization**: Predict the 2D bounding box or region of a specified entity in an image.
- **Grounded Localization**: Localize the target entity specified by a referring expression as a bounding box or region.
- **Spatial Relations & Layout**: Identify spatial relationships between entities, such as left/right, near/far, and front/behind.
- **Egocentric Spatial Relations**: Determine the spatial position of other entities relative to a person's own heading, rather than using image coordinates as the reference frame.
- **Metric Distance**: Estimate the actual spatial distance between entities in meters.
- **Cross-frame Tracking**: Identify and localize a specified entity across subsequent frames while maintaining instance identity.
- **Future Trajectory Prediction**: Predict an entity's future motion path and spatial positions based on the current scene state.
- **Instance Counting**: Count the number of instances that match a specified criterion.
- **Depth Relation**: Determine relative depth relationships between entities.
- **Visibility Reasoning**: Judge the visibility or occlusion state of an entity.
- **Temporal Change**: Determine whether and how a scene attribute changes over time.

**Ground Truth and Evaluation**

Ground truth is derived jointly from the 4D scene state and production camera parameters, using entity world coordinates, per-frame object poses, and calibrated camera intrinsics and extrinsics.

Tasks are evaluated according to their answer type: bounding-box localization and tracking use IoU; point-based localization and relations use point-in-mask accuracy; choice and bool questions use exact match (with balanced accuracy additionally reported for binary tasks); numeric questions such as metric distance and instance counting use absolute error within a predefined tolerance; and future trajectory prediction uses displacement error between predicted and ground-truth waypoints.

#### 1.2 Affordance (`affordance_understanding`)

**Tasks**

- **Object Localization**: Localize the task-relevant object specified in the prompt.
- **Part Localization**: Localize a specified object part.
- **Affordance Grounding**: Given a task description, mark the visible region of the object that should be contacted or used to accomplish the task, and describe the action category.
- **Functional Part Segmentation**: Identify all operable or functional parts of an object and describe the function of each part.
- **Spatial Affordance**: Evaluate spatial affordance properties such as the region, direction, or width of an action-relevant spatial route.

**Ground Truth and Evaluation**

Ground truth is derived from instance- and part-level masks, reference points, bounding boxes, route annotations, and action/function descriptions recorded for each task.

Localization and segmentation are evaluated using IoU for boxes and point-in-mask localization F1 for regions; action and function descriptions are evaluated by an LLM judge (scores of 0, 0.5, or 1); choice questions use exact match; and numeric questions such as route width use absolute error within a predefined tolerance.

#### 1.3 Fluid (`fluid_understanding`)

This group evaluates a model's quantitative understanding of liquid states and their dynamic changes. It includes three types of questions:

- **Liquid-column Thickness**: Predict the thickness of a liquid column inside a container, measured in centimeters.
- **Liquid-level Change**: Calculate the rise or fall in liquid level relative to a specified reference frame.
- **Visible-stream Event**: Determine whether a visible liquid stream exists between two containers.

**Ground Truth and Evaluation**

Fluid ground truth is derived from audited particle simulations. Numerical tasks must pass four physical admissibility checks to ensure the physical consistency of the simulation results. Visible-stream events are independently reviewed and verified by human reviewers.

Numerical predictions are evaluated using absolute error in centimeters with a predefined tolerance threshold. Free-form fluid descriptions are evaluated by an LLM judge, visible-stream events use exact match, and balanced accuracy is additionally reported for binary classification tasks.

### 2. Geometry-conditioned Video Generation

This task family evaluates a model's ability to generate subsequent video frames that adhere to specified scene geometry and camera motion, given explicit geometric conditions.

**Input Conditions**

The model receives an observed frame together with three types of geometric conditions. All conditions are obtained directly from production scene-state records rather than estimated by a model from the input image:

- **Metric Depth**: Depth maps rendered directly from scene geometry, preserving real-world scale.
- **Instance Masks**: Instance-level segmentation masks rasterized from scene entities.
- **Camera Poses**: Per-frame camera-space transformations obtained from production camera records and calibration data.

**Ground Truth and Evaluation**

The prediction target consists of subsequent rendered frames from the same production shot, paired frame by frame with the observed input frame and its corresponding geometric conditions.

Because depth maps, instance masks, and camera poses are derived from production records rather than estimated by the evaluated model, this task isolates the model's ability to generate scene geometry, object motion, and viewpoint changes under fixed geometric conditions. This avoids conflating errors in condition estimation with the quality of video generation.

Generated videos are evaluated using:

- **LPIPS**: Measures perceptual differences between generated and ground-truth frames.
- **FVD**: Measures differences between the spatiotemporal feature distributions of generated and real videos.

### 3. Multi-step Action Prediction

This task family evaluates a model's ability to predict future continuous character motion from historical observations and task instructions. It focuses on long-horizon motion prediction rather than single-frame pose estimation.

**Input**

The model receives a sequence of historical observations, optionally accompanied by a task instruction specifying the target action or behavior.

**Prediction Target**

Future motion consists of two complementary components:

- **Root Trajectory**: The continuous trajectory of the character's root node in world coordinates, measured in meters.
- **Per-joint Pose**: Per-frame poses of the character skeleton, comprising 94 joints, including fine-grained structures such as finger joints.

**Ground Truth and Evaluation**

Ground truth is derived from per-frame skeletal states and root-motion records captured during production. It covers a fixed future prediction horizon rather than a single target frame.

The evaluation uses three metrics:

- **MPJPE (Mean Per Joint Position Error)**: Measures the average positional error across predicted and ground-truth joint positions.
- **Root Displacement Error**: Measures the difference between predicted and ground-truth root displacement.
- **Joint Rotation Error**: Measures the angular difference between predicted and ground-truth joint rotations, in degrees.

By evaluating both root trajectories and per-joint poses, this task captures future character dynamics at both the global-motion and local-articulation levels.

## Evaluation Results

The following table reports the results of 12 vision-language models on the benchmark test sample. Results are reported separately for the three Scene Understanding evaluation groups defined in Section 1: **Geometry**, **Affordance**, and **Fluid** (corresponding to the test-set groups `geometry_understanding`, `affordance_understanding`, and `fluid_understanding`).

Task-type scores are item-level means over the questions in each group. Free-form action/function and fluid-text responses are evaluated by an LLM judge (Qwen3-VL-8B-Instruct) as part of the evaluation protocol. Deterministic metric definitions are provided in `eval/scoring.py`, judge prompts in `eval/judge.py`, and detailed per-metric summaries are generated by `eval/summarize_results.py`.

No aggregated overall score is defined.

| Model | Geometry | Affordance | Fluid |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9177 | 0.7757 | 0.7778 |
| GPT 6.2 Sol | 0.8514 | 0.7448 | 0.8056 |
| Claude Opus 5.5 | 0.6898 | 0.4967 | 0.6111 |
| Claude Sonnet 5.5 | 0.7610 | 0.5653 | 0.7222 |
| Claude Fable 5.2 | 0.4246 | 0.3536 | 0.4444 |
| Gemini 4 Argon | 0.5037 | 0.2151 | 0.6667 |
| Kimi K3.1 Pro | 0.8256 | 0.7130 | 0.7222 |
| Doubao Seed 2.1 Pro | 0.7487 | 0.6960 | 0.6667 |
| Doubao Seed 2.2 Turbo | 0.6772 | 0.2877 | 0.7222 |
| DeepSeek v4.1 Flash | 0.6601 | 0.3226 | 0.7500 |
| GLM-5.4 | 0.7680 | 0.6779 | 0.6389 |
| Qwen3-VL-8B-Instruct | 0.5215 | 0.4214 | 0.5556 |

**Key findings:**

- **Top models:** GPT 6.3 Astra leads Geometry (0.9177) and Affordance (0.7757); GPT 6.2 Sol leads Fluid (0.8056) and ranks second on the other two task groups.
- **Capability gaps:** Models are relatively strong on basic spatial relations, object localization, cross-frame tracking, and visible liquid-flow events, but struggle with future trajectory prediction (best score 0.3860), metric distance estimation (only GPT 6.3 Astra exceeds 0.90, while most models are below 0.50), and liquid-level change.
- **Answer types:** Binary questions and box localization are the most reliable, while numerical estimation and point-based tasks remain challenging; GPT 6.3 Astra leads again on `number` (0.8431, MAE 0.6916) and `grounding` F1 (0.9023), and GPT 6.2 Sol achieves the highest judged `text` score (0.8636).
- **Interpretation caveats:** Coordinate-normalization conventions, self-judging by Qwen3-VL-8B-Instruct, and response biases or missing responses in some models affect cross-model comparisons.

For full per-task and per-answer-type results, response-distribution analysis, and detailed evaluation caveats, see [Evaluation Results Analysis](eval/results_analysis.md) ([中文版](eval/results_analysis_zh.md)).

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

*The input consists of an observed frame and its corresponding metric depth, instance mask, and other geometric conditions. The target is the subsequent frame generated and evaluated against the actual production-rendered result.*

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

**Notes:**

- ✅ Indicates that the benchmark explicitly includes the corresponding evaluation task, data condition, or evaluation capability.
- △ Indicates that a related capability is involved, but its implementation or data representation differs from CG-World and does not provide equivalent explicit ground truth.
- ❌ Indicates that the corresponding capability is not an explicit component of the benchmark.

**Evaluation Dimensions**

- **Image / video observation**: Visual observations provided as model inputs.
- **Text prompt / task instruction**: Textual conditions for generation tasks or instructions specifying target behaviors.
- **Camera parameters / trajectory**: Camera intrinsics and extrinsics, per-frame poses, multi-view geometric relationships, and camera-trajectory control during generation. The specific implementation varies across benchmarks.
- **Depth information**: Explicit depth conditions, estimated depth maps, and their temporal consistency. CG-World provides production-derived metric depth ground truth with real-world scale.
- **3D boxes and object detection**: 3D object localization, detection tasks, and their associated evaluation capabilities.
- **Object tracking and instance identity**: Cross-frame object association, motion continuity, and instance identity consistency.
- **3D geometry / reconstruction / occupancy**: Scene meshes, 4D scene reconstruction, 3D occupancy prediction, and geometric consistency evaluation.
- **Skeleton and full-body motion**: Per-frame skeletal poses, root-node motion, and future full-body motion prediction.
- **Quantitative fluid physics**: Measurable physical states, including liquid-column thickness, liquid-level changes, and liquid flow. Evaluating whether fluid motion appears plausible is not equivalent to providing quantitative physical ground truth.
- **Physical plausibility evaluation**: Assessing whether generated scenes or dynamic processes conform to physical laws, potentially through automated models, human evaluation, or simulation-data auditing.

**CG-World's Core Positioning**

Existing world-model benchmarks evaluate capabilities across multiple dimensions, including visual quality, generation controllability, temporal consistency, spatial reconstruction, physical plausibility, and downstream tasks. However, their evaluation mechanisms often rely on model-estimated states, automated evaluators, or subjective human judgments.

CG-World takes a different approach: **it transforms explicit world-state records from industrial CG production processes into traceable, verifiable, and reusable evaluation ground truth.**

By leveraging production records of scene geometry, camera parameters, per-frame object states, fluid simulations, and character skeletal animations, CG-World provides unified state-level supervision and evaluation across scene understanding, geometry-conditioned video generation, and multi-step action prediction. This extends world-model evaluation beyond visual-result comparison toward quantitative verification of scene states and their dynamic evolution.

## Availability

This repository provides the benchmark description, task definitions, visual examples, evaluation scripts ([`eval/`](eval/)), and detailed evaluation results analysis ([`eval/results_analysis.md`](eval/results_analysis.md)).

The current test sample (`test_data_sample/`, 106 MB) is hosted on Hugging Face:

[**YimingCAI-cgyear/CG-World-Benchmark**](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark)

Download it using:

```bash
hf download --repo-type dataset YimingCAI-cgyear/CG-World-Benchmark --local-dir .
```

After downloading, the `test_data_sample/` directory will be available at the repository root and can be used directly with the evaluation scripts in `eval/`.

The full benchmark release is planned to include:

- Benchmark test items and corresponding ground-truth answers;
- Audited geometric and physical condition data;
- Frozen data splits and evaluation sets;
- Unified model submission specifications and evaluation instructions;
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