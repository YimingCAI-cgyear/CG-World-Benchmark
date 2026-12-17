# Evaluation

Evaluation toolkit for the **CG-World Scene Understanding Benchmark** test sample ([`test_data_sample/`](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark/tree/main/test_data_sample)).

## Overview

The evaluation pipeline consists of two stages:

1. **Inference** — Submit each sample's question and input image(s) to an OpenAI-compatible vision-language model (VLM) and save the model's predictions.
2. **Scoring** — Evaluate predictions using deterministic metrics for structured answers (choice, bool, number, box, points, and grounding) and an LLM-as-a-Judge approach for free-text responses involving action/function understanding and fluid phenomena.

No unified overall score is defined. Results should be reported separately by task and answer type.

## Files

| File | Description |
| --- | --- |
| `eval_gpt.py` | Run evaluation on a single model, including inference and scoring |
| `eval_ark.py` | Optional batch evaluation runner with per-model output directories, resumable retries, automatic coordinate-format detection, and reasoning-mode controls |
| `scoring.py` | Metric implementations for all answer types; supports offline re-scoring |
| `judge.py` | LLM-as-a-Judge evaluation for free-text action/function and fluid-understanding tasks |
| `summarize_results.py` | Generate cross-model comparison tables under `results/` |
| `.env.example` | Template for API credentials and judge configuration; copy to `.env` before use. The `.env` file is excluded from Git. |

**Requirements:** Python 3.10+ and Pillow.

Install the dependency:

```bash
pip install pillow
```

## Data Format

Each line in `test_data_sample/questions.jsonl` represents one evaluation sample and contains the following fields:

- `question`: Input question text.
- `images`: Ordered list of input image paths.
- `answer_type`: Expected answer format.
- `answer`: Ground-truth answer.
- `meta`: Additional evaluation metadata.
- `task_group`: Task category.
- `task`: Task identifier.
- `subtask`: Subtask identifier.

Only `question` and `images` are provided to the model during inference. Ground-truth answers and evaluation metadata are reserved for scoring.

Coordinates are represented in pixel space relative to the target image, with the origin at the top-left corner. Bounding boxes use the `xyxy` format. Ground-truth masks are evaluator-side annotations and are not provided as model inputs.

