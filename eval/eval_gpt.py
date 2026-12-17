# -*- coding: utf-8 -*-
"""Evaluate the CG-World benchmark test sample with an OpenAI-compatible vision chat API.

API key is read from (in order):
  1. environment variable TEAMOROUTER_API_KEY (or OPENAI_API_KEY)
  2. .env file next to this script (eval/.env)
  3. .env file in the repository root

.env example:
  TEAMOROUTER_API_KEY=sk-...
  TEAMOROUTER_BASE_URL=https://api.teamorouter.ai/v1
  TEAMOROUTER_MODEL=gpt-6.3-astra

Usage:
  # dry run: print requests without calling the API
  python eval/eval_gpt.py --limit 2 --dry-run
  # full run on TeamRouter (resumable)
  python eval/eval_gpt.py --out eval/results/run1 --resume
  # local evaluated model (no API key needed, e.g. Qwen3-VL-8B-Instruct;
  # Qwen3-VL emits 0-1000 normalized coordinates -> --coord-norm 1000)
  python eval/eval_gpt.py --base-url http://192.168.68.122:8000/v1 \
      --model Qwen3-VL-8B-Instruct --coord-norm 1000 \
      --out eval/results/qwen3vl_run1 --workers 2
  # score existing predictions only
  python eval/scoring.py --predictions eval/results/run1/predictions.jsonl
"""
import argparse
import base64
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from scoring import parse_model_output, score_item, aggregate, pred_from_record  # noqa: E402

DEFAULT_BASE_URL = "https://api.teamorouter.ai/v1"
DEFAULT_MODEL = "gpt-6.3-astra"

SYSTEM_PROMPT = """你是场景理解视觉问答评测助手。你会收到一张或多张图像以及一个中文问题，请依据图像内容作答。
只输出一个 JSON 对象，不要输出 Markdown 代码块、解释或任何多余文字。
坐标规则：像素坐标，原点在图像左上角，x 向右、y 向下，范围限定在对应图像的宽高内（每张图前会标注序号和宽高）。"""

FORMAT_HINT = {
    "choice": '请从所给选项中选择一个，只输出 JSON：{"answer": "<选项原文>"}',
    "bool": '请判断，只输出 JSON：{"answer": true} 或 {"answer": false}（true 表示成立/是/能，false 表示不成立/否/不能）',
    "number": '请给出数值，只输出 JSON：{"answer": <数值>, "unit": "<单位>"}（单位按题目要求，如 m、cm、个）',
    "text": '请简要回答，只输出 JSON：{"answer": "<简短答案>"}',
    "box": '请用边界框标出目标，坐标为对应图像像素的左上与右下角 [x1,y1,x2,y2]，只输出 JSON：{"boxes": [[x1,y1,x2,y2], ...]}；画面中没有目标时输出 {"boxes": []}',
    "points": '请给出像素点坐标，只输出 JSON：{"points": [[x,y], ...]}，按题目要求的顺序与数量输出',
    "grounding": '请在目标可见区域内给出若干像素点；若题目要求说明动作类别，请同时用简短词说明动作类别。只输出 JSON：{"points": [[x,y], ...], "action": "<动作类别>"}',
}


def load_env():
    for path in (os.path.join(HERE, ".env"), os.path.join(REPO, ".env")):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            os.environ.setdefault(k, v)


