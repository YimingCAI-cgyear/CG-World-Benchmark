# -*- coding: utf-8 -*-
"""Scoring for CG-World scene-understanding VLM benchmark sample.

Can be used as a library (score_item) or as a CLI to score a predictions file:

    python eval/scoring.py --questions test_data_sample/questions.jsonl \
        --predictions eval/results/run_xxx/predictions.jsonl \
        --out eval/results/run_xxx/summary.json

Metric definitions (per answer_type):
- choice : exact match of chosen option text (letter A/B/... or index accepted too)
- bool   : predicted truth value == ground-truth value
- number : abs_err <= abs_tol OR abs_err <= rel_tol * |gt|; explicit unit must not
           contradict the GT unit after unit normalisation (m/米, cm/厘米, ...)
- text   : not scored deterministically; free-text answers are scored by the
           LLM judge in judge.py (score 0 / 0.5 / 1)
- box    : maximum bipartite matching at IoU >= threshold (0.5 or meta.score IoU@x)
           -> F1 = 2TP/(2TP+FP+FN); negative items (empty=true) score 1 only if a
           well-formed prediction explicitly contains no box
- points : nearest_object (GT mask): 1 if at least half of the predicted points hit
           a GT mask or lie within tol_px of a GT point, and at least one hits;
           passable region: same precision rule against the convex hull of GT
           sample points / tol_px; ordered waypoints (path, multi_step): point i
           is matched with GT point i within tol_px, score = matched/max(n_gt,n_pred)
- grounding : F1 between per-instance recall (fraction of GT instance masks hit by
           any predicted point) and point precision (fraction of predicted points
           that hit any GT mask). Action/function descriptions are scored by the
           LLM judge in judge.py, not by a deterministic lexicon.
"""
import argparse
import json
import math
import os
import re
import sys
from collections import defaultdict

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


# ------------------------------------------------------------------ parsing helpers
def extract_json(text):
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S)
    try:
        return json.loads(t)
    except Exception:
        pass
    # find outermost {...}
    start = t.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(t)):
        if t[i] == "{":
            depth += 1
        elif t[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(t[start:i + 1])
                except Exception:
                    return None
    return None


def norm_unit(u):
    if u is None:
        return None
    s = str(u).strip().lower().replace(" ", "")
    table = {"m": "m", "米": "m", "meter": "m", "meters": "m",
             "cm": "cm", "厘米": "cm", "centimeter": "cm", "centimeters": "cm",
             "mm": "mm", "毫米": "mm",
             "个": "count", "count": "count",
             "平方米": "m2", "m2": "m2", "m²": "m2", "m^2": "m2", "㎡": "m2",
             "squaremeter": "m2", "squaremeters": "m2", "sqm": "m2"}
    return table.get(s, s or None)


def norm_text(s):
    if s is None:
        return ""
    return re.sub(r"[\s，。,.!！?？:：;；\"'“”‘’()（）\[\]【】]", "", str(s)).lower()


BOOL_TRUE = {"true", "yes", "是", "成立", "对", "能", "有", "可以", "存在", "1"}
BOOL_FALSE = {"false", "no", "否", "不成立", "不对", "不能", "没有", "不可以", "不存在", "0"}

def parse_bool(v):
    if isinstance(v, bool):
        return v
    s = norm_text(v)
    if s in BOOL_TRUE:
        return True
    if s in BOOL_FALSE:
        return False
    for w in ("不成立", "没有", "不能", "不对", "不是", "否", "无"):
        if w in s:
            return False
    for w in ("成立", "能", "是", "有", "可以"):
        if w in s:
            return True
    return None


def first_number(text):
    if isinstance(text, (int, float)):
        return float(text)
    if text is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(text).replace(",", ""))
    return float(m.group()) if m else None


def parse_points(v):
    pts = []
    if isinstance(v, dict):
        v = v.get("points", [])
    if isinstance(v, list):
        for p in v:
            if isinstance(p, (list, tuple)) and len(p) >= 2:
                try:
                    pts.append([float(p[0]), float(p[1])])
                except Exception:
                    pass
            elif isinstance(p, dict) and "x" in p and "y" in p:
                pts.append([float(p["x"]), float(p["y"])])
    return pts


def parse_boxes(v):
    boxes = []
    if isinstance(v, dict):
        v = v.get("boxes", [])
    if isinstance(v, list):
        for b in v:
            if isinstance(b, (list, tuple)) and len(b) == 4:
                try:
                    boxes.append([float(x) for x in b])
                except Exception:
                    pass
            elif isinstance(b, dict) and all(k in b for k in ("x1", "y1", "x2", "y2")):
                boxes.append([float(b["x1"]), float(b["y1"]), float(b["x2"]), float(b["y2"])])
    return boxes