See [`test_data_sample/README.md`](https://huggingface.co/datasets/YimingCAI-cgyear/CG-World-Benchmark/tree/main/test_data_sample/README.md) for the complete data specification.

## Quick Start

```bash
# 1. Configure API credentials and evaluation settings
cp eval/.env.example eval/.env

# 2. Preview prompt construction without making API calls
python eval/eval_gpt.py --limit 2 --dry-run

# 3. Evaluate a model
# Supports resumable execution; outputs are saved under eval/results/models/<model>/
python eval/eval_gpt.py \
  --base-url https://your-endpoint/v1 \
  --model <model> \
  --out eval/results/models/<model> \
  --workers 4 \
  --resume

# 4. Optionally run the LLM judge for free-text responses
python eval/judge.py \
  --predictions eval/results/models/<model>/predictions.jsonl \
  --out eval/results/models/<model>/judge.jsonl \
  --summary eval/results/models/<model>/judge_summary.json

# 5. Generate cross-model comparison tables
python eval/summarize_results.py
```

### Useful Options

| Option | Description |
| --- | --- |
| `--limit` | Limit the number of samples to evaluate |
| `--ids` | Evaluate specific sample IDs |
| `--temperature` | Set the model sampling temperature |
| `--max-tokens` | Set the maximum number of generated tokens |
| `--timeout` | Set the API request timeout |
| `--retries` | Configure the number of retries |
| `--resume` | Resume an interrupted evaluation |
| `--dry-run` | Preview prompts without making API calls |
| `--coord-norm {none,1000}` | Configure coordinate normalization |

If a model outputs coordinates normalized to the range [0, 1000] rather than image pixels, use `--coord-norm 1000`. Predictions are converted to pixel coordinates before scoring.

Existing predictions can also be re-scored offline using `eval/scoring.py`, without running model inference again.

## Outputs

Evaluation results are organized as follows:

```text
eval/results/
  summary.md                  # Cross-model summary
  summary.csv
  summary.json
  by_task.csv                 # Results grouped by task
  by_task_group.csv           # Results grouped by task group
  models/
    <model>/
      predictions.jsonl       # Raw model predictions
      scores.jsonl            # Per-sample evaluation scores
      summary.json             # Model-level summary
      summary.md
      judge.jsonl              # Per-sample LLM judge results
      judge_summary.json       # Aggregated LLM judge results
      run_meta.json            # Evaluation configuration and run metadata
```

## Metrics

Different answer types are evaluated using metrics appropriate to their output formats.

| Answer Type | Evaluation Metric |
| --- | --- |
| `choice` | Exact match against the ground-truth option |
| `bool` | Boolean accuracy; balanced accuracy is additionally reported for binary tasks |
| `number` | Accuracy within absolute/relative tolerances, with unit consistency checks; MAE is also reported |
| `box` | F1 score based on maximum bipartite matching at IoU ≥ 0.5; negative samples require an explicit empty prediction. Mean IoU is also reported |
| `points` | Mask-hit rate (`nearest_object`), passable-region hit rate, or ordered waypoint matching with ADE (default tolerance: 40 px) |
| `grounding` | Localization F1 combining instance recall and point precision; action/function understanding is additionally evaluated by an LLM judge where applicable |
| `text` | LLM judge score (0 / 0.5 / 1) |

### LLM-as-a-Judge Evaluation

The LLM judge evaluates **33 free-text samples per model**, covering two categories:

- **Action/function understanding (22 samples)**
  - `affordance_grounding`: 18 samples
  - `functional_part_segmentation`: 4 samples

- **Fluid understanding (11 samples)**
  - `visible_liquid_flow_event`: 9 samples
  - `liquid_column_thickness`: 1 sample
  - `liquid_level_change`: 1 sample

Judge configuration is controlled through the following environment variables:

- `JUDGE_BASE_URL`
- `JUDGE_MODEL`
- `JUDGE_API_KEY`

Equivalent command-line arguments are also supported.

For samples with `answer_type=text`, LLM judge scores serve as the primary evaluation results. Action/function judge scores are recorded separately in `judge.jsonl` and aggregated in `judge_summary.json`.

## Tasks

The test sample covers **18 tasks across three task groups**. Sample counts for each task are available in `test_data_sample/manifest.json`.

| Task Group | Included Tasks | Primary Evaluation Metrics |
| --- | --- | --- |
| `geometry_understanding` | `object_localization`, `egocentric_spatial_relations`, `spatial_relations_layout`, `metric_distance`, `cross_frame_tracking`, `grounded_localization`, `future_trajectory_prediction`, `temporal_change`, `depth_relation`, `visibility_reasoning`, `instance_counting` | Box F1; point/mask hit rate and ordered waypoint matching; choice/bool accuracy; numerical accuracy within tolerance and MAE |
| `affordance_understanding` | `part_localization`, `spatial_affordance`, `affordance_grounding`, `functional_part_segmentation` | Grounding localization F1; LLM judge scores for action/function descriptions; choice accuracy; numerical accuracy within tolerance and MAE |
| `fluid_understanding` | `visible_liquid_flow_event`, `liquid_column_thickness`, `liquid_level_change` | Bool/choice accuracy; numerical accuracy within tolerance and MAE; LLM judge scores for free-text responses |

## Notes

- Samples sharing the same `group_id` must remain in the same data split to prevent cross-split leakage. All samples in the provided test sample are assigned to the `test` split.
- Free-text responses are evaluated using the LLM judge. If the judge model is also included in the benchmark evaluation, its free-text responses will be self-judged.
- The dataset contains commercially produced CG images. Please verify the applicable usage rights and data-sharing policies before submitting images to third-party APIs.