# CG-World Benchmark Evaluation Results Analysis

*[中文版](results_analysis_zh.md)*

This document presents the consolidated evaluation results of 12 vision-language models on the current CG-World scene-understanding benchmark test sample. It supersedes the individual model result files and summary tables previously maintained in this directory.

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
   - For `answer_type=text`, the resulting judge scores are used directly in the reported task and answer-type metrics. Action/function judge scores are reported separately.

No unified overall score is defined. Results are reported separately by task group, individual task, and answer type to preserve differences in task characteristics and evaluation methods.

## 2. Models and Evaluation Settings

The following 12 models were evaluated. Model-specific inference settings and output-coordinate conventions are summarized below.

| Model | Settings / Notes |
| --- | --- |
| GPT 6.3 Astra | Temperature = 0; pixel coordinates |
| GPT 6.2 Sol | Temperature = 0; pixel coordinates |
| Claude Opus 5.5 | Temperature = 0; pixel coordinates |
| Claude Sonnet 5.5 | Temperature = 0; pixel coordinates |
| Claude Fable 5.2 | Temperature = 0; pixel coordinates; rerun with max_tokens=128000 (no empty/truncated responses) |
| Gemini 4 Argon | Mixed pixel and normalized coordinates; repaired per item using `mixed_auto` |
| Kimi K3.1 Pro | Thinking enabled; temperature = 1.0 |
| Doubao Seed 2.1 Pro | Coordinates normalized to 0–1000 and converted to pixels; high reasoning effort |
| Doubao Seed 2.2 Turbo | Mixed pixel and normalized coordinates; repaired per item using `mixed_auto` |
| DeepSeek v4.1 Flash | Pixel coordinates |
| GLM-5.4 | Pixel coordinates |
| Qwen3-VL-8B-Instruct | Coordinates normalized to 0–1000 and converted to pixels; also used as the LLM judge |

## 3. Results by Task Group

The following table reports the mean item-level score for each task group. Each score is calculated across all questions within the corresponding group, including different answer types.

| Model | Geometry | Affordance | Fluid |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9177 | 0.7757 | 0.7778 |
| GPT 6.2 Sol | 0.8514 | 0.7448 | 0.8056 |
| Claude Opus 5.5 | 0.6898 | 0.4967 | 0.6111 |
| Claude Sonnet 5.5 | 0.7610 | 0.5653 | 0.7222 |
| Claude Fable 5.2 | 0.7678 | 0.6744 | 0.7500 |
| Gemini 4 Argon | 0.5037 | 0.2151 | 0.6667 |
| Kimi K3.1 Pro | 0.8256 | 0.7130 | 0.7222 |
| Doubao Seed 2.1 Pro | 0.7487 | 0.6960 | 0.6667 |
| Doubao Seed 2.2 Turbo | 0.6772 | 0.2877 | 0.7222 |
| DeepSeek v4.1 Flash | 0.6601 | 0.3226 | 0.7500 |
| GLM-5.4 | 0.7680 | 0.6779 | 0.6389 |
| Qwen3-VL-8B-Instruct | 0.5215 | 0.4214 | 0.5556 |

**Key observations:**

- **Geometry understanding:** GPT 6.3 Astra achieves the highest score (0.9177), followed by GPT 6.2 Sol (0.8514) and Kimi K3.1 Pro (0.8256).
- **Affordance understanding:** GPT 6.3 Astra leads (0.7757), with GPT 6.2 Sol (0.7448), Doubao Seed 2.1 Pro (0.6960), and GLM-5.4 (0.6779) also demonstrating relatively strong performance.
- **Fluid understanding:** GPT 6.2 Sol achieves the highest score (0.8056), followed by GPT 6.3 Astra (0.7778) and DeepSeek v4.1 Flash (0.7500).

Performance varies across task groups, indicating that model capabilities are not uniformly distributed across different aspects of scene understanding.

## 4. Results by Answer Type

The following table breaks down performance by answer type, providing a more detailed view of model capabilities across different output and reasoning requirements.