def _target_image_size(q):
    imgs = q.get("images") or []
    if not imgs:
        return None
    a = q.get("answer") or {}
    idx = a.get("image_index")
    if not isinstance(idx, int):
        idxs = a.get("image_indices")
        idx = idxs[0] if isinstance(idxs, list) and idxs else 0
    if not (0 <= idx < len(imgs)):
        idx = 0
    return float(imgs[idx]["width"]), float(imgs[idx]["height"])


def convert_mixed_auto(q, pred):
    """Per-item repair for models that mix pixel and 0-1000 normalized coordinates.

    If all coordinate values in the prediction are <= 1000, treat them as 0-1000
    normalized and map to pixels of the target image; otherwise treat them as
    pixels. All converted boxes/points are clamped to the image bounds.
    (Validated on Gemini 4 Argon and Doubao Seed 2.2 Turbo outputs.)
    """
    if not isinstance(pred, dict):
        return pred
    dims = _target_image_size(q)
    if not dims:
        return pred
    w, h = dims
    boxes = pred.get("boxes") or []
    pts = pred.get("points") or []
    vals = []
    for b in boxes:
        if isinstance(b, (list, tuple)) and len(b) >= 4:
            vals += [abs(float(v)) for v in b[:4]]
    for pt in pts:
        if isinstance(pt, (list, tuple)) and len(pt) >= 2:
            vals += [abs(float(v)) for v in pt[:2]]
    if not vals:
        return pred
    isnorm = max(vals) <= 1000.0
    out = dict(pred)
    if boxes:
        nb = []
        for b in boxes:
            if not (isinstance(b, (list, tuple)) and len(b) >= 4):
                continue
            x1, y1, x2, y2 = [float(v) for v in b[:4]]
            if isnorm:
                x1, y1, x2, y2 = x1 / 1000.0 * w, y1 / 1000.0 * h, x2 / 1000.0 * w, y2 / 1000.0 * h
            x1, x2 = min(max(x1, 0.0), w), min(max(x2, 0.0), w)
            y1, y2 = min(max(y1, 0.0), h), min(max(y2, 0.0), h)
            nb.append([x1, y1, x2, y2])
        out["boxes"] = nb
    if pts:
        np_ = []
        for pt in pts:
            if not (isinstance(pt, (list, tuple)) and len(pt) >= 2):
                continue
            x, y = float(pt[0]), float(pt[1])
            if isnorm:
                x, y = x / 1000.0 * w, y / 1000.0 * h
            np_.append([min(max(x, 0.0), w), min(max(y, 0.0), h)])
        out["points"] = np_
    return out


def convert_norm1000(q, pred):
    """Convert predictions emitted in Qwen-style 0-1000 normalized coordinates
    to pixel coordinates of the target image (used by models such as Qwen3-VL).
    """
    if not isinstance(pred, dict):
        return pred
    imgs = q.get("images") or []
    if not imgs:
        return pred
    a = q.get("answer") or {}
    idx = a.get("image_index")
    if not isinstance(idx, int):
        idxs = a.get("image_indices")
        idx = idxs[0] if isinstance(idxs, list) and idxs else 0
    if not (0 <= idx < len(imgs)):
        idx = 0
    w, h = float(imgs[idx]["width"]), float(imgs[idx]["height"])
    out = dict(pred)
    if out.get("boxes"):
        out["boxes"] = [[float(b[0]) / 1000.0 * w, float(b[1]) / 1000.0 * h,
                         float(b[2]) / 1000.0 * w, float(b[3]) / 1000.0 * h]
                        for b in out["boxes"] if isinstance(b, (list, tuple)) and len(b) == 4]
    if out.get("points"):
        out["points"] = [[float(pt[0]) / 1000.0 * w, float(pt[1]) / 1000.0 * h]
                         for pt in out["points"] if isinstance(pt, (list, tuple)) and len(pt) >= 2]
    return out


