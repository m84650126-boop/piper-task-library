"""Original R18.1 thresholds and decision logic."""
import math
from review import sha

def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def check_hashes(root, files):
    if not isinstance(files, dict) or not files:
        raise ValueError("no source files")
    for name, digest in files.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or sha(path) != digest:
            raise ValueError("missing or changed evidence: " + name)


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, name, value, op="=", limit=True, low=0, high=math.inf):
        if value is None:
            status = "MISSING"
        elif op == "=":
            status = "PASS" if value is limit else "FAIL"
        elif not number(value) or not low <= value <= high:
            status = "INVALID"
        else:
            ok = value <= limit if op == "<=" else value >= limit
            status = "PASS" if ok else "FAIL"
        self.rows.append(dict(check=name, value=value if number(value) or type(value) is bool else None,
                              op=op, limit=limit, status=status))

    def result(self):
        ok = bool(self.rows) and all(row["status"] == "PASS" for row in self.rows)
        return dict(status="PASS" if ok else "BLOCK", checks=self.rows)


def visual(d, p):
    c = Checks()
    fit, held = d.get("fit_frames", []), d.get("frames", [])
    ids = [a["frame"] for a in held]
    split = (bool(fit) and all(type(i) is int and i >= 0 for i in ids + fit)
             and len(set(ids)) == len(ids) and not set(fit).intersection(ids))
    c.add("训练与留出帧分离", split)
    c.add("独立留出帧数", len(set(ids)), ">=", p["min_holdout"])
    c.add("未用于迭代的独立整场盲审", d.get("blind_review_pass"))
    c.add("关键物体、材质及遮挡均经复核", d.get("appearance_pass"))
    c.add("环境与可交互资产覆盖率", d.get("coverage"), ">=", p["min_coverage"], high=1)
    for key, text, op, threshold, high in [
        ("median_px","结构点中位误差 px","<=","max_median_px",math.inf),
        ("p90_px","结构点 P90 误差 px","<=","max_p90_px",math.inf),
        ("valid_fraction","有效点比例",">=","min_valid_fraction",1),
        ("points","有效结构点数",">=","min_points",math.inf)]:
        c.add(text, d.get(key), op, p[threshold], high=high)
    for f in held:
        tag = "F" + str(f["frame"]) + " · "
        c.add(tag+"关键资产最低完整掩码 IoU", f.get("full_mask_iou"), ">=", p["min_full_mask_iou"], high=1)
        c.add(tag+"背景 RGB MAE", f.get("background_mae"), "<=", p["max_background_mae_255"], high=255)
    return c.result()


def physical(d, p, kind):
    c = Checks()
    c.add("同版求解模型、固定基座和真实障碍已绑定", d.get("assembly_verified"))
    c.add("碰撞、支撑和接触材料已核验", d.get("contacts_verified"))
    c.add("物理参数可追溯且敏感参数有依据", d.get("parameter_evidence"))
    c.add("轨迹、接触力及能量有界", d.get("finite_and_bounded"))
    c.add("静置及无施力对照符合预期", d.get("passive_verified"))
    c.add("初始穿透 mm", d.get("initial_overlap_mm"), "<=", p["max_initial_overlap_mm"])
    c.add("峰值接触穿透 mm", d.get("penetration_mm"), "<=", p["max_contact_penetration_mm"])
    c.add("步长减半后终点偏差 mm", d.get("step_delta_mm"), "<=", p["max_end_position_delta_mm"])
    if kind == "hinge":
        c.add("步长减半后末角偏差 °", d.get("step_delta_deg"), "<=", p["max_end_angle_delta_deg"])
        c.add("无推力开角漂移 °", d.get("free_drift_deg"), "<=", p["max_free_drift_deg"])
    if kind == "sheet":
        c.add("释放阶段与层间滑移已验证", d.get("release_verified"))
        c.add("峰值拉伸应变", d.get("peak_strain"), "<=", p["max_strain"])
        c.add("两种步长中自穿帧数最大值", d.get("crossings"), "<=", p["max_crossing_frames"])
    # The validation observable must not be supplied as a tracking target to the solver.
    c.add("真实响应独立于控制输入和拟合数据", d.get("independent_response"))
    ref, pred = d.get("observed", []), d.get("simulated", [])
    c.add("独立实测响应样本数", len(ref), ">=", p["min_response_samples"])
    scale = d.get("normalization_si")
    err = None
    if (ref and len(ref) == len(pred) and all(number(x) for x in ref+pred)
            and number(scale) and scale > 0 and d.get("observable") and d.get("unit")):
        err = math.sqrt(sum(((x-y)/scale)**2 for x,y in zip(ref,pred))/len(ref))
    c.add("实测对照 NRMSE", err, "<=", p["max_response_nrmse"])
    return c.result()