| Model | bool | box F1 | choice | grounding F1 | number | points | text (judge) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9643 | 0.8996 | 0.9553 | 0.9023 | 0.8431 | 0.7090 | 0.8182 |
| GPT 6.2 Sol | 0.9286 | 0.8871 | 0.9309 | 0.9008 | 0.4510 | 0.6695 | 0.8636 |
| Claude Opus 5.5 | 0.6250 | 0.7313 | 0.7642 | 0.6385 | 0.3725 | 0.4407 | 0.6364 |
| Claude Sonnet 5.5 | 0.7857 | 0.7962 | 0.8333 | 0.6927 | 0.4510 | 0.4830 | 0.7273 |
| Claude Fable 5.2 | 0.7500 | 0.8257 | 0.8780 | 0.7702 | 0.3725 | 0.4972 | 0.6818 |
| Gemini 4 Argon | 0.6607 | 0.3897 | 0.7683 | 0.2968 | 0.2451 | 0.1356 | 0.7273 |
| Kimi K3.1 Pro | 0.8571 | 0.8609 | 0.9228 | 0.8412 | 0.4216 | 0.6497 | 0.7273 |
| Doubao Seed 2.1 Pro | 0.8571 | 0.8055 | 0.9024 | 0.8633 | 0.1667 | 0.4492 | 0.6364 |
| Doubao Seed 2.2 Turbo | 0.8393 | 0.7289 | 0.7724 | 0.2842 | 0.1863 | 0.4068 | 0.6364 |
| DeepSeek v4.1 Flash | 0.7500 | 0.6785 | 0.7967 | 0.4168 | 0.1765 | 0.4209 | 0.6818 |
| GLM-5.4 | 0.7857 | 0.8420 | 0.8333 | 0.8100 | 0.3529 | 0.5339 | 0.5909 |
| Qwen3-VL-8B-Instruct | 0.5893 | 0.6131 | 0.5976 | 0.4656 | 0.1667 | 0.0904 | 0.4545 |

**Key observations:**

- **Binary reasoning (`bool` / `choice`):** GPT 6.3 Astra and GPT 6.2 Sol achieve the strongest results, with scores above 0.92 in both categories.
- **Bounding-box localization (`box`):** GPT 6.3 Astra leads with an F1 score of 0.8996, followed by GPT 6.2 Sol (0.8871) and Kimi K3.1 Pro (0.8609).
- **Visual grounding (`grounding`):** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest scores, at 0.9023 and 0.9008, respectively. Doubao Seed 2.1 Pro and Kimi K3.1 Pro also perform strongly.
- **Numerical reasoning (`number`):** GPT 6.3 Astra performs substantially better than the other models, with a score of 0.8431. Most models show considerable difficulty with numerical estimation and metric-distance questions.
- **Point-based reasoning (`points`):** GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro achieve relatively strong results, although performance remains lower than in binary and box-based tasks.
- **Free-text responses (`text`):** GPT 6.2 Sol achieves the highest score (0.8636), followed by GPT 6.3 Astra (0.8182).

The results highlight a clear distinction between recognition-oriented tasks and tasks requiring precise spatial localization, numerical estimation, or structured trajectory prediction.

## 5. Results by Individual Task

### 5.1 Geometry Understanding

| Model | cross_frame_tracking | depth_relation | egocentric_spatial_relations | future_trajectory_prediction | grounded_localization | instance_counting | metric_distance | object_localization | spatial_relations_layout | temporal_change | visibility_reasoning |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.9653 | 1.0000 | 0.9425 | 0.3860 | 0.8462 | 1.0000 | 0.9022 | 0.9211 | 0.9574 | 0.9286 | 1.0000 |
| GPT 6.2 Sol | 0.9514 | 1.0000 | 0.8908 | 0.3684 | 0.7949 | 1.0000 | 0.4674 | 0.9248 | 0.9681 | 0.8571 | 1.0000 |
| Claude Opus 5.5 | 0.7917 | 1.0000 | 0.6264 | 0.1579 | 0.7179 | 1.0000 | 0.3804 | 0.7863 | 0.8511 | 0.6429 | 0.7143 |
| Claude Sonnet 5.5 | 0.7847 | 1.0000 | 0.7414 | 0.2105 | 0.7692 | 1.0000 | 0.4674 | 0.8390 | 0.9149 | 0.7143 | 1.0000 |
| Claude Fable 5.2 | 0.8611 | 1.0000 | 0.7759 | 0.3333 | 0.7179 | 1.0000 | 0.3696 | 0.8556 | 0.8723 | 0.9286 | 1.0000 |
| Gemini 4 Argon | 0.4954 | 1.0000 | 0.6322 | 0.0000 | 0.3333 | 0.6667 | 0.2500 | 0.4033 | 0.8298 | 0.6429 | 0.8571 |
| Kimi K3.1 Pro | 0.9722 | 1.0000 | 0.8563 | 0.3333 | 0.8205 | 0.6667 | 0.4457 | 0.8723 | 0.9681 | 0.9286 | 1.0000 |
| Doubao Seed 2.1 Pro | 0.8773 | 0.8889 | 0.8563 | 0.0000 | 0.6667 | 1.0000 | 0.1522 | 0.8418 | 0.9043 | 0.8571 | 1.0000 |
| Doubao Seed 2.2 Turbo | 0.8333 | 1.0000 | 0.6667 | 0.0000 | 0.5641 | 1.0000 | 0.1630 | 0.7562 | 0.9043 | 0.7143 | 1.0000 |
| DeepSeek v4.1 Flash | 0.7847 | 1.0000 | 0.6897 | 0.1228 | 0.7436 | 1.0000 | 0.1522 | 0.7047 | 0.8723 | 0.6429 | 0.8571 |
| GLM-5.4 | 0.9097 | 1.0000 | 0.7184 | 0.2632 | 0.7179 | 0.6667 | 0.3696 | 0.8768 | 0.9362 | 0.7857 | 1.0000 |
| Qwen3-VL-8B-Instruct | 0.1667 | 1.0000 | 0.4713 | 0.0175 | 0.5299 | 1.0000 | 0.1522 | 0.7097 | 0.7128 | 0.5714 | 0.5714 |