def pred_from_record(q, row, coord_norm=None):
    """Build pixel-space prediction from a predictions.jsonl row.
    coord_norm: None/'auto' uses row['coord_norm']; '1000' forces 0-1000 conversion;
    'none' disables conversion.
    """
    pred = row.get("parsed")
    if pred is None:
        pred = parse_model_output(q["answer_type"], row.get("response_raw") or "")
    if coord_norm in (None, "auto"):
        coord_norm = row.get("coord_norm") or "none"
    key = str(coord_norm).lower()
    if key in ("1000", "norm1000", "0-1000"):
        pred = convert_norm1000(q, pred)
    elif key in ("mixed_auto", "mixed", "auto_mixed"):
        pred = convert_mixed_auto(q, pred)
    return pred


def parse_model_output(answer_type, raw):
    """Return a normalised prediction dict from the model's raw text."""
    obj = extract_json(raw)
    if not isinstance(obj, dict):
        obj = {}
    pred = {}
    if answer_type == "choice":
        v = obj.get("answer")
        if v is None:
            v = obj.get("choice")
        if v is None:
            v = obj.get("value")
        if v is None:
            v = raw
        pred["answer"] = v
    elif answer_type == "bool":
        v = obj.get("answer", obj.get("value"))
        if v is None:
            v = raw
        pred["answer"] = parse_bool(v)
    elif answer_type == "number":
        v = obj.get("answer", obj.get("value"))
        if v is None:
            v = raw
        pred["value"] = first_number(v)
        if isinstance(obj, dict) and obj.get("unit") is not None:
            pred["unit"] = obj.get("unit")
    elif answer_type == "box":
        cand = obj.get("boxes", obj.get("bboxes", obj.get("answer")))
        if cand is None and obj.get("bbox") is not None:
            cand = [obj.get("bbox")]
        pred["boxes"] = parse_boxes(cand)
        parse_ok = bool(obj) and any(k in obj for k in ("boxes", "bboxes", "bbox", "answer"))
        if not pred["boxes"] and raw and not parse_ok:
            nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", raw)]
            if len(nums) == 4:
                pred["boxes"] = [nums]
                parse_ok = True
        pred["parse_ok"] = parse_ok
    elif answer_type in ("points", "grounding"):
        pred["points"] = parse_points(obj.get("points", obj.get("answer")))
        if answer_type == "grounding":
            a = obj.get("action", obj.get("action_class"))
            pred["action"] = None if a is None else str(a)
    elif answer_type == "text":
        v = obj.get("answer", obj.get("text"))
        pred["answer"] = (raw or "") if v is None else str(v)
    else:
        pred["raw"] = raw
    return pred


# ------------------------------------------------------------------ geometry helpers
def box_iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


_MASK_CACHE = {}


def _load_mask(path):
    if path in _MASK_CACHE:
        return _MASK_CACHE[path]
    im = None
    if Image is not None and os.path.exists(path):
        im = Image.open(path).convert("L")
    _MASK_CACHE[path] = im
    return im


def point_in_mask(pt, mask_path, base_dir):
    im = _load_mask(os.path.join(base_dir, mask_path))
    if im is None:
        return False
    x, y = int(round(pt[0])), int(round(pt[1]))
    if not (0 <= x < im.width and 0 <= y < im.height):
        return False
    return im.getpixel((x, y)) > 0


def convex_hull(points):
    pts = sorted(set((float(x), float(y)) for x, y in points))
    if len(pts) <= 1:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def point_in_polygon(pt, poly):
    if len(poly) < 3:
        return False
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


