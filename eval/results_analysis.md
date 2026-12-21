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
| Gemini 4 Argon | 0.6454 | 0.4369 | 0.7222 |
| Kimi K3.1 Pro | 0.8217 | 0.6769 | 0.6944 |
| Doubao Seed 2.1 Pro | 0.7561 | 0.6845 | 0.5833 |
| Doubao Seed 2.2 Turbo | 0.7592 | 0.4799 | 0.7778 |
| DeepSeek v4.1 Flash | 0.6981 | 0.4066 | 0.6944 |
| GLM-5.4 | 0.7800 | 0.6696 | 0.6667 |
| Qwen3-VL-8B-Instruct | 0.5290 | 0.4127 | 0.5556 |

**Key observations:**

- **Geometry understanding:** GPT 6.3 Astra achieves the highest score (0.9173), followed by GPT 6.2 Sol (0.8739) and Kimi K3.1 Pro (0.8217).
- **Affordance understanding:** GPT 6.2 Sol leads (0.7591), followed by GPT 6.3 Astra (0.7521); Doubao Seed 2.1 Pro (0.6845), Kimi K3.1 Pro (0.6769), Claude Fable 5.2 (0.6744), and GLM-5.4 (0.6696) form a close next tier.
- **Fluid understanding:** GPT 6.3 Astra and Doubao Seed 2.2 Turbo tie for the highest score (0.7778), followed by Claude Fable 5.2 (0.7500); GPT 6.2 Sol and Gemini 4 Argon are tied at 0.7222.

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
| Gemini 4 Argon | 0.9286 | 0.5322 | 0.8699 | 0.6897 | 0.3039 | 0.3475 | 0.7273 |
| Kimi K3.1 Pro | 0.8571 | 0.8552 | 0.9228 | 0.8139 | 0.3725 | 0.6836 | 0.6818 |
| Doubao Seed 2.1 Pro | 0.8571 | 0.8120 | 0.8902 | 0.8268 | 0.2353 | 0.4548 | 0.5000 |
| Doubao Seed 2.2 Turbo | 0.9643 | 0.7702 | 0.9309 | 0.4971 | 0.2353 | 0.4689 | 0.8182 |
| DeepSeek v4.1 Flash | 0.7679 | 0.6448 | 0.8618 | 0.5197 | 0.3922 | 0.4972 | 0.6818 |
| GLM-5.4 | 0.8393 | 0.8518 | 0.8780 | 0.7959 | 0.2941 | 0.4972 | 0.6364 |
| Qwen3-VL-8B-Instruct | 0.5893 | 0.6197 | 0.6016 | 0.4509 | 0.1765 | 0.1158 | 0.4545 |

**Key observations:**

- **Binary reasoning (`bool` / `choice`):** GPT 6.3 Astra, GPT 6.2 Sol, and Doubao Seed 2.2 Turbo achieve the strongest results, with scores above 0.92 in both categories.
- **Bounding-box localization (`box`):** GPT 6.3 Astra leads with an F1 score of 0.8978, followed by GPT 6.2 Sol (0.8899) and Kimi K3.1 Pro (0.8552).
- **Visual grounding (`grounding`):** GPT 6.2 Sol achieves the highest score (0.9081), followed by GPT 6.3 Astra (0.8792) and Doubao Seed 2.1 Pro (0.8268). Kimi K3.1 Pro (0.8139) and GLM-5.4 (0.7959) also perform relatively strongly.
- **Numerical reasoning (`number`):** GPT 6.3 Astra performs substantially better than the other models, with a score of 0.8529; GPT 6.2 Sol is second (0.5588). Most models show considerable difficulty with numerical estimation and metric-distance questions.
- **Point-based reasoning (`points`):** GPT 6.3 Astra, GPT 6.2 Sol, and Kimi K3.1 Pro achieve relatively strong results, although performance remains lower than in binary and box-based tasks.
- **Free-text fluid responses (`text`):** GPT 6.3 Astra and Doubao Seed 2.2 Turbo achieve the highest score (0.8182), followed by GPT 6.2 Sol and Gemini 4 Argon (each 0.7273).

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
| Kimi K3.1 Pro | 0.9583 | 1.0000 | 0.8678 | 0.3860 | 0.7692 | 0.6667 | 0.3913 | 0.8836 | 0.9681 | 0.8571 | 1.0000 |
| Doubao Seed 2.1 Pro | 0.8403 | 0.8889 | 0.8506 | 0.0702 | 0.6923 | 1.0000 | 0.2283 | 0.8453 | 0.8936 | 0.8571 | 1.0000 |
| Doubao Seed 2.2 Turbo | 0.8750 | 1.0000 | 0.9023 | 0.1930 | 0.6667 | 1.0000 | 0.2283 | 0.7761 | 0.9468 | 0.7857 | 1.0000 |
| DeepSeek v4.1 Flash | 0.8194 | 1.0000 | 0.7529 | 0.1754 | 0.6410 | 1.0000 | 0.4022 | 0.6619 | 0.9255 | 0.7857 | 1.0000 |
| GLM-5.4 | 0.8889 | 1.0000 | 0.7931 | 0.1228 | 0.7436 | 0.6667 | 0.3043 | 0.8858 | 0.9574 | 0.8571 | 1.0000 |
| Qwen3-VL-8B-Instruct | 0.2014 | 1.0000 | 0.4713 | 0.0175 | 0.5128 | 1.0000 | 0.1630 | 0.7195 | 0.7181 | 0.5714 | 0.5714 |