**Key observations:**

- **Strong performance in basic geometric reasoning:** Most models achieve high scores in `depth_relation`, `instance_counting`, and `visibility_reasoning`, suggesting relatively strong capabilities in these task settings.
- **Cross-frame tracking:** GPT 6.3 Astra and Kimi K3.1 Pro achieve the highest scores (0.9653 and 0.9722, respectively), demonstrating strong performance in tracking objects across frames.
- **Egocentric spatial relations:** GPT 6.3 Astra leads with 0.9425, followed by GPT 6.2 Sol (0.8908), Kimi K3.1 Pro, and Doubao Seed 2.1 Pro (both 0.8563).
- **Future trajectory prediction:** This is a challenging task for nearly all models. Even the highest score, achieved by GPT 6.3 Astra, is only 0.3860. Several models fail to obtain any correct predictions.
- **Metric distance estimation:** GPT 6.3 Astra achieves a notably higher score (0.9022) than the other models. Most alternatives remain below 0.50, indicating substantial limitations in metric-scale spatial estimation.
- **Spatial relations and layout:** GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro perform strongly, with scores above 0.95.

Overall, geometry understanding results indicate that recognizing spatial relationships and tracking visible objects are relatively well-developed capabilities, whereas predicting future motion and estimating metric distances remain challenging.

### 5.2 Affordance Understanding

| Model | affordance_grounding | functional_part_segmentation | object_localization | part_localization | spatial_affordance |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.8843 | 0.8056 | 0.9211 | 0.6604 | 0.7483 |
| GPT 6.2 Sol | 0.8439 | 0.8667 | 0.9248 | 0.6276 | 0.6708 |
| Claude Opus 5.5 | 0.5606 | 0.2576 | 0.7863 | 0.2644 | 0.4861 |
| Claude Sonnet 5.5 | 0.6526 | 0.2412 | 0.8390 | 0.4688 | 0.4969 |
| Claude Fable 5.2 | 0.6728 | 0.5881 | 0.8556 | 0.6138 | 0.6192 |
| Gemini 4 Argon | 0.3272 | 0.0000 | 0.4033 | 0.1580 | 0.2575 |
| Kimi K3.1 Pro | 0.8037 | 0.7333 | 0.8723 | 0.6693 | 0.5756 |
| Doubao Seed 2.1 Pro | 0.8407 | 0.3500 | 0.8418 | 0.5458 | 0.7390 |
| Doubao Seed 2.2 Turbo | 0.2674 | 0.0000 | 0.7562 | 0.4025 | 0.1456 |
| DeepSeek v4.1 Flash | 0.5259 | 0.4167 | 0.7047 | 0.1021 | 0.2851 |
| GLM-5.4 | 0.7873 | 0.4167 | 0.8768 | 0.5708 | 0.6003 |
| Qwen3-VL-8B-Instruct | 0.6620 | 0.4167 | 0.7097 | 0.3427 | 0.3066 |

**Key observations:**