# ------------------------------------------------------------------ scoring per item
def score_item(q, pred, base_dir):
    at = q["answer_type"]
    task = q.get("task")
    a = q.get("answer") or {}
    meta = q.get("meta") or {}
    detail = {}

    if at == "choice":
        choices = a.get("choices") or []
        gt = a.get("text")
        pv = pred.get("answer")
        chosen = None
        if isinstance(pv, int) and 0 <= pv < len(choices):
            chosen = choices[pv]
        elif isinstance(pv, str) and len(pv.strip()) == 1 and pv.strip().upper() in "ABCDEFGH":
            idx = ord(pv.strip().upper()) - ord("A")
            if 0 <= idx < len(choices):
                chosen = choices[idx]
        elif pv is not None:
            s = norm_text(pv)
            for c in choices:
                if norm_text(c) == s:
                    chosen = c
                    break
            if chosen is None:
                hits = [c for c in choices if norm_text(c) and norm_text(c) in s]
                if len(hits) == 1:
                    chosen = hits[0]
            if chosen is None and gt is not None and s == norm_text(gt):
                chosen = gt
        ok = chosen is not None and norm_text(chosen) == norm_text(gt)
        detail = {"gt": gt, "prediction": chosen if chosen is not None else pv}
        return float(ok), detail

    if at == "bool":
        gt = bool(a.get("value"))
        pv = pred.get("answer")
        ok = pv is not None and bool(pv) == gt
        detail = {"gt": gt, "prediction": pv}
        return float(ok), detail

    if at == "number":
        gt = a.get("value")
        if gt is None:
            return 0.0, {"reason": "no numeric ground truth"}
        gt = float(gt)
        tol = a.get("tolerance") or {}
        abs_tol = tol.get("abs", meta.get("tol_abs", 0.0)) or 0.0
        rel_tol = tol.get("rel", meta.get("tol_rel", 0.0)) or 0.0
        pv = pred.get("value")
        if pv is None:
            return 0.0, {"gt": gt, "prediction": None}
        err = abs(pv - gt)
        ok = err <= abs_tol or (rel_tol > 0 and err <= rel_tol * abs(gt)) or (abs_tol == 0 and rel_tol == 0 and err == 0)
        gt_unit = norm_unit(a.get("unit"))
        pred_unit = norm_unit(pred.get("unit"))
        unit_mismatch = bool(gt_unit and pred_unit and gt_unit != pred_unit)
        if unit_mismatch:
            ok = False
        detail = {"gt": gt, "prediction": pv, "abs_err": round(err, 4),
                  "abs_tol": abs_tol, "rel_tol": rel_tol,
                  "gt_unit": gt_unit, "prediction_unit": pred_unit,
                  "unit_mismatch": unit_mismatch}
        return float(ok), detail

    if at == "text":
        return None, {"evaluation": "llm_judge",
                      "note": "free-text answer is scored by eval/judge.py"}

    if at == "box":
        gt_boxes = a.get("bboxes") or []
        empty_gt = bool(a.get("empty")) or not gt_boxes
        pred_boxes = pred.get("boxes") or []
        if empty_gt:
            parse_ok = pred.get("parse_ok", True) is not False
            ok = len(pred_boxes) == 0 and parse_ok
            return float(ok), {"gt_empty": True, "prediction_boxes": len(pred_boxes),
                               "parse_ok": parse_ok}
        thr = 0.5
        m = re.search(r"IoU@(\d+(?:\.\d+)?)", str(meta.get("score", "")))
        if m:
            thr = float(m.group(1))
        # Maximum bipartite matching among pairs with IoU >= thr (augmenting paths).
        n_g, n_p = len(gt_boxes), len(pred_boxes)
        iou_mat = [[box_iou(g, pb) for pb in pred_boxes] for g in gt_boxes]
        adj = {gi: [pj for pj in range(n_p) if iou_mat[gi][pj] >= thr] for gi in range(n_g)}
        match_p = {}

        def augment(gi, seen):
            for pj in adj[gi]:
                if pj in seen:
                    continue
                seen.add(pj)
                if pj not in match_p or augment(match_p[pj], seen):
                    match_p[pj] = gi
                    return True
            return False

        tp = 0
        for gi in range(n_g):
            if augment(gi, set()):
                tp += 1
        ious = [max(row) if row else 0.0 for row in iou_mat]
        fp = n_p - tp
        fn = n_g - tp
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
        detail = {"gt_boxes": n_g, "pred_boxes": n_p,
                  "iou": [round(v, 4) for v in ious], "threshold": thr,
                  "tp": tp, "f1": round(f1, 4)}
        return f1, detail

    if at == "points":
        gt_pts = parse_points(a.get("points") or [])
        tol = (a.get("tolerance") or {}).get("px", meta.get("tol_px", 40.0)) or 40.0
        masks = a.get("masks") or []
        pred_pts = pred.get("points") or []
        subtask = q.get("subtask")
        if not pred_pts:
            return 0.0, {"gt_points": len(gt_pts), "prediction_points": 0}
        if masks:
            def hit(p):
                if any(point_in_mask(p, m, base_dir) for m in masks):
                    return True
                return any(math.hypot(p[0] - g[0], p[1] - g[1]) <= tol for g in gt_pts)

            hits = [hit(p) for p in pred_pts]
            precision = sum(hits) / len(pred_pts)
            detail = {"gt_points": len(gt_pts), "prediction_points": len(pred_pts),
                      "method": "mask_or_distance", "tol_px": tol,
                      "hit": any(hits), "hit_precision": round(precision, 4)}
            return float(any(hits) and precision >= 0.5), detail
        if subtask == "passable":
            hull = convex_hull(gt_pts)

            def hit(p):
                if any(math.hypot(p[0] - g[0], p[1] - g[1]) <= tol for g in gt_pts):
                    return True
                return point_in_polygon(p, hull)

            hits = [hit(p) for p in pred_pts]
            precision = sum(hits) / len(pred_pts)
            detail = {"gt_points": len(gt_pts), "prediction_points": len(pred_pts),
                      "method": "region_hit", "tol_px": tol, "hit": any(hits),
                      "hit_precision": round(precision, 4)}
            return float(any(hits) and precision >= 0.5), detail
        n = min(len(gt_pts), len(pred_pts))
        dists = [math.hypot(pred_pts[i][0] - gt_pts[i][0], pred_pts[i][1] - gt_pts[i][1]) for i in range(n)]
        matched = sum(1 for d in dists if d <= tol)
        if len(pred_pts) != len(gt_pts):
            score = matched / max(len(gt_pts), len(pred_pts))
        else:
            score = matched / len(gt_pts) if gt_pts else 0.0
        ade = (sum(dists) / len(dists)) if dists else None
        detail = {"gt_points": len(gt_pts), "prediction_points": len(pred_pts),
                  "matched": matched, "tol_px": tol, "method": "ordered_points",
                  "length_match": len(pred_pts) == len(gt_pts),
                  "ade_px": None if ade is None else round(ade, 2),
                  "dists_px": [round(d, 1) for d in dists]}
        return score, detail

    if at == "grounding":
        masks = a.get("masks") or []
        insts = a.get("instances") or []
        pred_pts = pred.get("points") or []
        # per-instance GT points for the small tolerance fallback
        inst_gpts = []
        for i in range(len(masks)):
            gpts = parse_points(insts[i].get("points") or []) if i < len(insts) else []
            inst_gpts.append(gpts)

        def point_hits_inst(p, i):
            if point_in_mask(p, masks[i], base_dir):
                return True
            return any(math.hypot(p[0] - g[0], p[1] - g[1]) <= 15.0 for g in inst_gpts[i])

        per = []
        for i in range(len(masks)):
            hit = any(point_hits_inst(p, i) for p in pred_pts)
            per.append(bool(hit))
        hit_inst = sum(per)
        recall_inst = hit_inst / len(masks) if masks else 0.0
        # point precision: share of predicted points that fall on any GT instance
        hit_points = [p for p in pred_pts if any(point_hits_inst(p, i) for i in range(len(masks)))]
        point_precision = len(hit_points) / len(pred_pts) if pred_pts and masks else 0.0
        loc_f1 = (2 * recall_inst * point_precision / (recall_inst + point_precision)
                  if (recall_inst + point_precision) > 0 else 0.0)

        detail = {"instances": len(masks), "hit": hit_inst, "per_instance": per,
                  "instance_recall": round(recall_inst, 4),
                  "point_precision": round(point_precision, 4),
                  "localization_f1": round(loc_f1, 4),
                  "all_hit": bool(masks) and hit_inst == len(masks),
                  "prediction_points": len(pred_pts)}
        return loc_f1, detail

    return 0.0, {"reason": "unknown answer type"}


