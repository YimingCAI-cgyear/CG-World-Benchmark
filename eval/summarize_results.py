# -*- coding: utf-8 -*-
"""Build final summary tables for the CG-World benchmark evaluation results.

Reads per-model result directories under ``eval/results/models/<model>/``
(each containing summary.json and judge_summary.json) and writes:

  summary.json      full summaries for all models, keyed by model name
  summary.csv       one row per model with main + secondary + judge metrics
  by_task.csv       per-model task scores
  by_task_group.csv per-model task-group scores
  summary.md        human-readable Markdown report

Usage:
  python eval/summarize_results.py
  python eval/summarize_results.py --results-dir eval/results
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

MAIN_COLS = [
    ("bool", ("by_answer_type", "bool", "score")),
    ("box_f1", ("by_answer_type", "box", "score")),
    ("choice", ("by_answer_type", "choice", "score")),
    ("grounding_f1", ("by_answer_type", "grounding", "score")),
    ("number", ("by_answer_type", "number", "score")),
    ("points", ("by_answer_type", "points", "score")),
    ("text_judge", ("by_answer_type", "text", "score")),
    ("box_mean_iou", ("box", "mean_iou")),
    ("box_exact_acc", ("box", "exact_match_accuracy")),
    ("points_ade_px", ("points", "ade_px")),
    ("number_mae", ("number", "mae")),
    ("grounding_recall", ("grounding", "instance_recall_mean")),
    ("grounding_precision", ("grounding", "point_precision_mean")),
]


def dig(d, path):
    x = d
    for k in path:
        if not isinstance(x, dict) or k not in x:
            return None
        x = x[k]
    return x


def load_models(results_dir):
    models_dir = os.path.join(results_dir, "models")
    out = {}
    if not os.path.isdir(models_dir):
        return out
    for model in sorted(os.listdir(models_dir)):
        d = os.path.join(models_dir, model)
        if not os.path.isdir(d) or not os.path.exists(os.path.join(d, "summary.json")):
            continue
        summary = json.load(open(os.path.join(d, "summary.json"), encoding="utf-8"))
        jp = os.path.join(d, "judge_summary.json")
        judge = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else None
        out[model] = {"summary": summary, "judge": judge,
                      "directory": os.path.relpath(d, results_dir)}
    return out


def judge_overall(j):
    """Overall LLM-judge mean over all judged items (weighted by item count)."""
    if not isinstance(j, dict):
        return None
    total = 0.0
    n = 0
    for kind in ("action", "text"):
        rec = (j.get("by_kind") or {}).get(kind) or {}
        sc = rec.get("score")
        cnt = rec.get("items") or 0
        if sc is not None and cnt:
            total += sc * cnt
            n += cnt
    return total / n if n else None


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return "%.4f" % x
    return str(x)


def write_outputs(results_dir, models):
    out_json = {
        "question_set": "CG-World benchmark test sample",
        "metric_notes": [
            "No single overall score is defined; report per task / answer type.",
            "Each per-model summary comes from eval/scoring.py; judge comes from eval/judge.py "
            "(Qwen3-VL-8B-Instruct, mean over 33 free-text action/text items per model).",
        ],
        "models": models,
    }
    json.dump(out_json, open(os.path.join(results_dir, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    cols = ["model", "scored_items"] + [c[0] for c in MAIN_COLS] + [
        "judge_overall", "judge_errors"]
    with open(os.path.join(results_dir, "summary.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for model, rec in sorted(models.items()):
            s = rec["summary"]
            j = rec.get("judge") or {}
            row = [model, s.get("scored_items")]
            for _, path in MAIN_COLS:
                row.append(fmt(dig(s, path)))
            row += [fmt(judge_overall(j)), fmt(j.get("errors"))]
            w.writerow(row)

    tasks = sorted({t for rec in models.values() for t in rec["summary"].get("by_task", {})})
    with open(os.path.join(results_dir, "by_task.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model"] + tasks)
        for model, rec in sorted(models.items()):
            bt = rec["summary"].get("by_task", {})
            w.writerow([model] + [fmt(dig(bt, (t, "score"))) for t in tasks])

    groups = sorted({g for rec in models.values()
                     for g in rec["summary"].get("by_task_group", {})})
    with open(os.path.join(results_dir, "by_task_group.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model"] + groups)
        for model, rec in sorted(models.items()):
            bg = rec["summary"].get("by_task_group", {})
            w.writerow([model] + [fmt(dig(bg, (g, "score"))) for g in groups])

    lines = [
        "# CG-World evaluation summary", "",
        "- Question set: CG-World benchmark test sample (`test_data_sample/`)",
        "- Models: %d" % len(models),
        "- No single overall score is defined; metrics are reported per task / answer type.", "",
        "## By answer type", "",
        "| Model | bool | box F1 | choice | grounding | number | points | text judge |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for model, rec in sorted(models.items()):
        s = rec["summary"]
        bt = s.get("by_answer_type", {})
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            model, *[fmt(dig(bt, (k, "score"))) for k in
                     ("bool", "box", "choice", "grounding", "number", "points", "text")]))
    lines += ["", "## By task group (item-level mean; mixed answer types)", "",
              "| Model | geometry_understanding | affordance_understanding | fluid_understanding |",
              "| --- | ---: | ---: | ---: |"]
    for model, rec in sorted(models.items()):
        bg = rec["summary"].get("by_task_group", {})
        lines.append("| %s | %s | %s | %s |" % (
            model, fmt(dig(bg, ("geometry_understanding", "score"))),
            fmt(dig(bg, ("affordance_understanding", "score"))),
            fmt(dig(bg, ("fluid_understanding", "score")))))
    lines += ["", "## Secondary metrics", "",
              "| Model | box IoU | points ADE px | number MAE | grounding recall | grounding precision |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for model, rec in sorted(models.items()):
        s = rec["summary"]
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            model, fmt(dig(s, ("box", "mean_iou"))), fmt(dig(s, ("points", "ade_px"))),
            fmt(dig(s, ("number", "mae"))), fmt(dig(s, ("grounding", "instance_recall_mean"))),
            fmt(dig(s, ("grounding", "point_precision_mean")))))
    lines += ["", "## LLM judge (Qwen3-VL-8B-Instruct; 33 action/text items)", "",
              "| Model | LLM judge |", "| --- | ---: |"]
    for model, rec in sorted(models.items()):
        j = rec.get("judge") or {}
        lines.append("| %s | %s |" % (model, fmt(judge_overall(j))))
    lines += ["", "Full per-model files are under `models/<model>/` "
              "(predictions.jsonl, scores.jsonl, summary.json, summary.md, judge.jsonl, "
              "judge_summary.json, run_meta.json).", ""]
    open(os.path.join(results_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Summarize CG-World evaluation results.")
    ap.add_argument("--results-dir", default=os.path.join(HERE, "results"))
    args = ap.parse_args()
    models = load_models(args.results_dir)
    if not models:
        print("No model result directories found under",
              os.path.join(args.results_dir, "models"), file=sys.stderr)
        sys.exit(1)
    write_outputs(args.results_dir, models)
    print("summarized %d models -> %s" % (len(models), args.results_dir))
    for f in ("summary.json", "summary.csv", "by_task.csv", "by_task_group.csv", "summary.md"):
        print("  wrote", os.path.join(args.results_dir, f))


if __name__ == "__main__":
    main()