**Key observations:**

- **Strong performance in basic geometric reasoning:** Most models achieve high scores in `depth_relation`, `instance_counting`, and `visibility_reasoning`, suggesting relatively strong capabilities in these task settings.
- **Cross-frame tracking:** GPT 6.3 Astra achieves the highest score (0.9653), followed closely by Kimi K3.1 Pro (0.9583), demonstrating strong performance in tracking objects across frames.
- **Egocentric spatial relations:** GPT 6.3 Astra leads with 0.9368, followed by GPT 6.2 Sol (0.9195), Doubao Seed 2.2 Turbo (0.9023), Kimi K3.1 Pro (0.8678), and Gemini 4 Argon and Doubao Seed 2.1 Pro (each 0.8506).
- **Future trajectory prediction:** This is a challenging task for nearly all models. Even the highest score, achieved by GPT 6.3 Astra and GPT 6.2 Sol, is only 0.4035. Gemini 4 Argon obtains no correct predictions.
- **Metric distance estimation:** GPT 6.3 Astra achieves a notably higher score (0.9239) than the other models. Most alternatives remain below 0.50, indicating substantial limitations in metric-scale spatial estimation.
- **Spatial relations and layout:** GPT 6.2 Sol, Kimi K3.1 Pro, GPT 6.3 Astra, and GLM-5.4 perform strongly, with scores above 0.95.

Overall, geometry understanding results indicate that recognizing spatial relationships and tracking visible objects are relatively well-developed capabilities, whereas predicting future motion and estimating metric distances remain challenging.

### 5.2 Affordance Understanding

| Model | affordance_grounding | functional_part_segmentation | object_localization | part_localization | spatial_affordance |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT 6.3 Astra | 0.7971 | 0.8106 | 0.9190 | 0.6604 | 0.7163 |
| GPT 6.2 Sol | 0.8476 | 0.8334 | 0.9248 | 0.6310 | 0.7208 |
| Claude Opus 5.5 | 0.7478 | 0.4595 | 0.8250 | 0.5425 | 0.4991 |
| Claude Sonnet 5.5 | 0.6930 | 0.5333 | 0.8165 | 0.5616 | 0.4941 |
| Claude Fable 5.2 | 0.6728 | 0.5881 | 0.8556 | 0.6138 | 0.6192 |
| Gemini 4 Argon | 0.7761 | 0.6667 | 0.6178 | 0.2031 | 0.4524 |
| Kimi K3.1 Pro | 0.7434 | 0.5333 | 0.8836 | 0.5995 | 0.5862 |
| Doubao Seed 2.1 Pro | 0.8831 | 0.2500 | 0.8453 | 0.5660 | 0.6644 |
| Doubao Seed 2.2 Turbo | 0.5278 | 0.3818 | 0.7761 | 0.5599 | 0.2875 |
| DeepSeek v4.1 Flash | 0.4537 | 0.5476 | 0.6619 | 0.2410 | 0.4592 |
| GLM-5.4 | 0.8049 | 0.4500 | 0.8858 | 0.5580 | 0.5713 |
| Qwen3-VL-8B-Instruct | 0.5954 | 0.4167 | 0.7195 | 0.3427 | 0.3138 |

**Key observations:**