# ------------------------------------------------------------------ aggregation
def aggregate(rows):
    rows = [r for r in rows if isinstance(r.get("score"), (int, float))]
    by_task = defaultdict(list)
    by_subtask = defaultdict(list)
    by_group = defaultdict(list)
    by_type = defaultdict(list)
    for r in rows:
        by_task[r["task"]].append(r)
        by_subtask[r.get("subtask") or ""].append(r)
        by_group[r["task_group"]].append(r)
        by_type[r["answer_type"]].append(r)

    def mean(xs):
        xs = list(xs)
        return float(sum(xs) / len(xs)) if xs else None

    def task_summary(items):
        d = {"score": round(mean(r["score"] for r in items), 4), "items": len(items),
             "answer_types": dict(sorted(
                 (k, sum(1 for r in items if r["answer_type"] == k))
                 for k in set(r["answer_type"] for r in items)))}
        pairs = []
        for r in items:
            if r["answer_type"] in ("choice", "bool"):
                det = r.get("detail") or {}
                if "gt" in det and det.get("prediction") is not None:
                    pairs.append((det["gt"], det["prediction"]))
        classes = sorted(set(str(g) for g, _ in pairs))
        if len(classes) == 2:
            recalls = []
            for c in classes:
                tot = sum(1 for g, _ in pairs if str(g) == c)
                if tot:
                    recalls.append(sum(1 for g, p in pairs if str(g) == c and str(p) == c) / tot)
            if recalls:
                d["balanced_accuracy"] = round(sum(recalls) / len(recalls), 4)
        return d

    summary = {
        "scored_items": len(rows),
        "by_task": {k: task_summary(v) for k, v in sorted(by_task.items())},
        "by_subtask": {k: {"score": round(mean(r["score"] for r in v), 4), "items": len(v)}
                       for k, v in sorted(by_subtask.items()) if k},
        "by_task_group": {k: {"score": round(mean(r["score"] for r in v), 4), "items": len(v)}
                          for k, v in sorted(by_group.items())},
        "by_answer_type": {k: {"score": round(mean(r["score"] for r in v), 4), "items": len(v)}
                           for k, v in sorted(by_type.items())},
    }

    num = [r for r in rows if r["answer_type"] == "number"]
    if num:
        errs = [r["detail"].get("abs_err") for r in num if r["detail"].get("abs_err") is not None]
        summary["number"] = {"items": len(num), "accuracy": round(mean(r["score"] for r in num), 4),
                             "mae": round(mean(errs), 4) if errs else None}
    txt = [r for r in rows if r["answer_type"] == "text"]
    if txt:
        summary["text"] = {"items": len(txt),
                           "mean_judge_score": round(mean(r["score"] for r in txt), 4),
                           "evaluation": "llm_judge"}
    bx = [r for r in rows if r["answer_type"] == "box"]
    if bx:
        ious = [v for r in bx for v in (r["detail"].get("iou") or [])]
        summary["box"] = {"items": len(bx), "f1_mean": round(mean(r["score"] for r in bx), 4),
                          "exact_match_accuracy": round(mean(1.0 if r["score"] >= 0.999 else 0.0 for r in bx), 4),
                          "mean_iou": round(mean(ious), 4) if ious else None}
    pts = [r for r in rows if r["answer_type"] == "points"]
    if pts:
        ades = [r["detail"].get("ade_px") for r in pts if r["detail"].get("ade_px") is not None]
        summary["points"] = {"items": len(pts), "accuracy": round(mean(r["score"] for r in pts), 4),
                             "ade_px": round(mean(ades), 2) if ades else None}
    gr = [r for r in rows if r["answer_type"] == "grounding"]
    if gr:
        det = [r["detail"] for r in gr]
        all_hit = sum(1 for d in det if d.get("all_hit"))
        loc_exact = sum(1 for r in gr if r["score"] >= 0.999)
        summary["grounding"] = {
            "items": len(gr),
            "localization_f1_mean": round(mean(r["score"] for r in gr), 4),
            "instance_recall_mean": round(mean(d["instance_recall"] for d in det), 4),
            "point_precision_mean": round(mean(d["point_precision"] for d in det), 4),
            "all_instances_hit_accuracy": round(all_hit / len(gr), 4),
            "localization_exact_accuracy": round(loc_exact / len(gr), 4),
        }
    return summary


