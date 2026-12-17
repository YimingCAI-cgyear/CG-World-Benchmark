# -*- coding: utf-8 -*-
"""LLM-as-judge evaluation for the free-text parts of the benchmark.

Deterministic metrics (choice/bool exact match, numeric tolerance, box IoU, point-in-mask,
region hit) are computed in scoring.py. Free-text answers are evaluated here by a judge model,
with a separate prompt per task type:

  - action / affordance_grounding           : semantic equivalence of the described action
  - action / functional_part_segmentation   : action + function description of the part(s)
  - text / visible_liquid_flow_event        : frame-level event facts (frame index, presence, trend)
  - text / liquid_column_thickness / liquid_level_change : liquid state / trend statement
  - text / general                          : fallback

Action templates are used only for the two tasks whose question explicitly asks for an
action or function description (mirrors scoring.py); other grounding tasks contain the
GT action as auxiliary metadata and are not judged on it.

The judge is an OpenAI-compatible chat model. It can be the local VLM service described in
`D:/Benchmark/Exo-Understanding/服务器调用VLM程序` (config.toml gives host and per-model ports,
URL = http://<host>:<port>/v1, model name = key in [models]).

Configuration (in order): CLI flags -> JUDGE_BASE_URL / JUDGE_MODEL / JUDGE_API_KEY in
environment or eval/.env -> local config.toml.

Usage:
  python eval/judge.py --check
  python eval/judge.py --predictions eval/results/run1/predictions.jsonl \
      --out eval/results/run1/judge.jsonl --summary eval/results/run1/judge_summary.json
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from scoring import parse_model_output  # noqa: E402

DEFAULT_LOCAL_CONFIG = r"D:/Benchmark/Exo-Understanding/服务器调用VLM程序/config.toml"
THINK_RE = re.compile(r"<think\b[^>]*>.*?(?:</think\s*>|\Z)", re.I | re.S)


# ---------------------------------------------------------------- config
def load_dotenv():
    for path in (os.path.join(HERE, ".env"), os.path.join(REPO, ".env")):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def read_local_config(path):
    if not os.path.exists(path):
        return None
    try:
        import tomllib
        cfg = tomllib.loads(open(path, encoding="utf-8").read())
    except Exception:
        cfg, section = {}, None
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip()
                cfg.setdefault(section, {})
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"')
            if section is None:
                cfg[k] = v
            else:
                try:
                    v = int(v)
                except ValueError:
                    pass
                cfg.setdefault(section, {})[k] = v
    return cfg.get("server", {}).get("host"), cfg.get("models", {}), cfg.get("default_model")


def resolve_judge(args):
    load_dotenv()
    base = args.base_url or os.environ.get("JUDGE_BASE_URL")
    model = args.model or os.environ.get("JUDGE_MODEL")
    key = args.api_key or os.environ.get("JUDGE_API_KEY")
    timeout = args.timeout or int(os.environ.get("JUDGE_TIMEOUT", "300"))
    if (not base or not model) and args.local_config and os.path.exists(args.local_config):
        parsed = read_local_config(args.local_config)
        if parsed:
            host, models, default_model = parsed
            model = model or default_model or (next(iter(models)) if models else None)
            port = models.get(model) if isinstance(models, dict) else None
            if host and port and not base:
                base = "http://%s:%d/v1" % (host, int(port))
    return base, model, key, timeout


def check_service(base, key, timeout=5):
    req = urllib.request.Request(base.rstrip("/") + "/models", method="GET")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_judge(base, key, model, prompt, timeout=300, max_tokens=512):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": 0, "max_tokens": max_tokens, "stream": False}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    content = data["choices"][0]["message"].get("content", "")
    if isinstance(content, list):
        content = "".join(x.get("text", "") for x in content if isinstance(x, dict))
    return THINK_RE.sub("", str(content)).strip()


def parse_judge(content):
    m = re.search(r"\{.*\}", content, re.S)
    if m:
        try:
            obj = json.loads(m.group(0))
            sc = obj.get("score")
            if sc is not None:
                sc = float(sc)
                if sc > 1:  # tolerate 0-2 scale
                    sc = sc / 2.0
                return max(0.0, min(1.0, sc)), str(obj.get("reason", ""))[:300]
        except Exception:
            pass
    nums = re.findall(r"\b(0(?:\.5)?|1(?:\.0)?)\b", str(content))
    if nums:
        return float(nums[0]), str(content)[:200]
    return None, str(content)[:200]


# ---------------------------------------------------------------- prompts per task type
ACTION_AFFORDANCE = """你是视觉可供性评测的评委。题目要求模型指出应接触的物体区域，并说明动作类别。
请判断模型给出的动作描述与标准动作是否语义等价（只评动作语义，不评点位）。
评分：
1 = 语义等价：同义说法、更具体或更笼统但指向同一动作
0.5 = 部分相关：动作方向/方式相近但不等价，或表述含糊
0 = 不同动作或错误
只输出一个 JSON 对象：{"score": 0|0.5|1, "reason": "不超过40字"}
题目：{question}
标准动作：{cls}（中文：{zh}；英文：{en}）
模型动作描述：{pred}
"""

ACTION_FUNCTIONAL = """你是评测评委。题目要求模型指出可操作的功能部位，并说明每个部位能做什么。
请判断模型给出的功能/动作描述与标准动作是否语义一致；描述更具体（例如同时说明多个部位用途）不扣分。
评分：1 = 功能语义一致；0.5 = 部分一致或只覆盖部分功能；0 = 功能不一致或未说明。
只输出一个 JSON 对象：{"score": 0|0.5|1, "reason": "不超过40字"}
题目：{question}
标准动作：{cls}（中文：{zh}；英文：{en}）
模型动作/功能描述：{pred}
"""

TEXT_FLUID_EVENT = """你是流体事件问答的评委。参考答案列出若干关键事实（例如第几帧、是否有某现象、液面更明显/无变化、接触/扬尘发生的帧）。
请逐项核对模型回答是否与参考答案一致：
- 帧号必须准确（"第7帧"不等于"第6帧"）；起止区间要一致；
- 有/无、成立/不成立等判断不能矛盾；
- 不要因为模型措辞更啰嗦或更简短扣分，只核对事实。
评分：
1 = 全部关键事实正确
0.5 = 部分关键事实正确，且没有明显矛盾
0 = 关键事实错误或缺失严重（如帧号错误、有无判断相反）
只输出一个 JSON 对象：{"score": 0|0.5|1, "checks": [{"fact": "关键事实", "correct": true|false}], "reason": "不超过40字"}
题目：{question}
参考答案：{gt}
模型回答：{pred}
"""

TEXT_FLUID_STATE = """你是流体状态问答的评委。请判断模型对液体状态的陈述是否与参考答案一致（状态/趋势方向必须正确，同义表述可接受）。
评分：1 = 状态或趋势正确；0.5 = 方向正确但描述不完整或含糊；0 = 状态/趋势错误或相反。
只输出一个 JSON 对象：{"score": 0|0.5|1, "reason": "不超过40字"}
题目：{question}
参考答案：{gt}
模型回答：{pred}
"""

TEXT_GENERAL = """你是问答评委。请判断模型回答是否包含参考答案的关键事实且无矛盾。
评分：1 = 关键事实全部正确；0.5 = 部分正确；0 = 错误或缺失关键事实。
只输出一个 JSON 对象：{"score": 0|0.5|1, "reason": "不超过40字"}
题目：{question}
参考答案：{gt}
模型回答：{pred}
"""


def fill(tpl, **kw):
    """Replace {name} placeholders without touching JSON braces in the template."""
    out = tpl
    for k, v in kw.items():
        out = out.replace("{" + k + "}", "" if v is None else str(v))
    return out


def build_judge_job(q, pred):
    """Return (kind, prompt_type, prompt) or None if this item has no free-text part to judge."""
    a = q.get("answer") or {}
    at = q["answer_type"]
    task = q["task"]
    if at == "grounding":
        act = a.get("action") or {}
        cls = act.get("class")
        if not cls:
            return None
        pa = pred.get("action")
        if task == "affordance_grounding":
            tpl, ptype = ACTION_AFFORDANCE, "action/affordance_grounding"
        elif task == "functional_part_segmentation":
            tpl, ptype = ACTION_FUNCTIONAL, "action/functional_part_segmentation"
        else:
            return None  # question does not ask for an action; GT action is auxiliary
        prompt = fill(tpl, question=q["question"], cls=cls, zh=act.get("label_zh") or cls,
                      en=act.get("label_en") or cls, pred=pa if pa is not None else "")
        return "action", ptype, prompt
    if at == "text":
        if task == "visible_liquid_flow_event":
            tpl, ptype = TEXT_FLUID_EVENT, "text/visible_liquid_flow_event"
        elif task in ("liquid_column_thickness", "liquid_level_change"):
            tpl, ptype = TEXT_FLUID_STATE, "text/" + task
        else:
            tpl, ptype = TEXT_GENERAL, "text/general"
        prompt = fill(tpl, question=q["question"], gt=a.get("text") or "", pred=pred.get("answer") or "")
        return "text", ptype, prompt
    return None


def main():
    ap = argparse.ArgumentParser(description="LLM-as-judge for free-text answers and action descriptions.")
    ap.add_argument("--questions", default=os.path.join(REPO, "test_data_sample", "questions.jsonl"))
    ap.add_argument("--predictions", required=False)
    ap.add_argument("--out", default=None)
    ap.add_argument("--summary", default=None)
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--timeout", type=int, default=None)
    ap.add_argument("--local-config", default=DEFAULT_LOCAL_CONFIG)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    base, model, key, timeout = resolve_judge(args)
    print("judge base_url=%s model=%s" % (base, model))
    if not base or not model:
        print("ERROR: judge not configured. Set JUDGE_BASE_URL and JUDGE_MODEL in eval/.env, "
              "or start the local service described by %s" % args.local_config, file=sys.stderr)
        sys.exit(3)
    try:
        models = check_service(base, key, timeout=min(timeout, 10))
        names = [m.get("id") for m in models.get("data", [])] if isinstance(models, dict) else []
        print("judge service reachable; models=%s" % (names[:5] if names else "unknown"))
    except Exception as e:
        print("JUDGE SERVICE UNAVAILABLE (not deployed yet?): %s: %s" % (type(e).__name__, e), file=sys.stderr)
        print("See D:/Benchmark/Exo-Understanding/服务器调用VLM程序/使用说明.md", file=sys.stderr)
        sys.exit(3)
    if args.check:
        return

    if not args.predictions:
        print("ERROR: --predictions is required unless --check is used", file=sys.stderr)
        sys.exit(2)
    qs = {q["id"]: q for q in (json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip())}
    preds = {}
    for l in open(args.predictions, encoding="utf-8"):
        if l.strip():
            d = json.loads(l)
            if d.get("error") is None:
                preds[d["id"]] = d

    jobs = []
    for qid, d in preds.items():
        q = qs.get(qid)
        if not q:
            continue
        pred = d.get("parsed") or parse_model_output(q["answer_type"], d.get("response_raw") or "")
        job = build_judge_job(q, pred)
        if job:
            kind, ptype, prompt = job
            jobs.append((qid, kind, ptype, prompt, q.get("task"), q.get("subtask")))
    if args.limit:
        jobs = jobs[:args.limit]

    out_path = args.out or os.path.join(os.path.dirname(os.path.abspath(args.predictions)), "judge.jsonl")
    results = []
    for qid, kind, ptype, prompt, task, subtask in jobs:
        last = None
        for attempt in range(2):
            try:
                content = call_judge(base, key, model, prompt, timeout=timeout)
                sc, reason = parse_judge(content)
                results.append({"id": qid, "kind": kind, "prompt_type": ptype, "task": task,
                                "subtask": subtask, "judge_score": sc, "reason": reason,
                                "judge_raw": content[:800]})
                last = None
                break
            except Exception as e:
                last = "%s: %s" % (type(e).__name__, e)
                time.sleep(1 + attempt)
        if last:
            results.append({"id": qid, "kind": kind, "prompt_type": ptype, "task": task,
                            "subtask": subtask, "judge_score": None, "error": last})
    with open(out_path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def agg(key):
        g = defaultdict(list)
        for r in results:
            if r.get("judge_score") is not None:
                g[r[key]].append(r["judge_score"])
        return {k: {"score": round(sum(v) / len(v), 4), "items": len(v)} for k, v in sorted(g.items())}

    summary = {"judge_model": model, "judge_base_url": base, "items": len(results),
               "by_prompt_type": agg("prompt_type"), "by_kind": agg("kind"), "by_task": agg("task"),
               "errors": sum(1 for r in results if r.get("judge_score") is None)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.summary:
        json.dump(summary, open(args.summary, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("written:", out_path)


if __name__ == "__main__":
    main()