- **Affordance grounding:** GPT 6.3 Astra leads (0.8843), followed by GPT 6.2 Sol (0.8439) and Doubao Seed 2.1 Pro (0.8407).
- **Functional part segmentation:** GPT 6.2 Sol achieves the highest score (0.8667), followed by GPT 6.3 Astra (0.8056) and Kimi K3.1 Pro (0.7333). Several models show substantial limitations in identifying functional object parts.
- **Object localization:** GPT 6.2 Sol and GPT 6.3 Astra achieve the highest scores (0.9248 and 0.9211), indicating strong performance in locating objects relevant to affordance tasks.
- **Part localization:** Kimi K3.1 Pro achieves the highest score (0.6693), narrowly ahead of GPT 6.3 Astra (0.6604).
- **Spatial affordance:** GPT 6.3 Astra leads (0.7483), followed by Doubao Seed 2.1 Pro (0.7390).

Compared with geometry understanding, affordance understanding introduces additional requirements for identifying functional object parts and inferring possible interactions. Performance is more variable across models, particularly in functional part segmentation and spatial affordance reasoning.

### 5.3 Fluid Understanding

| Model | liquid_column_thickness | liquid_level_change | visible_liquid_flow_event |
| --- | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.5000 | 0.5000 | 0.8571 |
| GPT 6.2 Sol | 0.5000 | 0.5000 | 0.8929 |
| Claude Opus 5.5 | 0.5000 | 0.5000 | 0.6429 |
| Claude Sonnet 5.5 | 0.5000 | 0.0000 | 0.8571 |
| Claude Fable 5.2 | 0.5000 | 0.5000 | 0.8214 |
| Gemini 4 Argon | 0.5000 | 0.5000 | 0.7143 |
| Kimi K3.1 Pro | 0.5000 | 0.0000 | 0.8571 |
| Doubao Seed 2.1 Pro | 0.5000 | 0.0000 | 0.7857 |
| Doubao Seed 2.2 Turbo | 1.0000 | 0.0000 | 0.7857 |
| DeepSeek v4.1 Flash | 0.5000 | 0.5000 | 0.8214 |
| GLM-5.4 | 0.5000 | 0.0000 | 0.7500 |
| Qwen3-VL-8B-Instruct | 0.5000 | 0.0000 | 0.6429 |

**Key observations:**

- **Visible liquid flow events:** GPT 6.2 Sol achieves the highest score (0.8929), followed by GPT 6.3 Astra, Claude Sonnet 5.5, and Kimi K3.1 Pro (all 0.8571).
- **Liquid column thickness:** Most models obtain the same score (0.5000), while Doubao Seed 2.2 Turbo achieves 1.0000.
- **Liquid level change:** Scores are generally low, with only a subset of models achieving 0.5000.

The fluid-understanding results show a distinction between recognizing visible flow events and reasoning about changes in fluid properties over time. The latter remains difficult for most evaluated models.

## 6. Secondary Evaluation Metrics

In addition to the primary scores, several secondary metrics provide further insight into localization accuracy, numerical estimation, and grounding performance.

| Model | box IoU | box exact acc | points ADE px | number MAE | grounding recall | grounding precision | all-instance hit | localization exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.8764 | 0.8750 | 128.9100 | 0.6916 | 0.9482 | 0.9095 | 0.9322 | 0.7627 |
| GPT 6.2 Sol | 0.8718 | 0.8614 | 126.6700 | 1.6140 | 0.9313 | 0.9076 | 0.9153 | 0.7458 |
| Claude Opus 5.5 | 0.6560 | 0.6902 | 152.3000 | 2.4454 | 0.7250 | 0.6146 | 0.6949 | 0.3898 |
| Claude Sonnet 5.5 | 0.7017 | 0.7663 | 153.5000 | 2.0170 | 0.7900 | 0.6688 | 0.7458 | 0.4068 |
| Claude Fable 5.2 | 0.7427 | 0.7935 | 142.2700 | 2.1675 | 0.8380 | 0.7598 | 0.7966 | 0.5932 |
| Gemini 4 Argon | 0.3958 | 0.3478 | 346.7600 | 2.3593 | 0.3992 | 0.2654 | 0.3898 | 0.1525 |
| Kimi K3.1 Pro | 0.8241 | 0.8370 | 132.2500 | 1.9728 | 0.9002 | 0.8436 | 0.8644 | 0.6271 |
| Doubao Seed 2.1 Pro | 0.7858 | 0.7745 | 193.2900 | 2.8675 | 0.8861 | 0.8729 | 0.8644 | 0.6949 |
| Doubao Seed 2.2 Turbo | 0.6726 | 0.6902 | 213.5400 | 3.2313 | 0.3136 | 0.2743 | 0.3051 | 0.1864 |
| DeepSeek v4.1 Flash | 0.5990 | 0.6277 | 115.3800 | 2.9803 | 0.5160 | 0.3961 | 0.5085 | 0.3051 |
| GLM-5.4 | 0.7683 | 0.8207 | 155.5100 | 2.1795 | 0.8719 | 0.8048 | 0.8475 | 0.5593 |
| Qwen3-VL-8B-Instruct | 0.6093 | 0.5543 | 236.4500 | 3.5179 | 0.5264 | 0.4508 | 0.5085 | 0.2881 |