def image_mime(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    return "application/octet-stream"


def b64_image(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def build_user_content(q, base_dir):
    content = []
    for idx, im in enumerate(q["images"], 1):
        p = os.path.join(base_dir, im["path"])
        content.append({"type": "text", "text": "图像%d（%d×%d）：" % (idx, im["width"], im["height"])})
        content.append({"type": "image_url",
                        "image_url": {"url": "data:%s;base64,%s" % (image_mime(p), b64_image(p))}})
    text = "问题：" + q["question"]
    choices = (q.get("answer") or {}).get("choices")
    if q["answer_type"] in ("choice", "bool") and choices:
        text += "\n选项：" + " / ".join(str(c) for c in choices)
    text += "\n" + FORMAT_HINT.get(q["answer_type"], "")
    content.append({"type": "text", "text": text})
    return content


def call_api(base_url, api_key, model, messages, timeout=180, temperature=0, max_tokens=512):
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = urllib.request.Request(
        url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
        headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    msg = data["choices"][0]["message"]
    content = msg.get("content")
    if isinstance(content, list):
        content = "".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    return content or "", data.get("usage")


def run_one(q, base_dir, cfg):
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_content(q, base_dir)}]
    if cfg["dry_run"]:
        size = sum(len(str(m)) for m in messages)
        return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                "answer_type": q["answer_type"], "dry_run": True, "message_chars": size}
    last_err = None
    for attempt in range(cfg["retries"] + 1):
        t0 = time.time()
        try:
            raw, usage = call_api(cfg["base_url"], cfg["api_key"], cfg["model"], messages,
                                  timeout=cfg["timeout"], temperature=cfg["temperature"],
                                  max_tokens=cfg["max_tokens"])
            parsed = parse_model_output(q["answer_type"], raw)
            return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                    "answer_type": q["answer_type"], "response_raw": raw, "parsed": parsed,
                    "coord_norm": cfg["coord_norm"],
                    "usage": usage, "latency_s": round(time.time() - t0, 2), "error": None}
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "ignore")[:500]
            except Exception:
                pass
            last_err = "HTTP %s: %s" % (e.code, detail)
            if e.code not in (408, 409, 429, 500, 502, 503, 504):
                break
        except Exception as e:  # network / timeout / parse
            last_err = "%s: %s" % (type(e).__name__, e)
        time.sleep(min(2 ** attempt, 30))
    return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
            "answer_type": q["answer_type"], "response_raw": None, "parsed": None,
            "coord_norm": cfg["coord_norm"], "error": last_err}