- **Affordance grounding:** Doubao Seed 2.1 Pro achieves the highest score (0.8831), followed by GPT 6.2 Sol (0.8476) and GLM-5.4 (0.8049).
- **Functional part segmentation:** GPT 6.2 Sol achieves the highest score (0.8334), followed by GPT 6.3 Astra (0.8106) and Gemini 4 Argon (0.6667). Several models show substantial limitations in identifying functional object parts.
- **Object localization:** GPT 6.2 Sol and GPT 6.3 Astra achieve the highest scores (0.9248 and 0.9190), indicating strong performance in locating objects relevant to affordance tasks.
- **Part localization:** GPT 6.3 Astra achieves the highest score (0.6604), followed by GPT 6.2 Sol (0.6310) and Claude Fable 5.2 (0.6138).
- **Spatial affordance:** GPT 6.2 Sol leads (0.7208), followed by GPT 6.3 Astra (0.7163) and Doubao Seed 2.1 Pro (0.6644).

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
| Kimi K3.1 Pro | 0.5000 | 0.0000 | 0.8214 |
| Doubao Seed 2.1 Pro | 0.5000 | 0.0000 | 0.6786 |
| Doubao Seed 2.2 Turbo | 0.5000 | 0.5000 | 0.8571 |
| DeepSeek v4.1 Flash | 0.5000 | 0.0000 | 0.8214 |
| GLM-5.4 | 0.5000 | 0.0000 | 0.7857 |
| Qwen3-VL-8B-Instruct | 0.5000 | 0.0000 | 0.6429 |

**Key observations:**

- **Visible liquid flow events:** GPT 6.3 Astra and Doubao Seed 2.2 Turbo achieve the highest score (0.8571), followed by Claude Sonnet 5.5, Claude Fable 5.2, DeepSeek v4.1 Flash, and Kimi K3.1 Pro (all 0.8214).
- **Liquid column thickness:** All models obtain the same score (0.5000).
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
| Gemini 4 Argon | 0.5493 | 0.5000 | 353.3000 | 2.3573 | 0.7316 | 0.6905 | 0.7119 | 0.5593 |
| Kimi K3.1 Pro | 0.8214 | 0.8342 | 125.2100 | 1.8221 | 0.8663 | 0.8195 | 0.8305 | 0.5932 |
| Doubao Seed 2.1 Pro | 0.7823 | 0.7826 | 186.4100 | 2.7201 | 0.8550 | 0.8385 | 0.8305 | 0.6271 |
| Doubao Seed 2.2 Turbo | 0.7017 | 0.7500 | 187.5100 | 2.7823 | 0.5358 | 0.5044 | 0.5085 | 0.4237 |
| DeepSeek v4.1 Flash | 0.5863 | 0.6005 | 150.7700 | 1.9238 | 0.5989 | 0.4908 | 0.5763 | 0.3390 |
| GLM-5.4 | 0.7701 | 0.8234 | 174.4100 | 2.4897 | 0.8663 | 0.7838 | 0.8305 | 0.4915 |
| Qwen3-VL-8B-Instruct | 0.6130 | 0.5679 | 232.9600 | 3.4709 | 0.5433 | 0.4313 | 0.5254 | 0.2542 |

**Key observations:**

- **Bounding-box accuracy:** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest box IoU and exact-match accuracy, consistent with their leading box F1 scores.
- **Point prediction:** Kimi K3.1 Pro achieves the lowest average displacement error (125.21 px), followed by GPT 6.2 Sol (125.98 px) and GPT 6.3 Astra (128.32 px). The same three models form the top three in point-task score, but in a different order (GPT 6.3 Astra first); ADE measures average positional displacement, whereas point-task scores also depend on item-level success criteria.
- **Numerical estimation:** GPT 6.3 Astra achieves the lowest number MAE (0.7235), indicating substantially better numerical estimation than the other models.
- **Grounding:** GPT 6.2 Sol leads in both recall (0.9331) and precision (0.9160); GPT 6.3 Astra is close (recall 0.9313, precision 0.8846), while Doubao Seed 2.1 Pro, Kimi K3.1 Pro, and GLM-5.4 also demonstrate relatively strong grounding performance.
- **All-instance coverage:** GPT 6.3 Astra and GPT 6.2 Sol achieve the highest all-instance hit rate (both 0.9153), suggesting stronger performance in identifying all relevant instances rather than only a subset.
- **Exact localization:** GPT 6.2 Sol leads (0.7627), followed by GPT 6.3 Astra (0.7288) and Doubao Seed 2.1 Pro (0.6271).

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
| Kimi K3.1 Pro | 0.7879 |
| Doubao Seed 2.1 Pro | 0.7424 |
| Doubao Seed 2.2 Turbo | 0.7727 |
| DeepSeek v4.1 Flash | 0.8030 |
| GLM-5.4 | 0.8030 |
| Qwen3-VL-8B-Instruct | 0.5303 |