**Key observations:**

- **Bounding-box accuracy:** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest box IoU and exact-match accuracy, consistent with their leading box F1 scores.
- **Point prediction:** DeepSeek v4.1 Flash achieves the lowest average displacement error (115.38 px), followed by GPT 6.2 Sol (126.67 px) and Kimi K3.1 Pro (132.25 px). This differs from the ranking based on point-task scores, reflecting differences between positional accuracy and task-level success.
- **Numerical estimation:** GPT 6.3 Astra achieves the lowest number MAE (0.6916), indicating substantially better numerical estimation than the other models.
- **Grounding:** GPT 6.3 Astra leads in both recall (0.9482) and precision (0.9095). GPT 6.2 Sol achieves comparable results, while Kimi K3.1 Pro, Doubao Seed 2.1 Pro, and GLM-5.4 also demonstrate relatively strong grounding performance.
- **All-instance coverage:** GPT 6.3 Astra achieves the highest all-instance hit rate (0.9322), suggesting stronger performance in identifying all relevant instances rather than only a subset.
- **Exact localization:** GPT 6.3 Astra leads (0.7627), followed by GPT 6.2 Sol (0.7458) and Doubao Seed 2.1 Pro (0.6949).

These metrics provide complementary evidence for model performance. In particular, point-task accuracy and average positional displacement measure different aspects of prediction quality and should not be interpreted interchangeably.

## 7. LLM-Judge Evaluation

The LLM judge evaluates 33 free-text items per model, comprising 22 action/function items and 11 fluid text items. Qwen3-VL-8B-Instruct serves as the judge, assigning scores of 0, 0.5, or 1.

| Model | LLM judge (33 items) |
| --- | ---: |
| GPT 6.3 Astra | 0.8485 |
| GPT 6.2 Sol | 0.8485 |
| Claude Opus 5.5 | 0.7576 |
| Claude Sonnet 5.5 | 0.7121 |
| Claude Fable 5.2 | 0.7879 |
| Gemini 4 Argon | 0.7121 |
| Kimi K3.1 Pro | 0.8485 |
| Doubao Seed 2.1 Pro | 0.8333 |
| Doubao Seed 2.2 Turbo | 0.6515 |
| DeepSeek v4.1 Flash | 0.7424 |
| GLM-5.4 | 0.7879 |
| Qwen3-VL-8B-Instruct | 0.5303 |

**Key observations:**

- GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro achieve the highest judge scores (0.8485).
- Doubao Seed 2.1 Pro also performs strongly, with a score of 0.8333.
- GLM-5.4 and Claude Fable 5.2 achieve 0.7879, while DeepSeek v4.1 Flash and Claude Opus 5.5 obtain 0.7424 and 0.7576, respectively.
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
| GPT 6.2 Sol | 24 / 32 / 0 | 0.5714 | 117 / 100 / 0 | 0.5392 |
| Claude Opus 5.5 | 29 / 27 / 0 | 0.5179 | 111 / 106 / 0 | 0.5115 |
| Claude Sonnet 5.5 | 24 / 32 / 0 | 0.5714 | 119 / 98 / 0 | 0.5484 |
| Claude Fable 5.2 | 24 / 32 / 0 | 0.5714 | 110 / 107 / 0 | 0.5069 |
| Gemini 4 Argon | 23 / 33 / 0 | 0.5893 | 102 / 115 / 0 | 0.5300 |
| Kimi K3.1 Pro | 22 / 34 / 0 | 0.6071 | 118 / 99 / 0 | 0.5438 |
| Doubao Seed 2.1 Pro | 22 / 34 / 0 | 0.6071 | 122 / 95 / 0 | 0.5622 |
| Doubao Seed 2.2 Turbo | 21 / 35 / 0 | 0.6250 | 102 / 115 / 0 | 0.5300 |
| DeepSeek v4.1 Flash | 26 / 30 / 0 | 0.5357 | 102 / 115 / 0 | 0.5300 |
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