def write_summary_md(summary, out_dir, n_errors, model, base_url):
    lines = ["# Evaluation summary", "",
             "- model: `%s`" % model, "- endpoint: `%s`" % base_url,
             "- scored items: %d, API errors: %d" % (summary.get("scored_items", 0), n_errors), "",
             "No single overall score is defined; metrics are reported per task group, task, and answer type.", "",
             "## By task group", "", "| Task group | Items | Score |", "| --- | ---: | ---: |"]
    for k, v in summary.get("by_task_group", {}).items():
        lines.append("| %s | %d | %.4f |" % (k, v["items"], v["score"]))
    lines += ["", "## By task", "", "| Task | Items | Score | Balanced acc. |", "| --- | ---: | ---: | ---: |"]
    for k, v in summary.get("by_task", {}).items():
        ba = v.get("balanced_accuracy")
        lines.append("| %s | %d | %.4f | %s |" % (k, v["items"], v["score"], "%.4f" % ba if ba is not None else "-"))
    lines += ["", "## By answer type", "", "| Answer type | Items | Score |", "| --- | ---: | ---: |"]
    for k, v in summary.get("by_answer_type", {}).items():
        lines.append("| %s | %d | %.4f |" % (k, v["items"], v["score"]))
    for key in ("number", "text", "box", "points", "grounding"):
        if key in summary:
            lines += ["", "## %s metrics" % key, "", "```json", json.dumps(summary[key], ensure_ascii=False, indent=2), "```"]
    lines += ["", "Metrics are defined in `eval/scoring.py`; scores are per task and are not a single leaderboard."]
    open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    load_env()
    ap = argparse.ArgumentParser(description="Call GPT via TeamRouter API on the CG-World test sample.")
    ap.add_argument("--questions", default=os.path.join(REPO, "test_data_sample", "questions.jsonl"))
    ap.add_argument("--out", default=None, help="output directory (default eval/results/run_<timestamp>)")
    ap.add_argument("--base-url", default=os.environ.get("TEAMOROUTER_BASE_URL", DEFAULT_BASE_URL))
    ap.add_argument("--api-key", default=os.environ.get("TEAMOROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY"))
    ap.add_argument("--model", default=os.environ.get("TEAMOROUTER_MODEL", DEFAULT_MODEL))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="only run the first N records (0 = all)")
    ap.add_argument("--ids", default=None, help="comma-separated question ids to run")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--resume", action="store_true", help="skip ids already present in predictions.jsonl")
    ap.add_argument("--dry-run", action="store_true", help="build messages but do not call the API")
    ap.add_argument("--coord-norm", choices=["none", "1000"], default="none",
                    help="coordinate convention of the evaluated model: none (pixels output as "
                         "requested) or 1000 (model emits 0-1000 normalized, e.g. Qwen3-VL)")
    args = ap.parse_args()

    base_dir = os.path.dirname(os.path.abspath(args.questions))
    qs = [json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip()]
    if args.ids:
        wanted = set(x.strip() for x in args.ids.split(",") if x.strip())
        qs = [q for q in qs if q["id"] in wanted]
    if args.limit:
        qs = qs[:args.limit]

    needs_key = "teamorouter" in args.base_url.lower()
    if not args.dry_run and needs_key and not args.api_key:
        print("ERROR: no API key. Put TEAMOROUTER_API_KEY=... in eval/.env (see eval/.env.example).", file=sys.stderr)
        sys.exit(2)

    out_dir = args.out or os.path.join(HERE, "results", "run_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out_dir, exist_ok=True)
    pred_path = os.path.join(out_dir, "predictions.jsonl")
    done = set()
    if args.resume and os.path.exists(pred_path):
        for l in open(pred_path, encoding="utf-8"):
            if l.strip():
                d = json.loads(l)
                if d.get("error") is None:
                    done.add(d["id"])
    qs = [q for q in qs if q["id"] not in done]

    print("model=%s base_url=%s questions=%d out=%s" % (args.model, args.base_url, len(qs), out_dir))
    cfg = {"base_url": args.base_url, "api_key": args.api_key, "model": args.model,
           "timeout": args.timeout, "retries": args.retries, "temperature": args.temperature,
           "max_tokens": args.max_tokens, "dry_run": args.dry_run,
           "coord_norm": args.coord_norm}

    lock = threading.Lock()
    n_err = 0
    if args.dry_run:
        for q in qs:
            r = run_one(q, base_dir, cfg)
            print(json.dumps({k: r[k] for k in r if k not in ("parsed",)}, ensure_ascii=False)[:300])
        return

    with open(pred_path, "a", encoding="utf-8") as pf:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_one, q, base_dir, cfg): q for q in qs}
            for i, fut in enumerate(as_completed(futs), 1):
                r = fut.result()
                with lock:
                    pf.write(json.dumps(r, ensure_ascii=False) + "\n")
                    pf.flush()
                if r.get("error"):
                    n_err += 1
                if i % 20 == 0 or i == len(qs):
                    print("  %d/%d done (errors=%d)" % (i, len(qs), n_err))

    # score all predictions for this run
    preds = {}
    for l in open(pred_path, encoding="utf-8"):
        if l.strip():
            d = json.loads(l)
            if d.get("error") is None:
                preds[d["id"]] = d
    scored = []
    for q in [json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip()]:
        d = preds.get(q["id"])
        if d is None:
            continue
        pred = pred_from_record(q, d)
        sc, detail = score_item(q, pred, base_dir)
        scored.append({"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                       "subtask": q.get("subtask"), "answer_type": q["answer_type"],
                       "score": None if sc is None else round(sc, 4), "detail": detail})
    with open(os.path.join(out_dir, "scores.jsonl"), "w", encoding="utf-8") as f:
        for r in scored:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = aggregate(scored)
    json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    write_summary_md(summary, out_dir, n_err, args.model, args.base_url)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("results:", out_dir)


if __name__ == "__main__":
    main()
