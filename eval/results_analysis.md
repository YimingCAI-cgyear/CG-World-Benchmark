# CG-World Benchmark Evaluation Results Analysis

*[中文版](results_analysis_zh.md)*

This document presents the consolidated evaluation results of 12 vision-language models on the current CG-World scene-understanding benchmark test sample.

## 1. Test Set and Evaluation Protocol

The evaluation uses scene-understanding samples from three task groups: `geometry_understanding`, `affordance_understanding`, and `fluid_understanding`.

**Test set statistics:**

- **Task groups:** 3
- **Tasks:** 18
- **Video clips:** 73
- **Images:** 367
- **Masks:** 474

**Answer type distribution:**

| Answer type | Count |
| --- | ---: |
| bool | 56 |
| box | 368 |
| choice | 246 |
| grounding | 59 |
| number | 102 |
| points | 59 |
| text | 11 |

**Evaluation protocol:**

Models receive only the question (`question`) and its associated input images. Ground-truth answers, masks, and metadata are withheld from the models and used exclusively for evaluation.

Evaluation consists of two components:

1. **Deterministic scoring** (`eval/scoring.py):**
   - `choice` / `bool`: Exact-match accuracy.
   - `number`: Numerical error with unit consistency checks.
   - `box`: F1 score based on IoU@0.5 and maximum bipartite matching.
   - `points`: Point-in-mask, passability, and ordered-waypoint evaluation.
   - `grounding`: Localization F1 score.

2. **LLM-based evaluation** (`eval/judge.py`):**
   - Uses Qwen3-VL-8B-Instruct as the evaluator, with task-specific prompts.
   - Assigns scores of 0, 0.5, or 1.
   - Covers 33 items per model: 22 action/function items and 11 fluid text items.
   - For `answer_type=text` (11 fluid items), the resulting judge scores are used directly in the reported task and answer-type metrics. Action/function judge scores are computed as a separate breakdown and are not substituted for deterministic `grounding` scores.

No unified overall score is defined. Results are reported separately by task group, individual task, and answer type to preserve differences in task characteristics and evaluation methods.

## 2. Models and Evaluation Settings

The following 12 models were evaluated. Model-specific inference settings and output-coordinate conventions are summarized below.

| Model | Settings / Notes |
| --- | --- |
| GPT 6.3 Astra | Temperature = 0; pixel coordinates |
| GPT 6.2 Sol | Temperature = 0; pixel coordinates |
| Claude Opus 5.5 | Temperature = 0; pixel coordinates |
| Claude Sonnet 5.5 | Temperature = 0; pixel coordinates |
| Claude Fable 5.2 | Temperature = 0; pixel coordinates |
| Gemini 4 Argon | Mixed pixel and normalized coordinates; processed per item with `mixed_auto` |
| Kimi K3.1 Pro | Thinking enabled; temperature = 1.0 |
| Doubao Seed 2.1 Pro | Coordinates normalized to 0–1000 and converted to pixels; high reasoning effort |
| Doubao Seed 2.2 Turbo | Mixed pixel and normalized coordinates; processed per item with `mixed_auto` |
| DeepSeek v4.1 Flash | Pixel coordinates |
| GLM-5.4 | Pixel coordinates |
| Qwen3-VL-8B-Instruct | Coordinates normalized to 0–1000 and converted to pixels; also used as the LLM judge |

## 3. Results by Task Group

The following table reports the mean item-level score for each task group. Each score is calculated across all questions within the corresponding group, including different answer types.

| Model | Geometry | Affordance | Fluid |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9173 | 0.7521 | 0.7778 |
| GPT 6.2 Sol | 0.8739 | 0.7591 | 0.7222 |
| Claude Opus 5.5 | 0.7694 | 0.6354 | 0.6389 |
| Claude Sonnet 5.5 | 0.7571 | 0.6341 | 0.6944 |
| Claude Fable 5.2 | 0.7678 | 0.6744 | 0.7500 |
| Gemini 4 Argon | 0.6454 | 0.4269 | 0.7222 |
| Kimi K3.1 Pro | 0.8256 | 0.7130 | 0.7222 |
| Doubao Seed 2.1 Pro | 0.7487 | 0.6960 | 0.6667 |
| Doubao Seed 2.2 Turbo | 0.6772 | 0.2877 | 0.7222 |
| DeepSeek v4.1 Flash | 0.6981 | 0.4066 | 0.6944 |
| GLM-5.4 | 0.7680 | 0.6779 | 0.6389 |
| Qwen3-VL-8B-Instruct | 0.5215 | 0.4214 | 0.5556 |

**Key observations:**

- **Geometry understanding:** GPT 6.3 Astra achieves the highest score (0.9173), followed by GPT 6.2 Sol (0.8739) and Kimi K3.1 Pro (0.8256).
- **Affordance understanding:** GPT 6.2 Sol leads (0.7591), followed by GPT 6.3 Astra (0.7521) and Kimi K3.1 Pro (0.7130); Doubao Seed 2.1 Pro (0.6960) and GLM-5.4 (0.6779) also demonstrate relatively strong performance.
- **Fluid understanding:** GPT 6.3 Astra achieves the highest score (0.7778), followed by Claude Fable 5.2 (0.7500); GPT 6.2 Sol, Gemini 4 Argon, Kimi K3.1 Pro, and Doubao Seed 2.2 Turbo are tied at 0.7222.

Performance varies across task groups, indicating that model capabilities are not uniformly distributed across different aspects of scene understanding.

## 4. Results by Answer Type

The following table breaks down performance by answer type, providing a more detailed view of model capabilities across different output and reasoning requirements.

| Model | bool | box F1 | choice | grounding F1 | number | points | text (judge) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9643 | 0.8978 | 0.9472 | 0.8792 | 0.8529 | 0.7147 | 0.8182 |
| GPT 6.2 Sol | 0.9464 | 0.8899 | 0.9472 | 0.9081 | 0.5588 | 0.6977 | 0.7273 |
| Claude Opus 5.5 | 0.8036 | 0.7946 | 0.8577 | 0.7493 | 0.4314 | 0.5819 | 0.5909 |
| Claude Sonnet 5.5 | 0.8393 | 0.8043 | 0.8496 | 0.7358 | 0.4314 | 0.3701 | 0.6818 |
| Claude Fable 5.2 | 0.7500 | 0.8257 | 0.8780 | 0.7702 | 0.3725 | 0.4972 | 0.6818 |
| Gemini 4 Argon | 0.9286 | 0.5322 | 0.8699 | 0.6727 | 0.3039 | 0.3475 | 0.7273 |
| Kimi K3.1 Pro | 0.8571 | 0.8609 | 0.9228 | 0.8412 | 0.4216 | 0.6497 | 0.7273 |
| Doubao Seed 2.1 Pro | 0.8571 | 0.8055 | 0.9024 | 0.8633 | 0.1667 | 0.4492 | 0.6364 |
| Doubao Seed 2.2 Turbo | 0.8393 | 0.7289 | 0.7724 | 0.2842 | 0.1863 | 0.4068 | 0.6364 |
| DeepSeek v4.1 Flash | 0.7679 | 0.6448 | 0.8618 | 0.5197 | 0.3922 | 0.4972 | 0.6818 |
| GLM-5.4 | 0.7857 | 0.8420 | 0.8333 | 0.8100 | 0.3529 | 0.5339 | 0.5909 |
| Qwen3-VL-8B-Instruct | 0.5893 | 0.6131 | 0.5976 | 0.4656 | 0.1667 | 0.0904 | 0.4545 |

**Key observations:**

- **Binary reasoning (`bool` / `choice`):** GPT 6.3 Astra and GPT 6.2 Sol achieve the strongest results, with scores above 0.92 in both categories.
- **Bounding-box localization (`box`):** GPT 6.3 Astra leads with an F1 score of 0.8978, followed by GPT 6.2 Sol (0.8899) and Kimi K3.1 Pro (0.8609).
- **Visual grounding (`grounding`):** GPT 6.2 Sol achieves the highest score (0.9081), followed by GPT 6.3 Astra (0.8792) and Doubao Seed 2.1 Pro (0.8633). Kimi K3.1 Pro also performs strongly.
- **Numerical reasoning (`number`):** GPT 6.3 Astra performs substantially better than the other models, with a score of 0.8529; GPT 6.2 Sol is second (0.5588). Most models show considerable difficulty with numerical estimation and metric-distance questions.
- **Point-based reasoning (`points`):** GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro achieve relatively strong results, although performance remains lower than in binary and box-based tasks.
- **Free-text fluid responses (`text`):** GPT 6.3 Astra achieves the highest score (0.8182), followed by GPT 6.2 Sol, Gemini 4 Argon, and Kimi K3.1 Pro (each 0.7273).

The results highlight a clear distinction between recognition-oriented tasks and tasks requiring precise spatial localization, numerical estimation, or structured trajectory prediction.

## 5. Results by Individual Task

### 5.1 Geometry Understanding

| Model | cross_frame_tracking | depth_relation | egocentric_spatial_relations | future_trajectory_prediction | grounded_localization | instance_counting | metric_distance | object_localization | spatial_relations_layout | temporal_change | visibility_reasoning |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9653 | 1.0000 | 0.9368 | 0.4035 | 0.8462 | 0.6667 | 0.9239 | 0.9190 | 0.9574 | 0.9286 | 1.0000 |
| GPT 6.2 Sol | 0.9514 | 1.0000 | 0.9195 | 0.4035 | 0.8205 | 1.0000 | 0.5870 | 0.9248 | 0.9681 | 0.8571 | 1.0000 |
| Claude Opus 5.5 | 0.8333 | 1.0000 | 0.7816 | 0.2807 | 0.7863 | 1.0000 | 0.4457 | 0.8250 | 0.9255 | 0.7857 | 1.0000 |
| Claude Sonnet 5.5 | 0.8403 | 1.0000 | 0.7759 | 0.1754 | 0.7949 | 1.0000 | 0.4457 | 0.8165 | 0.8830 | 0.7143 | 1.0000 |
| Claude Fable 5.2 | 0.8611 | 1.0000 | 0.7759 | 0.3333 | 0.7179 | 1.0000 | 0.3696 | 0.8556 | 0.8723 | 0.9286 | 1.0000 |
| Gemini 4 Argon | 0.5625 | 0.8889 | 0.8506 | 0.0000 | 0.4872 | 1.0000 | 0.3043 | 0.6178 | 0.8404 | 0.7143 | 0.8571 |
| Kimi K3.1 Pro | 0.9722 | 1.0000 | 0.8563 | 0.3333 | 0.8205 | 0.6667 | 0.4457 | 0.8723 | 0.9681 | 0.9286 | 1.0000 |
| Doubao Seed 2.1 Pro | 0.8773 | 0.8889 | 0.8563 | 0.0000 | 0.6667 | 1.0000 | 0.1522 | 0.8418 | 0.9043 | 0.8571 | 1.0000 |
| Doubao Seed 2.2 Turbo | 0.8333 | 1.0000 | 0.6667 | 0.0000 | 0.5641 | 1.0000 | 0.1630 | 0.7562 | 0.9043 | 0.7143 | 1.0000 |
| DeepSeek v4.1 Flash | 0.8194 | 1.0000 | 0.7529 | 0.1754 | 0.6410 | 1.0000 | 0.4022 | 0.6619 | 0.9255 | 0.7857 | 1.0000 |
| GLM-5.4 | 0.9097 | 1.0000 | 0.7184 | 0.2632 | 0.7179 | 0.6667 | 0.3696 | 0.8768 | 0.9362 | 0.7857 | 1.0000 |
| Qwen3-VL-8B-Instruct | 0.1667 | 1.0000 | 0.4713 | 0.0175 | 0.5299 | 1.0000 | 0.1522 | 0.7097 | 0.7128 | 0.5714 | 0.5714 |

**Key observations:**

- **Strong performance in basic geometric reasoning:** Most models achieve high scores in `depth_relation`, `instance_counting`, and `visibility_reasoning`, suggesting relatively strong capabilities in these task settings.
- **Cross-frame tracking:** Kimi K3.1 Pro and GPT 6.3 Astra achieve the highest scores (0.9722 and 0.9653, respectively), demonstrating strong performance in tracking objects across frames.
- **Egocentric spatial relations:** GPT 6.3 Astra leads with 0.9368, followed by GPT 6.2 Sol (0.9195), Kimi K3.1 Pro, and Doubao Seed 2.1 Pro (both 0.8563).
- **Future trajectory prediction:** This is a challenging task for nearly all models. Even the highest score, achieved by GPT 6.3 Astra and GPT 6.2 Sol, is only 0.4035. Several models fail to obtain any correct predictions.
- **Metric distance estimation:** GPT 6.3 Astra achieves a notably higher score (0.9239) than the other models. Most alternatives remain below 0.50, indicating substantial limitations in metric-scale spatial estimation.
- **Spatial relations and layout:** GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro perform strongly, with scores above 0.95.

Overall, geometry understanding results indicate that recognizing spatial relationships and tracking visible objects are relatively well-developed capabilities, whereas predicting future motion and estimating metric distances remain challenging.

### 5.2 Affordance Understanding

| Model | affordance_grounding | functional_part_segmentation | object_localization | part_localization | spatial_affordance |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.7971 | 0.8106 | 0.9190 | 0.6604 | 0.7163 |
| GPT 6.2 Sol | 0.8476 | 0.8334 | 0.9248 | 0.6310 | 0.7208 |
| Claude Opus 5.5 | 0.7478 | 0.4595 | 0.8250 | 0.5425 | 0.4991 |
| Claude Sonnet 5.5 | 0.6930 | 0.5333 | 0.8165 | 0.5616 | 0.4941 |
| Claude Fable 5.2 | 0.6728 | 0.5881 | 0.8556 | 0.6138 | 0.6192 |
| Gemini 4 Argon | 0.7205 | 0.6667 | 0.6178 | 0.2031 | 0.4524 |
| Kimi K3.1 Pro | 0.8037 | 0.7333 | 0.8723 | 0.6693 | 0.5756 |
| Doubao Seed 2.1 Pro | 0.8407 | 0.3500 | 0.8418 | 0.5458 | 0.7390 |
| Doubao Seed 2.2 Turbo | 0.2674 | 0.0000 | 0.7562 | 0.4025 | 0.1456 |
| DeepSeek v4.1 Flash | 0.4537 | 0.5476 | 0.6619 | 0.2410 | 0.4592 |
| GLM-5.4 | 0.7873 | 0.4167 | 0.8768 | 0.5708 | 0.6003 |
| Qwen3-VL-8B-Instruct | 0.6620 | 0.4167 | 0.7097 | 0.3427 | 0.3066 |

**Key observations:**

- **Affordance grounding:** GPT 6.2 Sol leads (0.8476), followed by Doubao Seed 2.1 Pro (0.8407) and Kimi K3.1 Pro (0.8037).
- **Functional part segmentation:** GPT 6.2 Sol achieves the highest score (0.8334), followed by GPT 6.3 Astra (0.8106) and Kimi K3.1 Pro (0.7333). Several models show substantial limitations in identifying functional object parts.
- **Object localization:** GPT 6.2 Sol and GPT 6.3 Astra achieve the highest scores (0.9248 and 0.9190), indicating strong performance in locating objects relevant to affordance tasks.
- **Part localization:** Kimi K3.1 Pro achieves the highest score (0.6693), narrowly ahead of GPT 6.3 Astra (0.6604).
- **Spatial affordance:** Doubao Seed 2.1 Pro leads (0.7390), followed by GPT 6.2 Sol (0.7208) and GPT 6.3 Astra (0.7163).

Compared with geometry understanding, affordance understanding introduces additional requirements for identifying functional object parts and inferring possible interactions. Performance is more variable across models, particularly in functional part segmentation and spatial affordance reasoning.

### 5.3 Fluid Understanding

| Model | liquid_column_thickness | liquid_level_change | visible_liquid_flow_event |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.5000 | 0.5000 | 0.8571 |
| GPT 6.2 Sol | 0.5000 | 0.5000 | 0.7857 |
| Claude Opus 5.5 | 0.5000 | 0.0000 | 0.7500 |
| Claude Sonnet 5.5 | 0.5000 | 0.0000 | 0.8214 |
| Claude Fable 5.2 | 0.5000 | 0.5000 | 0.8214 |
| Gemini 4 Argon | 0.5000 | 0.5000 | 0.7857 |
| Kimi K3.1 Pro | 0.5000 | 0.0000 | 0.8571 |
| Doubao Seed 2.1 Pro | 0.5000 | 0.0000 | 0.7857 |
| Doubao Seed 2.2 Turbo | 1.0000 | 0.0000 | 0.7857 |
| DeepSeek v4.1 Flash | 0.5000 | 0.0000 | 0.8214 |
| GLM-5.4 | 0.5000 | 0.0000 | 0.7500 |
| Qwen3-VL-8B-Instruct | 0.5000 | 0.0000 | 0.6429 |

**Key observations:**

- **Visible liquid flow events:** GPT 6.3 Astra and Kimi K3.1 Pro achieve the highest score (0.8571), followed by Claude Sonnet 5.5, Claude Fable 5.2, and DeepSeek v4.1 Flash (all 0.8214).
- **Liquid column thickness:** Most models obtain the same score (0.5000), while Doubao Seed 2.2 Turbo achieves 1.0000.
- **Liquid level change:** Scores are generally low, with only a subset of models achieving 0.5000.

The fluid-understanding results show a distinction between recognizing visible flow events and reasoning about changes in fluid properties over time. The latter remains difficult for most evaluated models.

## 6. Secondary Evaluation Metrics

In addition to the primary scores, several secondary metrics provide further insight into localization accuracy, numerical estimation, and grounding performance.

| Model | box IoU | box exact acc | points ADE px | number MAE | grounding recall | grounding precision | all-instance hit | localization exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.8774 | 0.8723 | 128.3200 | 0.7235 | 0.9313 | 0.8846 | 0.9153 | 0.7288 |
| GPT 6.2 Sol | 0.8734 | 0.8614 | 125.9800 | 1.3881 | 0.9331 | 0.9160 | 0.9153 | 0.7627 |
| Claude Opus 5.5 | 0.7151 | 0.7609 | 148.3600 | 1.7655 | 0.8409 | 0.7258 | 0.8136 | 0.5424 |
| Claude Sonnet 5.5 | 0.7084 | 0.7663 | 152.0500 | 2.0356 | 0.8550 | 0.6969 | 0.8475 | 0.4746 |
| Claude Fable 5.2 | 0.7427 | 0.7935 | 142.2700 | 2.1675 | 0.8380 | 0.7598 | 0.7966 | 0.5932 |
| Gemini 4 Argon | 0.5493 | 0.5000 | 353.3000 | 2.3573 | 0.7147 | 0.6736 | 0.6949 | 0.5424 |
| Kimi K3.1 Pro | 0.8241 | 0.8370 | 132.2500 | 1.9728 | 0.9002 | 0.8436 | 0.8644 | 0.6271 |
| Doubao Seed 2.1 Pro | 0.7858 | 0.7745 | 193.2900 | 2.8675 | 0.8861 | 0.8729 | 0.8644 | 0.6949 |
| Doubao Seed 2.2 Turbo | 0.6726 | 0.6902 | 213.5400 | 3.2313 | 0.3136 | 0.2743 | 0.3051 | 0.1864 |
| DeepSeek v4.1 Flash | 0.5863 | 0.6005 | 150.7700 | 1.9238 | 0.5989 | 0.4908 | 0.5763 | 0.3390 |
| GLM-5.4 | 0.7683 | 0.8207 | 155.5100 | 2.1795 | 0.8719 | 0.8048 | 0.8475 | 0.5593 |
| Qwen3-VL-8B-Instruct | 0.6093 | 0.5543 | 236.4500 | 3.5179 | 0.5264 | 0.4508 | 0.5085 | 0.2881 |

**Key observations:**

- **Bounding-box accuracy:** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest box IoU and exact-match accuracy, consistent with their leading box F1 scores.
- **Point prediction:** GPT 6.2 Sol achieves the lowest average displacement error (125.98 px), followed by GPT 6.3 Astra (128.32 px) and Kimi K3.1 Pro (132.25 px). These are the same three models at the top as in the point-task score ranking, with GPT 6.2 Sol and GPT 6.3 Astra exchanging the first two positions; ADE measures average positional displacement, whereas point-task scores also depend on item-level success criteria.
- **Numerical estimation:** GPT 6.3 Astra achieves the lowest number MAE (0.7235), indicating substantially better numerical estimation than the other models.
- **Grounding:** GPT 6.2 Sol leads in both recall (0.9331) and precision (0.9160); GPT 6.3 Astra is close (recall 0.9313, precision 0.8846), while Kimi K3.1 Pro, Doubao Seed 2.1 Pro, and GLM-5.4 also demonstrate relatively strong grounding performance.
- **All-instance coverage:** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest all-instance hit rate (both 0.9153), suggesting stronger performance in identifying all relevant instances rather than only a subset.
- **Exact localization:** GPT 6.2 Sol leads (0.7627), followed by GPT 6.3 Astra (0.7288) and Doubao Seed 2.1 Pro (0.6949).

These metrics provide complementary evidence for model performance. In particular, point-task accuracy and average positional displacement measure different aspects of prediction quality and should not be interpreted interchangeably.

## 7. LLM-Judge Evaluation

The LLM judge evaluates 33 free-text items per model, comprising 22 action/function items and 11 fluid text items. Qwen3-VL-8B-Instruct serves as the judge, assigning scores of 0, 0.5, or 1.

| Model | LLM judge (33 items) |
| --- | ---: |
| GPT 6.3 Astra | 0.8182 |
| GPT 6.2 Sol | 0.7727 |
| Claude Opus 5.5 | 0.6970 |
| Claude Sonnet 5.5 | 0.7576 |
| Claude Fable 5.2 | 0.7879 |
| Gemini 4 Argon | 0.7273 |
| Kimi K3.1 Pro | 0.8485 |
| Doubao Seed 2.1 Pro | 0.8333 |
| Doubao Seed 2.2 Turbo | 0.6515 |
| DeepSeek v4.1 Flash | 0.8030 |
| GLM-5.4 | 0.7879 |
| Qwen3-VL-8B-Instruct | 0.5303 |

**Key observations:**

- Kimi K3.1 Pro achieves the highest judge score (0.8485), followed by Doubao Seed 2.1 Pro (0.8333) and GPT 6.3 Astra (0.8182).
- DeepSeek v4.1 Flash achieves 0.8030, followed by GLM-5.4 and Claude Fable 5.2 (0.7879) and GPT 6.2 Sol (0.7727).
- Claude Sonnet 5.5 achieves 0.7576, Gemini 4 Argon 0.7273, and Claude Opus 5.5 0.6970.
- Qwen3-VL-8B-Instruct receives the lowest score (0.5303).

The judge results provide an additional assessment of semantic correctness and functional reasoning beyond deterministic answer matching. However, these scores should be interpreted in the context of the evaluator configuration. In particular, Qwen3-VL-8B-Instruct is self-evaluated, so its own judge score is not directly comparable to the scores of models evaluated by the same judge.

## 8. Binary-Question Response Analysis

This section examines whether models exhibit systematic answer preferences on binary questions, which could affect accuracy independently of their underlying visual understanding capabilities.

The binary evaluation set contains:

- **Bool questions:** 56 items, with 26 ground-truth True and 30 ground-truth False.
- **Two-option choice questions:** 217 items, with 120 ground-truth first-option answers and 97 ground-truth second-option answers.

### 8.1 Response Distribution

| Model | Bool T / F / missing | Bool majority | Binary choice first / second / missing | Choice majority |
| --- | --- | ---: | --- | ---: |
| GPT 6.3 Astra | 24 / 32 / 0 | 0.5714 | 117 / 100 / 0 | 0.5392 |
| GPT 6.2 Sol | 25 / 31 / 0 | 0.5536 | 119 / 98 / 0 | 0.5484 |
| Claude Opus 5.5 | 21 / 35 / 0 | 0.6250 | 113 / 104 / 0 | 0.5207 |
| Claude Sonnet 5.5 | 19 / 37 / 0 | 0.6607 | 115 / 102 / 0 | 0.5300 |
| Claude Fable 5.2 | 24 / 32 / 0 | 0.5714 | 110 / 107 / 0 | 0.5069 |
| Gemini 4 Argon | 24 / 32 / 0 | 0.5714 | 114 / 103 / 0 | 0.5253 |
| Kimi K3.1 Pro | 22 / 34 / 0 | 0.6071 | 118 / 99 / 0 | 0.5438 |
| Doubao Seed 2.1 Pro | 22 / 34 / 0 | 0.6071 | 122 / 95 / 0 | 0.5622 |
| Doubao Seed 2.2 Turbo | 21 / 35 / 0 | 0.6250 | 102 / 115 / 0 | 0.5300 |
| DeepSeek v4.1 Flash | 23 / 33 / 0 | 0.5893 | 118 / 99 / 0 | 0.5438 |
| GLM-5.4 | 28 / 28 / 0 | 0.5000 | 105 / 112 / 0 | 0.5161 |
| Qwen3-VL-8B-Instruct | 5 / 51 / 0 | 0.9107 | 92 / 125 / 0 | 0.5760 |

*Majority share is calculated over non-missing responses.*

### 8.2 Observed Response Patterns

**Qwen3-VL-8B-Instruct: systematic negative bias**

Qwen3-VL-8B-Instruct exhibits a pronounced negative-response bias on bool questions:

- It answers False on all 44 `egocentric_spatial_relations / visibility` bool questions, including 20 items whose ground-truth answer is True.
- Across all 56 bool questions, it produces 5 True and 51 False responses, with a negative-response share of approximately 91%.
- Its overall bool accuracy is approximately 0.589, while balanced accuracy is approximately 0.560.
- On the five-item `同一侧 / 两侧` binary-choice subset, it consistently selects `同一侧`, although all five ground-truth answers are `两侧`.

This behavior suggests a systematic response bias on specific question subsets rather than uniformly distributed prediction errors.

**Gemini 4 Argon: no overall constant-response pattern**

Gemini 4 Argon produces 24 True and 32 False responses on bool questions, and 114 first-option and 103 second-option responses on binary-choice questions. No comparable overall constant-response pattern is observed.

On the `同一侧 / 两侧` subset, it consistently selects `两侧`, matching all five ground-truth answers.

**Other models: relatively balanced response distributions**

The remaining models generally exhibit balanced response distributions:

- Bool majority shares range from approximately 50% to 66%.
- Binary-choice majority shares range from approximately 51% to 56%.

No comparable overall constant-answer behavior is observed.

**Small-subset majority preferences**

Some models consistently select the majority ground-truth answer on small fixed-option subsets. For example:

- On `同一侧 / 两侧`, several models consistently select `两侧`, achieving 5/5 correct.
- On `明显增大 / 明显减小`, where the ground-truth distribution is 4:2, Doubao Seed 2.2 Turbo consistently selects `明显增大` (4/6 correct); Claude Fable 5.2 selects `明显增大` 4 times and `明显减小` 2 times (6/6 correct), and Claude Opus 5.5 selects `明显增大` 5 times and `明显减小` once.

These results should be interpreted cautiously because of the small sample sizes.

## 9. Coordinate Handling Caveats

**Coordinate normalization and conversion**

- Qwen3-VL-8B-Instruct and Doubao Seed 2.1 Pro output coordinates normalized to the 0–1000 range. These coordinates are converted to target-image pixel coordinates before scoring.
- Gemini 4 Argon and Doubao Seed 2.2 Turbo mix pixel and normalized coordinates across different items. Their predictions are processed per item using `mixed_auto`:
  - If all coordinate values in a prediction are ≤ 1000, the entire prediction is treated as 0–1000 normalized coordinates and mapped to the target image's pixel space.
  - Otherwise, the entire prediction is treated as pixel coordinates.
  - Converted coordinates are clamped to image boundaries.
- All other models output pixel coordinates and are scored without coordinate conversion.

## 10. Summary

The evaluation results reveal substantial differences in model performance across geometry, affordance, and fluid understanding, as well as across different answer formats.

- **Overall task-group performance:** GPT 6.3 Astra achieves the highest scores in Geometry (0.9173) and Fluid (0.7778), while GPT 6.2 Sol leads Affordance (0.7591); GPT 6.3 Astra ranks second in Affordance and GPT 6.2 Sol ranks second in Geometry.
- **Localization and grounding:** GPT 6.3 Astra achieves the highest box F1, while GPT 6.2 Sol achieves the highest grounding F1 (with GPT 6.3 Astra second). Kimi K3.1 Pro also demonstrates strong localization capabilities, while Doubao Seed 2.1 Pro and GLM-5.4 show competitive grounding performance.
- **Affordance reasoning:** GPT 6.3 Astra and GPT 6.2 Sol lead overall. Kimi K3.1 Pro performs particularly well in part localization, while functional part segmentation remains challenging for several models.
- **Numerical and trajectory reasoning:** Number-based questions, particularly metric-distance estimation, and point-based tasks remain challenging across most models. Future trajectory prediction is another notable weakness in geometry understanding.
- **Fluid understanding:** Visible liquid-flow event recognition is relatively strong across several models, whereas liquid-level change and fluid-property estimation remain less reliable.
- **Response consistency:** Qwen3-VL-8B-Instruct exhibits a pronounced negative-response bias on a specific subset of binary questions.

Taken together, the results suggest that current vision-language models are more reliable on object recognition, basic spatial relations, and visible event understanding than on metric-scale estimation, future motion prediction, and fine-grained functional or spatial reasoning. These remaining challenges provide useful directions for further benchmark development and model capability evaluation.