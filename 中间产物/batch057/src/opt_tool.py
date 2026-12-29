# -*- coding: utf-8 -*-
"""模块题源加载与选项精修统一入口：精修存 opt_overrides.json，不改原始 qs_m*.py 内容本体。"""
from __future__ import annotations
import copy
import importlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERRIDE_FILE = HERE / "opt_overrides.json"

MOD_NAMES = {
    1: "康复医学概论与ICF",
    2: "康复功能评定",
    3: "运动疗法",
    4: "物理因子治疗",
    5: "作业治疗与言语吞咽治疗",
    6: "脑卒中与脊髓损伤康复",
    7: "骨折、关节置换与颈肩腰腿痛",
    8: "心肺康复、代谢病与儿童康复",
}


def _read_overrides():
    if OVERRIDE_FILE.exists():
        return json.loads(OVERRIDE_FILE.read_text(encoding="utf-8"))
    return {}


def save_overrides(data):
    OVERRIDE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def set_override(m: int, idx: int, patch: dict):
    data = _read_overrides()
    mkey = str(m)
    data.setdefault(mkey, {})[str(idx)] = {**data.get(mkey, {}).get(str(idx), {}), **patch}
    save_overrides(data)


def set_overrides_bulk(m: int, patches: dict):
    data = _read_overrides()
    mkey = str(m)
    cur = data.get(mkey, {})
    for idx, patch in patches.items():
        cur[str(idx)] = {**cur.get(str(idx), {}), **patch}
    data[mkey] = cur
    save_overrides(data)


def load_raw_specs(m: int):
    mod = importlib.import_module(f"qs_m{m}")
    importlib.reload(mod)
    specs = copy.deepcopy(mod.get_items())
    return specs


def load_specs(m: int, apply_ov=True):
    specs = load_raw_specs(m)
    if apply_ov:
        ov = _read_overrides().get(str(m), {})
        for k, patch in ov.items():
            i = int(k)
            if 0 <= i < len(specs):
                for field, val in patch.items():
                    if field == "cw" and not isinstance(val, list):
                        val = [val]
                    specs[i][field] = copy.deepcopy(val)
    return specs


def verified_fix(m: int, idx: int, candidates, also_try_x2=True, verbose=False):
    """综合验证候选：官方单题规则0 FAIL + LV学习价值0 issue + spec字数达标；also_try_x2=True时要求非唯一最长。"""
    import sys, json
    sys.path.insert(0, str(HERE.parents[2] / "scripts"))
    sys.path.insert(0, str(HERE.parents[0] / "scripts")) if False else None
    import spec_audit
    import check_learning_value as clv
    from q_common import build_item_from_spec
    cur = load_specs(m)
    sp0 = cur[idx]
    ok_cands = []
    last_reason = None
    for cand in candidates:
        patch = {"c": cand} if isinstance(cand, str) else dict(cand)
        sp = copy.deepcopy(sp0)
        for k, v in patch.items():
            if k in ("cw", "dw") and not isinstance(v, list):
                v = [v]
            sp[k] = v
        # spec 级字数检查
        se = spec_audit.audit_specs([sp])
        if se:
            last_reason = ("spec", se[0])
            continue
        it = build_item_from_spec(sp, "VFY-TMP", MOD_NAMES[m])
        out, _, _ = spec_audit.per_item_validate([it])
        if out:
            last_reason = ("rule", list(out.values())[0][1])
            continue
        lv_r = clv.check_item(it)
        if lv_r["issues"]:
            last_reason = ("lv", lv_r["issues"][:2])
            continue
        opts = {o["label"]: len(o["text"]) for o in it["options"]}
        mx = max(opts.values())
        ul = (opts["A"] == mx and list(opts.values()).count(mx) == 1) if len(opts) >= 2 else False
        if also_try_x2 and ul:
            last_reason = ("x2_unique_longest", opts)
            continue
        ok_cands.append(patch)
    if ok_cands:
        set_override(m, idx, ok_cands[0])
        return True, ok_cands[0]
    if verbose:
        print(f"  reject ({m},{idx}):", last_reason)
    return False, last_reason



def apply_packs(m: int, packs_by_idx: dict, require_not_ul=False):
    """按精确索引批量校验并落盘完整选项精修包（含 s 不变保护、规格、规则、LV 全检）。"""
    import spec_audit
    import check_learning_value as clv
    from q_common import build_item_from_spec
    results = {}
    for idx, pack in packs_by_idx.items():
        sp = copy.deepcopy(load_specs(m)[idx])
        for k, v in pack.items():
            if k in ("cw", "dw") and not isinstance(v, list):
                v = [v]
            sp[k] = v
        se = spec_audit.audit_specs([sp])
        it = build_item_from_spec(sp, "PK-TMP", MOD_NAMES[m])
        out, _, _ = spec_audit.per_item_validate([it])
        lv = clv.check_item(it)["issues"]
        lens = {o["label"]: len(o["text"]) for o in it["options"]}
        mx = max(lens.values())
        ul = lens["A"] == mx and list(lens.values()).count(mx) == 1
        if not se and not out and not lv and (not require_not_ul or not ul):
            set_override(m, idx, pack)
            results[idx] = True
        else:
            results[idx] = (se[:1], list(out.values())[:1], lv[:2], ul, lens)
    return results


def apply_by_prefix(m: int, mapping: dict, require_not_ul=False):
    """mapping: {题干前缀: 单个pack字典 或 pack候选列表}。按前缀精确匹配当前 specs 并落盘验证通过的包。"""
    specs = load_specs(m)
    out = {}
    for pref, val in mapping.items():
        idxs = [i for i, sp in enumerate(specs) if sp["s"].startswith(pref)]
        if not idxs:
            out[pref[:16]] = "PREFIX_NOT_FOUND"
            continue
        cands = val if isinstance(val, list) else [val]
        for idx in idxs:
            res = apply_packs(m, {idx: cands[0]}, require_not_ul=require_not_ul)
            if res[idx] is True:
                out[(pref[:16], idx)] = True
            else:
                # try remaining candidates
                found = False
                for c2 in cands[1:]:
                    r2 = apply_packs(m, {idx: c2}, require_not_ul=require_not_ul)
                    if r2[idx] is True:
                        found = True
                        break
                out[(pref[:16], idx)] = True if found else res[idx]
    return out