Gemini 4 Argon produces 23 True and 33 False responses on bool questions, and 102 first-option and 115 second-option responses on binary-choice questions. No comparable overall constant-response pattern is observed.

On the `同一侧 / 两侧` subset, it consistently selects `两侧`, matching all five ground-truth answers.

**Other models: relatively balanced response distributions**

The remaining models generally exhibit balanced response distributions:

- Bool majority shares range from approximately 50% to 63%.
- Binary-choice majority shares range from approximately 51% to 56%.

No comparable overall constant-answer behavior is observed.

**Small-subset majority preferences**

Some models consistently select the majority ground-truth answer on small fixed-option subsets. For example:

- On `同一侧 / 两侧`, several models consistently select `两侧`, achieving 5/5 correct.
- On `明显增大 / 明显减小`, where the ground-truth distribution is 4:2, Claude Opus 5.5 and Doubao Seed 2.2 Turbo consistently select `明显增大` (4/6 correct); the rerun Claude Fable 5.2 selects `明显增大` 4 times and `明显减小` 2 times, achieving 6/6 correct.

These results should be interpreted cautiously because of the small sample sizes.

**Claude Fable 5.2: rerun resolved earlier missing responses**

An earlier Claude Fable 5.2 run used max_tokens=512, which was exhausted by thinking output and produced many empty responses (15/56 bool and 64/217 two-option choice items missing). The final results above come from a rerun with max_tokens=128000:

- bool questions: 24 True, 32 False, 0 missing (majority share 0.5714).
- two-option choice questions: 110 first, 107 second, 0 missing (majority share 0.5069).
- no empty response or length-truncated output remains; the response distribution is balanced and no constant-answer bias is observed.

## 9. Coordinate Handling Caveats

**Coordinate normalization and conversion**

- Qwen3-VL-8B-Instruct and Doubao Seed 2.1 Pro output coordinates normalized to the 0–1000 range. These coordinates are converted to target-image pixel coordinates before scoring.
- Gemini 4 Argon and Doubao Seed 2.2 Turbo produce mixed pixel and normalized coordinates across different items. Their predictions are processed using `mixed_auto`:
  - Values less than or equal to 1000 are interpreted as normalized coordinates.
  - Values greater than 1000 are interpreted as pixel coordinates.
  - Coordinates are clamped to image boundaries after conversion.

## 10. Summary

The evaluation results reveal substantial differences in model performance across geometry, affordance, and fluid understanding, as well as across different answer formats.

- **Overall task-group performance:** GPT 6.3 Astra achieves the highest Geometry and Affordance scores, while GPT 6.2 Sol leads in Fluid understanding. Both models also perform strongly across most answer types.
- **Localization and grounding:** GPT 6.3 Astra achieves the highest box F1 and grounding F1 scores. GPT 6.2 Sol and Kimi K3.1 Pro also demonstrate strong localization capabilities, while Doubao Seed 2.1 Pro and GLM-5.4 show competitive grounding performance.
- **Affordance reasoning:** GPT 6.3 Astra and GPT 6.2 Sol lead overall. Kimi K3.1 Pro performs particularly well in part localization, while functional part segmentation remains challenging for several models.
- **Numerical and trajectory reasoning:** Number-based questions, particularly metric-distance estimation, and point-based tasks remain challenging across most models. Future trajectory prediction is another notable weakness in geometry understanding.
- **Fluid understanding:** Visible liquid-flow event recognition is relatively strong across several models, whereas liquid-level change and fluid-property estimation remain less reliable.
- **Response consistency:** Qwen3-VL-8B-Instruct exhibits a pronounced negative-response bias on a specific subset of binary questions. The earlier Claude Fable 5.2 missing-response issue was resolved by rerunning with max_tokens=128000; its updated scores are reflected in this report.

Taken together, the results suggest that current vision-language models are more reliable on object recognition, basic spatial relations, and visible event understanding than on metric-scale estimation, future motion prediction, and fine-grained functional or spatial reasoning. These remaining challenges provide useful directions for further benchmark development and model capability evaluation.