def main():
    ap = argparse.ArgumentParser(description="Score CG-World benchmark predictions.")
    ap.add_argument("--questions", default="test_data_sample/questions.jsonl")
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--out", default=None, help="write summary JSON here")
    ap.add_argument("--scores-out", default=None, help="write per-item scores JSONL here")
    ap.add_argument("--coord-norm", choices=["auto", "none", "1000"], default="auto",
                    help="coordinate space of predictions: auto (use row 'coord_norm'), "
                         "none (already pixels), 1000 (convert 0-1000 normalized to pixels)")
    args = ap.parse_args()

    base_dir = os.path.dirname(os.path.abspath(args.questions))
    qs = [json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip()]
    preds = {}
    for l in open(args.predictions, encoding="utf-8"):
        if not l.strip():
            continue
        row = json.loads(l)
        preds[row["id"]] = row

    scored = []
    missing = 0
    for q in qs:
        row = preds.get(q["id"])
        if row is None:
            missing += 1
            continue
        pred = pred_from_record(q, row, args.coord_norm)
        sc, detail = score_item(q, pred, base_dir)
        scored.append({"id": q["id"], "task_group": q["task_group"], "task": q["task"],
                       "subtask": q.get("subtask"), "answer_type": q["answer_type"],
                       "score": None if sc is None else round(sc, 4), "detail": detail})

    summary = aggregate(scored)
    summary["missing_predictions"] = missing
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        json.dump(summary, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if args.scores_out:
        with open(args.scores_out, "w", encoding="utf-8") as f:
            for r in scored:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
