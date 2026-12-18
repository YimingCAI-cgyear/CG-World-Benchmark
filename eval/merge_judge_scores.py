# -*- coding: utf-8 -*-
"""Merge LLM-judge text scores into a model's scores.jsonl and summary files.

Usage:
  python eval/merge_judge_scores.py --model-dir eval/results/models/claude-opus-5-5
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import eval_gpt  # noqa: E402
import scoring  # noqa: E402


def default_questions():
    candidates = [
        os.path.join(REPO, "test_data_sample", "questions.jsonl"),
        r"D:/git_file/test_data_sample/questions.jsonl",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--questions", default=default_questions())
    ap.add_argument("--model", default=None)
    ap.add_argument("--endpoint", default="")
    ap.add_argument("--coord-norm", choices=["auto", "none", "1000", "mixed_auto"], default="auto",
                    help="override coordinate convention for prediction rows before scoring")
    args = ap.parse_args()

    base_dir = os.path.dirname(os.path.abspath(args.questions))
    model = args.model or os.path.basename(os.path.normpath(args.model_dir))
    d = args.model_dir
    qs = [json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip()]
    rows = [json.loads(l) for l in open(os.path.join(d, "predictions.jsonl"), encoding="utf-8") if l.strip()]
    if args.coord_norm != "auto":
        for r in rows:
            if r.get("error") is None:
                r["coord_norm"] = args.coord_norm
        with open(os.path.join(d, "predictions.jsonl"), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    latest = {r["id"]: r for r in rows}
    jpath = os.path.join(d, "judge.jsonl")
    jmap = {}
    if os.path.exists(jpath):
        jmap = {r["id"]: r for r in (json.loads(l) for l in open(jpath, encoding="utf-8") if l.strip())}

    scored = []
    for q in qs:
        row = latest.get(q["id"])
        if row is None or row.get("error") is not None:
            continue
        if q["answer_type"] == "text":
            jr = jmap.get(q["id"])
            if jr is None or jr.get("judge_score") is None:
                sc, det = None, {"evaluation": "llm_judge", "error": "missing judge score"}
            else:
                sc = float(jr["judge_score"])
                det = {"evaluation": "llm_judge", "judge_score": sc,
                       "prompt_type": jr.get("prompt_type"), "reason": jr.get("reason")}
        else:
            pred = scoring.pred_from_record(q, row)
            sc, det = scoring.score_item(q, pred, base_dir)
        scored.append({"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                       "subtask": q.get("subtask"), "answer_type": q["answer_type"],
                       "score": None if sc is None else round(sc, 4), "detail": det})

    with open(os.path.join(d, "scores.jsonl"), "w", encoding="utf-8") as f:
        for r in scored:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = scoring.aggregate(scored)
    summary["missing_predictions"] = len(qs) - len(scored)
    summary["model"] = model
    if args.coord_norm != "auto":
        summary["coord_norm"] = args.coord_norm
    json.dump(summary, open(os.path.join(d, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    eval_gpt.write_summary_md(summary, d, len(qs) - len(scored), model, args.endpoint)
    print("scored", summary["scored_items"], "missing", summary["missing_predictions"])
    print("by_task_group", {k: round(v["score"], 4) for k, v in summary["by_task_group"].items()})
    print("by_answer_type", {k: round(v["score"], 4) for k, v in summary["by_answer_type"].items()})
    print("by_task", json.dumps({k: round(v["score"], 4) for k, v in summary["by_task"].items()},
                                ensure_ascii=False))


if __name__ == "__main__":
    main()