**Key observations:**

- GPT 6.3 Astra achieves the highest judge score (0.8182), followed by DeepSeek v4.1 Flash and GLM-5.4 (each 0.8030).
- Claude Fable 5.2 and Kimi K3.1 Pro achieve 0.7879, followed by GPT 6.2 Sol and Doubao Seed 2.2 Turbo (each 0.7727).
- Claude Sonnet 5.5 achieves 0.7576, followed by Doubao Seed 2.1 Pro (0.7424), Gemini 4 Argon (0.7273), and Claude Opus 5.5 (0.6970).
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
| Kimi K3.1 Pro | 22 / 34 / 0 | 0.6071 | 117 / 100 / 0 | 0.5392 |
| Doubao Seed 2.1 Pro | 20 / 36 / 0 | 0.6429 | 126 / 91 / 0 | 0.5806 |
| Doubao Seed 2.2 Turbo | 24 / 32 / 0 | 0.5714 | 118 / 99 / 0 | 0.5438 |
| DeepSeek v4.1 Flash | 23 / 33 / 0 | 0.5893 | 118 / 99 / 0 | 0.5438 |
| GLM-5.4 | 29 / 27 / 0 | 0.5179 | 113 / 104 / 0 | 0.5207 |
| Qwen3-VL-8B-Instruct | 5 / 51 / 0 | 0.9107 | 93 / 124 / 0 | 0.5714 |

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

- Bool majority shares range from approximately 52% to 66%.
- Binary-choice majority shares range from approximately 51% to 58%.

No comparable overall constant-answer behavior is observed.

**Small-subset majority preferences**

Some models consistently select the majority ground-truth answer on small fixed-option subsets. For example:

- On `同一侧 / 两侧`, several models consistently select `两侧`, achieving 5/5 correct; in contrast, Doubao Seed 2.1 Pro consistently selects `同一侧` and scores 0/5.
- On `明显增大 / 明显减小`, where the ground-truth distribution is 4:2, Doubao Seed 2.2 Turbo, GLM-5.4, and Claude Fable 5.2 each select `明显增大` 4 times and `明显减小` 2 times (6/6 correct); Doubao Seed 2.1 Pro and Claude Opus 5.5 each select `明显增大` 5 times and `明显减小` once.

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

- **Overall task-group performance:** GPT 6.3 Astra achieves the highest Geometry score (0.9173) and shares the highest Fluid score (0.7778) with Doubao Seed 2.2 Turbo, while GPT 6.2 Sol leads Affordance (0.7591); GPT 6.3 Astra ranks second in Affordance and GPT 6.2 Sol ranks second in Geometry.
- **Localization and grounding:** GPT 6.3 Astra achieves the highest box F1, while GPT 6.2 Sol achieves the highest grounding F1 (with GPT 6.3 Astra second). Kimi K3.1 Pro also demonstrates strong localization capabilities, while Doubao Seed 2.1 Pro and GLM-5.4 show competitive grounding performance.
- **Affordance reasoning:** GPT 6.3 Astra and GPT 6.2 Sol lead overall. GPT 6.3 Astra performs particularly well in part localization, while functional part segmentation remains challenging for several models.
- **Numerical and trajectory reasoning:** Number-based questions, particularly metric-distance estimation, and point-based tasks remain challenging across most models. Future trajectory prediction is another notable weakness in geometry understanding.
- **Fluid understanding:** Visible liquid-flow event recognition is relatively strong across several models, whereas liquid-level change and fluid-property estimation remain less reliable.
- **Response consistency:** Qwen3-VL-8B-Instruct exhibits a pronounced negative-response bias on a specific subset of binary questions; Doubao Seed 2.1 Pro consistently chooses `同一侧` on the five-item `同一侧 / 两侧` subset (0/5 correct).

Taken together, the results suggest that current vision-language models are more reliable on object recognition, basic spatial relations, and visible event understanding than on metric-scale estimation, future motion prediction, and fine-grained functional or spatial reasoning. These remaining challenges provide useful directions for further benchmark development and model capability evaluation.