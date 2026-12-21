# -*- coding: utf-8 -*-
"""Evaluate the CG-World test sample on Volcengine Ark (OpenAI-compatible API).

Default endpoint: https://ark.cn-beijing.volces.com/api/v3
API key is read from (in order): --api-key, env ARK_API_KEY, eval/.env, repo .env.
Add this line to eval/.env (already ignored by git):

    ARK_API_KEY=your-ark-api-key

Default test set: test_data_sample/questions.jsonl.
Models evaluated by default (override with --models a,b,c):
  doubao-seed-2-2-turbo-261215
  doubao-seed-2-1-pro-260915
  deepseek-v4-1-flash-261214
  glm-5-4-261123
  kimi-k3-1-pro-261024
(doubao-seed-evolving is skipped: the account has not activated it -> ModelNotOpen.)

Each model gets its own directory: eval/results/<model>_run_<N>/
with predictions.jsonl, scores.jsonl, summary.json, summary.md, run_meta.json.
Results are resumable per model (--resume) and scoring can be redone without API calls
(--score-only). If a model emits 0-1000 normalized coordinates instead of pixels, the
default --coord-norm auto detects it from high-resolution image items and converts to
pixels before scoring; override with --coord-norm none, 1000, or mixed_auto.
Models that mix pixel and 0-1000 coordinates across items (e.g. Doubao Seed 2.2 Turbo)
should use --coord-norm mixed_auto if automatic detection is disabled.
For Kimi K3.1 Pro (hybrid reasoning) use --thinking enabled --temperature 1.0 (or
--thinking disabled --temperature 0.6), never mix modes. For Doubao 2.1 Pro use
--reasoning-effort high|minimal|... (minimal disables thinking; default upstream high).

Usage:
  # dry run (no key / no API call): check request construction for the first 2 questions
  python eval/eval_ark.py --models doubao-seed-2-2-turbo-261215 --limit 2 --dry-run

  # smoke test one model after adding ARK_API_KEY to eval/.env
  python eval/eval_ark.py --models doubao-seed-2-2-turbo-261215 --limit 3

  # full evaluation, default Ark models sequentially, 4 concurrent questions per model
  python eval/eval_ark.py --workers 4 --resume

  # Kimi K3.1 Pro (thinking enabled, requires temperature 1.0)
  python eval/eval_ark.py --models kimi-k3-1-pro-261024 --thinking enabled \
      --temperature 1.0 --max-tokens 32768 --timeout 900 --workers 4 --resume

  # full evaluation, one model
  python eval/eval_ark.py --models kimi-k3-1-pro-261024 --workers 4 --resume

  # re-score an existing predictions file with a different coordinate convention
  python eval/eval_ark.py --models glm-5-4-261123 --score-only --coord-norm 1000
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from eval_gpt import SYSTEM_PROMPT, build_user_content, load_env, write_summary_md  # noqa: E402
from scoring import (  # noqa: E402
    aggregate,
    parse_model_output,
    pred_from_record,
    score_item,
)

DEFAULT_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_MODELS = [
    "doubao-seed-2-2-turbo-261215",
    "doubao-seed-2-1-pro-260915",
    "deepseek-v4-1-flash-261214",
    "glm-5-4-261123",
    "kimi-k3-1-pro-261024",
]
RETRYABLE_HTTP = (408, 409, 429, 500, 502, 503, 504)
THINK_RE = re.compile(r"<think\b[^>]*>.*?(?:</think\s*>|\Z)", re.I | re.S)


def strip_think(text):
    return THINK_RE.sub("", text or "").strip()


def call_model(base_url, api_key, model, messages, timeout=180, temperature=0.0,
               max_tokens=2048, disable_thinking=False, enable_thinking=False,
               reasoning_effort=None):
    """Call an OpenAI-compatible /chat/completions endpoint (Volcengine Ark)."""
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if reasoning_effort:
        # Volcengine Doubao reasoning effort: minimal / low / medium / high;
        # minimal disables thinking ("不思考"), default upstream is high.
        body["reasoning_effort"] = reasoning_effort
    if disable_thinking:
        # Ark reasoning models (e.g. doubao-seed-2-2-turbo) may otherwise spend the
        # entire max_tokens budget on reasoning_content and return empty content.
        body["thinking"] = {"type": "disabled"}
    elif enable_thinking:
        # Hybrid reasoning models (e.g. kimi-k3-1-pro-261024): explicitly pin thinking
        # on; this mode requires temperature=1.0. Do NOT mix with disabled mode.
        body["thinking"] = {"type": "enabled"}
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = urllib.request.Request(
        url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        content = "".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    if content is None:
        content = ""
    reasoning = msg.get("reasoning_content") or ""
    return str(content), data.get("usage"), choice.get("finish_reason"), str(reasoning)


class ModelHttpError(Exception):
    def __init__(self, code, detail):
        super().__init__("HTTP %s: %s" % (code, detail))
        self.code = code
        self.detail = detail


def call_with_fallback(base_url, api_key, model, messages, timeout, temperature,
                       max_tokens, thinking_mode="auto", reasoning_effort=None):
    """Call the model and record the thinking mode actually sent.

    thinking_mode:
      - "auto" (default): no explicit thinking field; keep legacy behavior of
        retrying with thinking disabled when a reasoning-only response is empty and
        adapting temperature to a 400 error's allowed value.
      - "enabled": explicitly send thinking={"type":"enabled"}; require the caller's
        fixed temperature (for Kimi: 1.0); never auto-switch mode or temperature.
      - "disabled": explicitly send thinking={"type":"disabled"}; fixed temperature
        (for Kimi: 0.6); never auto-switch mode or temperature.

    Returns (content, usage, finish_reason, temperature_used, thinking_used).
    """
    temp = temperature
    disabled = thinking_mode == "disabled"
    enabled = thinking_mode == "enabled"
    while True:
        try:
            raw, usage, finish, reasoning = call_model(
                base_url, api_key, model, messages, timeout=timeout,
                temperature=temp, max_tokens=max_tokens,
                disable_thinking=disabled, enable_thinking=enabled,
                reasoning_effort=reasoning_effort)
            if (thinking_mode == "auto" and not raw.strip() and not disabled
                    and reasoning):
                # reasoning-only response truncated at max_tokens; retry without thinking
                disabled = True
                continue
            used = "enabled" if enabled else ("disabled" if disabled else "auto")
            return raw, usage, finish, temp, used
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "ignore")[:500]
            except Exception:
                pass
            if (thinking_mode == "auto" and e.code == 400
                    and "temperature" in detail.lower()):
                m = re.search(r"only\s+([0-9]+(?:\.[0-9]+)?)\s+is allowed",
                              detail, re.I)
                if m:
                    allowed = float(m.group(1))
                    if temp != allowed:
                        temp = allowed
                        continue
            raise ModelHttpError(e.code, detail)


def run_one(q, base_dir, cfg):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_content(q, base_dir)},
    ]
    if cfg["dry_run"]:
        size = sum(len(str(m)) for m in messages)
        return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                "answer_type": q["answer_type"], "dry_run": True, "message_chars": size}
    last_err = None
    for attempt in range(cfg["retries"] + 1):
        t0 = time.time()
        try:
            raw, usage, finish, temp_used, thinking_used = call_with_fallback(
                cfg["base_url"], cfg["api_key"], cfg["model"], messages,
                timeout=cfg["timeout"], temperature=cfg["temperature"],
                max_tokens=cfg["max_tokens"], thinking_mode=cfg.get("thinking", "auto"),
                reasoning_effort=cfg.get("reasoning_effort"))
            parsed = parse_model_output(q["answer_type"], strip_think(raw))
            return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                    "answer_type": q["answer_type"], "response_raw": raw,
                    "parsed": parsed, "finish_reason": finish, "usage": usage,
                    "temperature_used": temp_used,
                    "thinking_mode_used": thinking_used,
                    "latency_s": round(time.time() - t0, 2), "error": None}
        except ModelHttpError as e:
            last_err = "HTTP %s: %s" % (e.code, e.detail)
            if e.code not in RETRYABLE_HTTP:
                break
        except Exception as e:  # network / timeout / JSON error
            last_err = "%s: %s" % (type(e).__name__, e)
        time.sleep(min(2 ** attempt, 30))
    return {"id": q["id"], "task_group": q["task_group"], "task": q["task"],
            "answer_type": q["answer_type"], "response_raw": None, "parsed": None,
            "error": last_err}


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def latest_by_id(rows):
    d = {}
    for r in rows:
        d[r.get("id")] = r
    return d


def compact_predictions(path, rows):
    """Write one record per id (latest wins), preserving latest order."""
    seen = set()
    out = []
    for r in reversed(rows):
        rid = r.get("id")
        if rid in seen:
            continue
        seen.add(rid)
        out.append(r)
    out.reverse()
    with open(path, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return out


def target_dims(q):
    imgs = q.get("images") or []
    if not imgs:
        return 0.0, 0.0
    a = q.get("answer") or {}
    idx = a.get("image_index")
    if not isinstance(idx, int):
        idxs = a.get("image_indices")
        idx = idxs[0] if isinstance(idxs, list) and idxs else 0
    if not (0 <= idx < len(imgs)):
        idx = 0
    return float(imgs[idx].get("width") or 0), float(imgs[idx].get("height") or 0)


def _pred_xy(pred):
    pts = []
    for key in ("boxes", "points"):
        for item in (pred.get(key) or []):
            if not isinstance(item, (list, tuple)):
                continue
            if key == "boxes" and len(item) == 4:
                pts.extend([(float(item[0]), float(item[1])), (float(item[2]), float(item[3]))])
            elif key == "points" and len(item) >= 2:
                pts.append((float(item[0]), float(item[1])))
    return pts


def detect_coord_norm(qs, rows, latest):
    """Heuristic for models that emit 0-1000 normalized coordinates.

    Look only at coordinate answers on high-resolution images (max side >= 1500; the
    dataset's 1920x1080 items). For each such item take the maximum raw coordinate value.
    A 0-1000 normalized model caps around 1000 (p90 <= 1200), whereas a pixel model on a
    1920-wide image typically reaches 1500-1920 (p90 > 1700). If at least 10 items have
    coordinates and p90 <= 1200 and median <= 1100, classify as 0-1000 normalized;
    otherwise pixels. Explicit --coord-norm none/1000 overrides this.
    """
    qmap = {q["id"]: q for q in qs}
    item_max = []
    total_coords = 0
    for qid, row in latest.items():
        q = qmap.get(qid)
        if not q or row.get("error"):
            continue
        if q["answer_type"] not in ("box", "points", "grounding"):
            continue
        w, h = target_dims(q)
        if max(w, h) < 1500:
            continue
        pred = row.get("parsed") or parse_model_output(
            q["answer_type"], strip_think(row.get("response_raw") or ""))
        pts = _pred_xy(pred)
        if not pts:
            continue
        total_coords += len(pts)
        item_max.append(max(max(abs(x), abs(y)) for x, y in pts))
    stats = {"items": len(item_max), "coords": total_coords}
    if item_max:
        vals = sorted(item_max)

        def pct(p):
            return vals[int(p * (len(vals) - 1))]

        stats.update({"median_max": round(pct(0.5), 2),
                      "p90_max": round(pct(0.9), 2),
                      "max": round(vals[-1], 2),
                      "frac_le_1000": round(sum(v <= 1000.0 for v in vals) / len(vals), 3)})
        if len(item_max) >= 10 and pct(0.9) <= 1200 and pct(0.5) <= 1100:
            return "1000", stats
        # Mixed output: a substantial share of items stay in 0-1000 normalized space
        # while others exceed 1000 and use pixel coordinates (e.g. Doubao Seed 2.2 Turbo).
        if (len(item_max) >= 10 and pct(0.9) > 1200 and pct(0.5) <= 1050
                and stats["frac_le_1000"] >= 0.45):
            return "mixed_auto", stats
    return "none", stats


def evaluate_model(model, qs, base_dir, args, out_root):
    model_dir = os.path.join(out_root, "%s_run_%s" % (model, args.tag or len(qs)))
    os.makedirs(model_dir, exist_ok=True)
    pred_path = os.path.join(model_dir, "predictions.jsonl")

    if args.dry_run:
        cfg = {"base_url": args.base_url, "api_key": args.api_key, "model": model,
               "timeout": args.timeout, "retries": args.retries,
               "temperature": args.temperature, "max_tokens": args.max_tokens,
               "dry_run": True}
        for q in qs:
            r = run_one(q, base_dir, cfg)
            print("[%s] dry-run id=%s chars=%s" % (model, r["id"], r["message_chars"]),
                  flush=True)
        return

    rows = read_jsonl(pred_path)
    latest = latest_by_id(rows)
    if not args.score_only:
        todo = qs
        if args.resume:
            done = {rid for rid, r in latest.items()
                    if r.get("error") is None and r.get("finish_reason") == "stop"}
            todo = [q for q in qs if q["id"] not in done]
        print("[%s] base_url=%s questions=%d todo=%d out=%s" % (
            model, args.base_url, len(qs), len(todo), model_dir), flush=True)
        cfg = {"base_url": args.base_url, "api_key": args.api_key, "model": model,
               "timeout": args.timeout, "retries": args.retries,
               "temperature": args.temperature, "max_tokens": args.max_tokens,
               "thinking": args.thinking,
               "reasoning_effort": None if args.reasoning_effort == "auto" else args.reasoning_effort,
               "dry_run": False}
        if todo:
            with open(pred_path, "a", encoding="utf-8") as pf:
                with ThreadPoolExecutor(max_workers=args.workers) as ex:
                    futs = {ex.submit(run_one, q, base_dir, cfg): q for q in todo}
                    n_err = 0
                    for i, fut in enumerate(as_completed(futs), 1):
                        r = fut.result()
                        pf.write(json.dumps(r, ensure_ascii=False) + "\n")
                        pf.flush()
                        if r.get("error"):
                            n_err += 1
                        if i % 20 == 0 or i == len(todo):
                            print("  [%s] %d/%d done (errors=%d)" % (
                                model, i, len(todo), n_err), flush=True)
        rows = read_jsonl(pred_path)
        rows = compact_predictions(pred_path, rows)
        latest = latest_by_id(rows)
    else:
        if not os.path.exists(pred_path):
            print("[%s] ERROR: --score-only but %s does not exist" % (model, pred_path),
                  file=sys.stderr)
            return

    # coordinate convention
    if args.coord_norm == "auto":
        norm, det = detect_coord_norm(qs, rows, latest)
    else:
        norm, det = args.coord_norm, {"explicit": args.coord_norm}
    for r in latest.values():
        r["coord_norm"] = norm
    # persist coord_norm back to predictions file (latest records only)
    compact_predictions(pred_path, rows)

    print("[%s] scoring: coord_norm=%s detection=%s" % (
        model, norm, json.dumps(det, ensure_ascii=False)), flush=True)

    scored = []
    missing = 0
    for q in qs:
        row = latest.get(q["id"])
        if row is None or row.get("error") is not None:
            missing += 1
            continue
        pred = pred_from_record(q, row, norm)
        sc, detail = score_item(q, pred, base_dir)
        scored.append({"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                       "subtask": q.get("subtask"), "answer_type": q["answer_type"],
                       "score": None if sc is None else round(sc, 4), "detail": detail})
    with open(os.path.join(model_dir, "scores.jsonl"), "w", encoding="utf-8") as f:
        for r in scored:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    n_err = sum(1 for r in latest.values() if r.get("error") is not None)
    summary = aggregate(scored)
    summary["missing_predictions"] = missing
    summary["model"] = model
    summary["coord_norm"] = norm
    json.dump(summary, open(os.path.join(model_dir, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    write_summary_md(summary, model_dir, n_err, model, args.base_url)
    with open(os.path.join(model_dir, "summary.md"), "a", encoding="utf-8") as f:
        f.write("\n- coordinate normalization: `%s` (detection: `%s`)\n" %
                (norm, json.dumps(det, ensure_ascii=False)))
    meta = {"model": model, "base_url": args.base_url, "questions": len(qs),
            "scored_items": len(scored), "missing_predictions": missing,
            "recorded_api_errors": n_err, "coord_norm": norm,
            "coord_detection": det, "workers": args.workers,
            "temperature": args.temperature, "thinking": args.thinking,
            "reasoning_effort": args.reasoning_effort,
            "max_tokens": args.max_tokens,
            "limit": args.limit, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
    json.dump(meta, open(os.path.join(model_dir, "run_meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("[%s] scored=%d missing=%d api_errors=%d dir=%s" % (
        model, len(scored), missing, n_err, model_dir), flush=True)
    print("[%s] by_answer_type=%s" % (
        model, json.dumps(summary.get("by_answer_type", {}), ensure_ascii=False)), flush=True)
    print("[%s] by_task_group=%s" % (
        model, json.dumps(summary.get("by_task_group", {}), ensure_ascii=False)), flush=True)


def main():
    load_env()
    ap = argparse.ArgumentParser(
        description="Evaluate CG-World test sample on Volcengine Ark models.")
    ap.add_argument("--questions", default=os.path.join(REPO, "test_data_sample", "questions.jsonl"))
    ap.add_argument("--models", default=",".join(DEFAULT_MODELS),
                    help="comma-separated model ids (default: the six Ark models)")
    ap.add_argument("--base-url", default=os.environ.get("ARK_BASE_URL", DEFAULT_BASE_URL))
    ap.add_argument("--api-key", default=os.environ.get("ARK_API_KEY"))
    ap.add_argument("--out-root", default=os.path.join(HERE, "results"))
    ap.add_argument("--tag", default=None,
                    help="directory suffix override (default: number of questions)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default=None)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--score-only", action="store_true")
    ap.add_argument("--coord-norm", choices=["auto", "none", "1000", "mixed_auto"], default="auto",
                    help="prediction coordinate convention; auto detects pixel, 0-1000 normalized, "
                         "or mixed output")
    ap.add_argument("--thinking", choices=["auto", "enabled", "disabled"], default="auto",
                    help="explicit thinking mode for hybrid-reasoning models (Kimi K3.1 Pro: "
                         "'enabled' with --temperature 1.0, or 'disabled' with 0.6); "
                         "default auto sends no thinking field")
    ap.add_argument("--reasoning-effort", choices=["auto", "minimal", "low", "medium", "high"],
                    default="auto",
                    help="Volcengine Doubao reasoning_effort; minimal = no thinking, "
                         "upstream default is high; auto sends no field")
    args = ap.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not args.dry_run and not args.score_only and not args.api_key:
        print("ERROR: ARK_API_KEY is not set.\n"
              "Add one line to D:\\git_file\\CG-World-Benchmark\\eval\\.env :\n"
              "    ARK_API_KEY=your-ark-api-key\n"
              "or pass --api-key / set the ARK_API_KEY environment variable.",
              file=sys.stderr)
        sys.exit(2)

    base_dir = os.path.dirname(os.path.abspath(args.questions))
    qs = read_jsonl(args.questions)
    if args.ids:
        wanted = set(x.strip() for x in args.ids.split(",") if x.strip())
        qs = [q for q in qs if q["id"] in wanted]
    if args.limit:
        qs = qs[:args.limit]
    print("Ark evaluation: models=%s questions=%d base_url=%s" % (
        models, len(qs), args.base_url), flush=True)

    for model in models:
        try:
            evaluate_model(model, qs, base_dir, args, args.out_root)
        except Exception as e:
            print("[%s] FAILED: %s: %s" % (model, type(e).__name__, e), file=sys.stderr,
                  flush=True)


if __name__ == "__main__":
    main()
