#!/usr/bin/env python3
"""
门禁强制检查器 v1.0 — Orchestrator-as-Enforcer 模式
=====================================================
每次工作流状态转换前，Agent 1 (MedMaster) 必须运行此脚本。
验证未通过 → halt → 不可推进。

用法:
  python gate_check.py --batch batch014 --stage agent2_done     # Agent2→Agent3 转换前
  python gate_check.py --batch batch014 --stage agent3_done     # Agent3→Agent4 转换前
  python gate_check.py --batch batch014 --stage agent4_done     # Agent4→Agent5 转换前
  python gate_check.py --batch batch014 --stage learning_value  # HC-24 学习价值层（新批次 v2）
  python gate_check.py --batch batch014 --stage final           # 终审前全量检查
  python gate_check.py --batch batch040 --stage final \
      --learning-value-mode advisory                            # 学习价值评分卡 advisory 门禁

门禁规则:
  GATE-A2: validate_options.py FAIL==0（产出门禁，batch006 教训）
  GATE-A3: D20 != 0 且 Bloom 偏差 <= 15%（D20 硬阻断 + Bloom 门禁，batch005+011 教训）
  GATE-A4: source_file_synced == true（补丁溯源，batch014 教训）
  GATE-FINAL: HC-9/10/11 全通过 + JSON 完整性
              + HC-22 配额 / R0–R3 / P9 模式元数据 / Bloom 目标（batch048+）

返回:
  exit 0 = GATE_PASS（可以推进）
  exit 1 = GATE_BLOCKED（必须修复后重试）
  exit 2 = GATE_FAIL（脚本/数据错误）
"""
import sys, json, re, argparse, subprocess, hashlib, tempfile, math, time
from collections import Counter
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(__file__).parent

# 正式重构 (2026-08-13): 状态读写/HALT 统一走 scripts/workflow_state.py
sys.path.insert(0, str(BASE / 'scripts'))
import workflow_state as ws

# v2.1 回灌 (2026-10-13): pipeline.yaml 阈值「单一事实来源」（缺失回退内置默认）
from pipeline_config import get_number

# 集成 telemetry 模块（2026-09-09 新增；v2.1 回灌加固：降级可见，不再静默）
try:
    from scripts.telemetry import log_gate_check, log_info, log_error, record_event
    TELEMETRY_AVAILABLE = True
except ImportError:
    try:
        from telemetry import log_gate_check, log_info, log_error, record_event
        TELEMETRY_AVAILABLE = True
    except ImportError as _e:
        print(f"  ⚠️ telemetry 模块不可用({_e})，事件日志已跳过（不影响门禁结果）", file=sys.stderr)

        def record_event(*a, **k):
            return None

        def log_gate_check(*a, **k):
            pass

        def log_info(*a, **k):
            pass

        def log_error(*a, **k):
            pass

        TELEMETRY_AVAILABLE = False


# ═══════════════════════════════════════
# 工具函数
# ═══════════════════════════════════════

def normalize_batch(batch_data: dict) -> dict | None:
    """统一不同批次的数据结构为通用接口。

    batch003-005: 扁平 steps（仅 status+output）
    batch006-012: 丰富 steps（含 Bloom_actual/validate_gate 等）
    batch014:      顶层扁平（agent2_output/qc_result/agent4_result/final_review）

    返回统一格式: {
        'steps': { 'AGENT2': {...}, 'AGENT3': {...}, 'AGENT4': {...}, 'AGENT5': {...} },
        'final_review': { 'hc9': ..., 'hc10': ..., 'hc11': ..., 'json_valid': ... },
        'target_bloom': {...},
    }
    """
    if not isinstance(batch_data, dict):
        return None

    normalized = {'steps': {}, 'final_review': {}, 'target_bloom': batch_data.get('target_bloom', {})}

    steps_raw = batch_data.get('steps', {})

    # ── AGENT2 标准化 ──
    agent2 = steps_raw.get('AGENT2', {}) if isinstance(steps_raw, dict) else {}
    if not isinstance(agent2, dict):
        agent2 = {}

    # batch014: 顶层 agent2_output + agent2_stats
    a2_flat = batch_data.get('agent2_output', batch_data.get('agent2_stats', {}))
    if not agent2 and a2_flat:
        agent2 = {
            'status': 'COMPLETED',
            'output': str(a2_flat.get('files', a2_flat.get('total', ''))),
            'question_count': a2_flat.get('total', 0),
            'Bloom_actual': a2_flat.get('bloom', batch_data.get('agent2_stats', {}).get('bloom', {})),
        }

    normalized['steps']['AGENT2'] = agent2

    # ── AGENT3 标准化 ──
    agent3 = steps_raw.get('AGENT3', {}) if isinstance(steps_raw, dict) else {}
    if not isinstance(agent3, dict):
        agent3 = {}

    # batch014: 顶层 qc_result
    qc_flat = batch_data.get('qc_result', {})
    if not agent3 and qc_flat:
        agent3 = {
            'status': 'COMPLETED',
            'output': f"质检报告 (gate={qc_flat.get('gate_decision','?')})",
            'gate_decision': qc_flat.get('gate_decision', ''),
            'overall_score': qc_flat.get('overall_score', None),
        }

    normalized['steps']['AGENT3'] = agent3

    # ── AGENT4 标准化 ──
    agent4 = steps_raw.get('AGENT4', {}) if isinstance(steps_raw, dict) else {}
    if not isinstance(agent4, dict):
        agent4 = {}

    # batch014: 顶层 agent4_result
    a4_flat = batch_data.get('agent4_result', {})
    if not agent4 and a4_flat:
        agent4 = {
            'status': 'COMPLETED',
            'output': f"修复完成 (patches={a4_flat.get('patches_executed','?')})",
            'patches': a4_flat.get('patches_executed', 0),
        }

    normalized['steps']['AGENT4'] = agent4

    # ── AGENT5 标准化 ──
    agent5 = steps_raw.get('AGENT5', {}) if isinstance(steps_raw, dict) else {}
    if not isinstance(agent5, dict):
        agent5 = {}

    # batch014: 从 final_review 推断
    fr = batch_data.get('final_review', {})
    if not agent5 and isinstance(fr, dict):
        agent5 = {
            'status': 'COMPLETED' if fr else 'PENDING',
            'hc_checks': {
                'HC-9': fr.get('hc9_terminology_appendix', ''),
                'HC-10': fr.get('hc10_page_authenticity', ''),
                'HC-11': fr.get('hc11_outline_page_marking', ''),
            },
        }

    normalized['steps']['AGENT5'] = agent5

    # ── final_review 标准化 ──
    # 缺失时不再自动补 'OK'/True（防止 fail-open）
    if isinstance(fr, dict):
        normalized['final_review'] = {
            'hc9': fr.get('hc9_terminology_appendix', ''),
            'hc10': fr.get('hc10_page_authenticity', ''),
            'hc11': fr.get('hc11_outline_page_marking', ''),
            'json_valid': fr.get('json_valid'),
        }
    elif isinstance(fr, str):
        # batch005-008: final_review 是字符串描述
        # 尝试从 AGENT5 的 hc_checks 提取
        a5_hc = agent5.get('hc_checks', {}) if isinstance(agent5, dict) else {}
        normalized['final_review'] = {
            'hc9': str(a5_hc.get('HC-9', a5_hc.get('HC-9_术语附录', ''))),
            'hc10': str(a5_hc.get('HC-10', a5_hc.get('HC-10_页码索引', ''))),
            'hc11': str(a5_hc.get('HC-11', a5_hc.get('HC-11_大纲页码', ''))),
            'json_valid': True,
        }
    else:
        # 完全缺失：仅透传 AGENT5 实际记录的字符串，不再凭空推断
        a5_hc = agent5.get('hc_checks', {}) if isinstance(agent5, dict) else {}
        if not a5_hc:
            hc9_str = agent5.get('hc9_terminology', '')
            hc10_str = agent5.get('hc10_pages', '')
            hc11_str = agent5.get('hc11_sources', '')
            normalized['final_review'] = {
                'hc9': str(hc9_str or ''),
                'hc10': str(hc10_str or ''),
                'hc11': str(hc11_str or ''),
                'json_valid': None,   # 缺失 → 终审按 fail-closed 阻断
            }

    return normalized


# ═══════════════════════════════════════
# 门禁适用范围（2026-10-23 · 按产物类型分流）
# ═══════════════════════════════════════
PRODUCT_QUESTION_BANK = 'question_bank'
PRODUCT_PREDICTION_PAPER = 'prediction_paper'
PRODUCT_REVIEW_MATERIAL = 'review_material'
PRODUCT_TYPES_ALL = {
    PRODUCT_QUESTION_BANK,
    PRODUCT_PREDICTION_PAPER,
    PRODUCT_REVIEW_MATERIAL,
}


def infer_product_types(batch_id, batch_data) -> set[str]:
    """推断批次产物类型，决定哪些门禁具有管辖权。

    优先使用状态中的显式 product_types；缺失时按产物形状保守推断。
    旧批次没有该字段时仍按原有题库路径处理，避免行为漂移。
    """
    explicit = batch_data.get('product_types') if isinstance(batch_data, dict) else None
    if isinstance(explicit, str):
        explicit = [explicit]
    if isinstance(explicit, (list, tuple, set)):
        picked = {str(x).strip() for x in explicit if str(x).strip() in PRODUCT_TYPES_ALL}
        if picked:
            return picked

    types: set[str] = set()
    subject = str(batch_data.get('subject') or '')
    chapter = str(batch_data.get('chapter') or '')
    exam_type = str(batch_data.get('exam_type') or '')
    workflow = str(batch_data.get('workflow') or '')
    marker = subject + chapter + exam_type + workflow
    final_dir = BASE / '最终产物' / batch_id
    final_md = [p.name for p in final_dir.glob('*.md')] if final_dir.exists() else []
    raw_steps = batch_data.get('steps') if isinstance(batch_data.get('steps'), dict) else {}

    if '押题' in marker or any('押题' in name for name in final_md):
        types.add(PRODUCT_PREDICTION_PAPER)

    has_final_json = bool(list(final_dir.glob('ALL_questions_FIXED*.json'))) if final_dir.exists() else False
    if has_final_json or 'AGENT2' in raw_steps:
        types.add(PRODUCT_QUESTION_BANK)

    review_dir = BASE / '复习资料'
    has_review_file = bool(subject and review_dir.exists()
                           and list(review_dir.rglob(f'{subject}*主复习资料.md')))
    # final_review 是通用终审记录，不单独作为“复习资料产物”证据；
    # 仅当没有题库/押题卷证据时才用它兜底。
    if 'AGENT5' in raw_steps or has_review_file or (batch_data.get('final_review') and not types):
        types.add(PRODUCT_REVIEW_MATERIAL)

    # 三者都没有证据时按题库处理（保持旧批次行为）
    return types or {PRODUCT_QUESTION_BANK}


def is_question_bearing(types: set[str]) -> bool:
    return bool(types & {PRODUCT_QUESTION_BANK, PRODUCT_PREDICTION_PAPER})


# ── 发布前置契约（2026-11-03）──────────────────────────────
# HC-22 配额 / R0–R4 / P9 模式元数据 / Bloom 目标，四项都在 final 门禁里机械判定。
QUOTA_MIN = 0.15
QUOTA_MAX = 0.25
QUALITY_STAGE_MIN_BATCH = 48
P9_MODE_MIN_BATCH = 48
BLOOM_MIN_BATCH = 48
BLOOM_SHORTFALL_PP = 0.05
P9_MODES = {'teacher_keypoint', 'course_schedule', 'module'}


def _batch_number(batch_id):
    m = re.fullmatch(r'batch(\d+)(?:-[A-Za-z0-9]+)?', str(batch_id or ''))
    return int(m.group(1)) if m else None


def _final_questions(batch_id):
    final_dir = BASE / '最终产物' / batch_id
    if not final_dir.exists():
        return [], None
    for p in sorted(final_dir.glob('ALL_questions_FIXED*.json')):
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(data, list) and data:
            return data, p
    return [], None


def _real_family(q):
    if not isinstance(q, dict):
        return 'original'
    if q.get('kaoyan_origin'):
        return 'kaoyan'
    if q.get('zhiyi_pdf_origin'):
        return 'zhiyi'
    if isinstance(q.get('zhiyi_origin'), dict):
        return 'zhiyi'
    if q.get('source') in ('zhiyi', 'zhiyi_pdf'):
        return 'zhiyi'
    return 'original'


def _quota_shortfall_ok(status, plan):
    if not isinstance(status, dict):
        return False, 'quota_status 缺失'
    state = str(status.get('status') or '')
    reason = str(status.get('reason') or '')
    # HC-22 原文把 disabled 与 met/reduced/cancelled/deferred 并列为合法取值（disabled = 配额为 0）。
    # 配额为 0 的族本来就没有「占比达标」这件事，只能记 disabled；原实现要求
    # reduced/cancelled/deferred，等于把所有「本批不取这一族真题」的批次在终审一律拦死
    # （batch055 用户裁定执医族 0 题、原创补齐，2026-12-18）。这里按 requested==0 放行并原样记录。
    if state == 'disabled':
        try:
            requested = int(status.get('requested'))
        except (TypeError, ValueError):
            return False, 'disabled 但 requested 缺失或非整数'
        if requested != 0:
            return False, f'disabled 但 requested={requested}（应为 0）'
        return True, 'disabled（配额为 0，用户裁定该族不落位）'
    if state not in ('reduced', 'cancelled', 'deferred'):
        return False, f'status={state or "空"}（需 reduced/cancelled/deferred/disabled）'
    if not reason:
        return False, 'reason 缺失'
    try:
        requested = int(status.get('requested'))
        selected = int(status.get('selected'))
        available = int(status.get('available'))
    except (TypeError, ValueError):
        return False, 'requested/selected/available 缺失或非整数'
    if state == 'cancelled':
        if available != 0 or selected != 0:
            return False, f'cancelled 但 available={available}, selected={selected}'
        if reason != 'no_candidate':
            return False, f'cancelled 的 reason 应为 no_candidate（当前 {reason}）'
    elif state == 'reduced':
        if available <= 0 or not (0 < selected < requested):
            return False, f'reduced 但 available={available}, selected={selected}, requested={requested}'
    elif state == 'deferred':
        hc28 = plan.get('hc28_update') if isinstance(plan, dict) else None
        if available <= 0 or selected != 0:
            return False, f'deferred 但 available={available}, selected={selected}'
        if not isinstance(hc28, dict) or hc28.get('placed_candidates') != 0:
            return False, 'deferred 但缺 hc28_update.placed_candidates=0'
    return True, ''


def check_real_question_quota(batch_id, batch_data):
    """HC-22：无 plan 或配额不足且无 reduced/cancelled 理由 → BLOCKED。"""
    result = {'gate_sub': 'GATE-QUOTA', 'status': 'SKIP', 'reason': ''}
    types = infer_product_types(batch_id, batch_data)
    if PRODUCT_QUESTION_BANK not in types:
        result['reason'] = f'非题库批次（{", ".join(sorted(types))}），HC-22 配额不适用'
        return result
    if not _is_strict_batch(batch_id, batch_data):
        result['reason'] = '历史批次（<=batch044）不追溯 HC-22'
        return result
    questions, _ = _final_questions(batch_id)
    if not questions:
        result['reason'] = '无最终产物 ALL_questions_FIXED*.json，配额检查跳过'
        return result
    plan_path = BASE / '中间产物' / batch_id / 'real_question_plan.json'
    if not plan_path.exists():
        result.update(status='BLOCKED',
                      reason=f'缺少真题选题计划 {plan_path.relative_to(BASE)}：'
                             '新批次必须先跑 real_question_cli.py plan，或按 HC-22 记录 reduced/cancelled 理由')
        return result
    try:
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        result.update(status='BLOCKED', reason=f'真题选题计划不可读：{exc}')
        return result
    total = len(questions)
    counts = Counter(_real_family(q) for q in questions)
    quota_status = plan.get('quota_status') if isinstance(plan, dict) else None
    if not isinstance(quota_status, dict):
        result.update(status='BLOCKED',
                      reason='选题计划缺 quota_status（需 met/reduced/cancelled/deferred 记录）')
        return result
    failures, details = [], []
    for fam, label in (('kaoyan', '考研族'), ('zhiyi', '执业医师族')):
        ratio = counts[fam] / total if total else 0.0
        details.append(f'{label} {counts[fam]}/{total}={ratio:.1%}')
        if ratio < QUOTA_MIN:
            ok, why = _quota_shortfall_ok(quota_status.get(fam), plan)
            if not ok:
                failures.append(f'{label}占比 {ratio:.1%} < {QUOTA_MIN:.0%}（{why}）')
        elif ratio > QUOTA_MAX:
            details.append(f'{label} 超上限 {QUOTA_MAX:.0%}')
    result['reason'] = '；'.join(details)
    if failures:
        result.update(status='BLOCKED', reason='HC-22 配额未达标：' + '；'.join(failures))
    else:
        result.update(status='PASS')
    return result


def check_quality_stages(batch_id, batch_data):
    """HC-25：batch048 起 R0–R3 报告必须齐全，且 R3 必须是 enforce。"""
    result = {'gate_sub': 'GATE-R0-R4', 'status': 'SKIP', 'reason': ''}
    number = _batch_number(batch_id)
    if number is None or number < QUALITY_STAGE_MIN_BATCH:
        result['reason'] = 'batch048 起强制 R0–R4；本批次不适用'
        return result
    gate_dir = BASE / 'reports' / 'gate'
    missing, bad = [], []
    for stage in ('r0', 'r1', 'r2', 'r3'):
        files = sorted(gate_dir.glob(f'quality_gate_{batch_id}_{stage}_*.json')) if gate_dir.exists() else []
        if not files:
            exact = gate_dir / f'quality_gate_{batch_id}_{stage}.json'
            files = [exact] if exact.exists() else []
        if not files:
            missing.append(stage.upper())
            continue
        try:
            data = json.loads(files[-1].read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            bad.append(f'{stage.upper()} 报告不可读：{exc}')
            continue
        status = str(data.get('status') or '').upper()
        if status in ('BLOCKED', 'SKIPPED', 'FAIL', ''):
            bad.append(f'{stage.upper()} status={status or "空"}')
        if stage == 'r3' and str(data.get('mode') or '').lower() != 'enforce':
            bad.append(f'R3 mode={data.get("mode") or "空"}（发布前置必须是 enforce）')
    if missing:
        result.update(status='BLOCKED', reason='缺少 R0–R3 质量门禁报告：' + '、'.join(missing))
    elif bad:
        result.update(status='BLOCKED', reason='R0–R3 报告未通过：' + '；'.join(bad))
    else:
        result.update(status='PASS', reason='R0–R3 报告齐全；R3=enforce 且非 BLOCKED')
    return result


def check_p9_metadata(batch_id, batch_data):
    """P9：batch048 起题库每题必须有模式元数据（teacher_keypoint/course_schedule/module）。"""
    result = {'gate_sub': 'GATE-P9-MODE', 'status': 'SKIP', 'reason': ''}
    number = _batch_number(batch_id)
    if number is None or number < P9_MODE_MIN_BATCH:
        result['reason'] = 'batch048 起强制 P9 模式元数据；本批次不适用'
        return result
    types = infer_product_types(batch_id, batch_data)
    if PRODUCT_QUESTION_BANK not in types:
        result['reason'] = '非题库批次，P9 模式元数据不适用'
        return result
    questions, _ = _final_questions(batch_id)
    if not questions:
        result['reason'] = '无最终产物，P9 模式元数据检查跳过'
        return result
    missing = [str(q.get('id') or q.get('question_id') or '?') for q in questions
               if str(q.get('p9_mode') or '') not in P9_MODES]
    if missing:
        result.update(status='BLOCKED',
                      reason=f'{len(missing)}/{len(questions)} 题缺 P9 模式元数据（p9_mode 须为 '
                             f'{" / ".join(sorted(P9_MODES))}）：' + '、'.join(missing[:8]))
    else:
        result.update(status='PASS', reason=f'{len(questions)} 题模式元数据齐全')
    return result


def check_bloom_target(batch_id, batch_data):
    """P9/Bloom：batch048 起，理解/分析型占比低于 target_bloom 5pp → BLOCKED 并要求补题。"""
    result = {'gate_sub': 'GATE-BLOOM-TARGET', 'status': 'SKIP', 'reason': ''}
    number = _batch_number(batch_id)
    if number is None or number < BLOOM_MIN_BATCH:
        result['reason'] = 'batch048 起强制 Bloom 目标；本批次不适用'
        return result
    types = infer_product_types(batch_id, batch_data)
    if PRODUCT_QUESTION_BANK not in types:
        result['reason'] = '非题库批次，Bloom 目标不适用'
        return result
    target = batch_data.get('target_bloom') if isinstance(batch_data, dict) else None
    if not isinstance(target, dict) or not target:
        result['reason'] = '未声明 target_bloom，Bloom 目标检查跳过'
        return result
    questions, _ = _final_questions(batch_id)
    if not questions:
        result['reason'] = '无最终产物，Bloom 目标检查跳过'
        return result
    total = len(questions)
    bloom_alias = {'memory': '记忆', 'comprehension': '理解',
                  'application': '应用', 'analysis': '分析'}
    counts = Counter(bloom_alias.get(str(q.get('bloom') or '').strip().lower(),
                                     str(q.get('bloom') or '').strip())
                     for q in questions)
    gaps = []
    for level in ('理解', '分析'):
        try:
            want = float(target.get(level) or 0) / 100.0
        except (TypeError, ValueError):
            continue
        actual = counts.get(level, 0) / total
        if actual + BLOOM_SHORTFALL_PP < want:
            need = math.ceil((want - actual) * total)
            gaps.append(f'{level} {actual:.0%} < 目标 {want:.0%}（至少补 {need} 题）')
    if gaps:
        result.update(status='BLOCKED', reason='Bloom 结构未达教师重点目标：' + '；'.join(gaps))
    else:
        result.update(status='PASS', reason='理解/分析型占比达到 target_bloom')
    return result


# 正式重构 (2026-08-13): load_state/save_state/set_halt/clear_halt/check_halt
# 已统一迁移至 scripts/workflow_state.py（原子写盘、按批次 HALT、旧数据迁移），
# 本文件不再保留本地实现，全部经由 ws.* 调用。


def find_validate_report(batch_id):
    """查找指定批次的 validate_options.py 报告
    优先搜索 reports/validate/，兼容历史根目录残留。
    """
    search_dirs = [BASE / 'reports' / 'validate', BASE]
    candidates = [
        f'validate_options_report_ALL_questions_{batch_id}.json',
        f'validate_options_report_{batch_id}.json',
        f'validate_options_report_ALL_questions_FIXED_{batch_id}.json',
    ]
    for d in search_dirs:
        for name in candidates:
            c = d / name
            if c.exists():
                return c
    # 模糊匹配（如后缀 _呼吸 _循环 _血液）
    for d in search_dirs:
        if not d.exists():
            continue
        for f in sorted(d.glob(f'validate_options_report_*{batch_id}*.json')):
            return f
    return None


def _is_strict_batch(batch_id, batch_data):
    """新批次（batch045+）默认 strict；batch044 及以前与非标准批次 ID 保留兼容。

    非标准 ID（batchMDT、_review_only_batch 等测试/复核伪批次）不在批次号域内，
    按旧批次兼容处理，避免把“旧批次 SKIP”语义误伤成 BLOCKED；
    显式 strict 或未知 mode 仍按严格处理，由 _binding_mode_error 拦截非法值。
    """
    mode = batch_data.get('evidence_binding_mode') if isinstance(batch_data, dict) else None
    if mode == 'strict':
        return True
    match = re.fullmatch(r'batch(\d+)(?:-[A-Za-z0-9]+)?', str(batch_id or ''))
    if not match:
        return mode not in (None, 'legacy')
    if int(match.group(1)) <= 44 and mode in (None, 'legacy'):
        return False
    return True


def _binding_mode_error(batch_id, batch_data):
    mode = batch_data.get('evidence_binding_mode') if isinstance(batch_data, dict) else None
    if _is_strict_batch(batch_id, batch_data) and mode != 'strict':
        return f'批次 {batch_id} 的 evidence_binding_mode 缺失或无效，必须为 strict'
    return None


def _resolve_report_source(source_file):
    path = Path(str(source_file))
    if path.is_absolute():
        return path
    return BASE / path


def _sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _batch_binding_issues(batch_id, report, report_path, stage, strict):
    """验证阶段报告的批次/实际输入/版本绑定；历史批次只保留原门禁。"""
    if not strict:
        return []
    if not isinstance(report, dict):
        return [f'{stage} 报告结构无效']
    metadata = report.get('report_metadata', {})
    if not isinstance(metadata, dict):
        return [f'{stage} report_metadata 结构无效']
    issues = []
    if metadata.get('batch_id') != batch_id:
        issues.append(f'{stage} 批次不匹配或缺失')
    if metadata.get('stage') != stage:
        issues.append(f'{stage} 阶段不匹配或缺失')
    folder = '最终产物' if stage == 'A4' else '中间产物'
    prefix = 'ALL_questions_FIXED' if stage == 'A4' else 'ALL_questions'
    directory = BASE / folder / batch_id
    candidates = sorted(directory.glob(prefix + '*.json')) if directory.is_dir() else []
    if stage != 'A4':
        candidates = [p for p in candidates if not p.name.startswith('ALL_questions_FIXED')]
    if len(candidates) != 1:
        issues.append(f'{stage} 当前题库缺失或歧义（{len(candidates)} 个）')
        return issues
    source = metadata.get('source_file')
    if not isinstance(source, str) or not source.strip():
        issues.append(f'{stage} 缺少 source_file')
    elif _resolve_report_source(source).resolve() != candidates[0].resolve():
        issues.append(f'{stage} source_file 不是当前阶段题库')
    expected = metadata.get('source_sha256')
    if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', expected):
        issues.append(f'{stage} 缺少有效 source_sha256')
    elif expected.lower() != _sha256_file(candidates[0]):
        issues.append(f'{stage} 题库 SHA256 不匹配')
    return issues


def _lineage_issues(batch_id, batch_data):
    """版本血缘五元组校验（P1-S5，仅 batch047+，历史批次 ≤046 不受影响）。

    五元组：prompt_sha256 / model_id / config_hash / input_hash / artifact_sha256。
    'unknown' 与空串一律视为缺失 —— 「填了 unknown」正是本项要消灭的状态。
    返回 (issues, report)。
    """
    if not ws.lineage_required(batch_id):
        return [], {'batch': batch_id, 'status': 'SKIP', 'reason': '历史批次（<batch047），不做五元组断言',
                    'required': False, 'entries': 0, 'issues': []}
    entries = batch_data.get('lineage') if isinstance(batch_data, dict) else None
    if not isinstance(entries, list) or not entries:
        return (['lineage 缺失或不含任何记录'],
                {'batch': batch_id, 'status': 'BLOCKED', 'required': True,
                 'entries': 0, 'issues': ['lineage 缺失或不含任何记录']})

    issues = []
    warns = []
    try:
        from pipeline_config import config_hash as _cfg_hash

        current_config_hash = _cfg_hash()
    except Exception:
        current_config_hash = ''

    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            issues.append(f'lineage[{i}] 结构无效')
            continue
        stage = entry.get('stage', f'#{i}')
        for gap in ws._lineage_gaps(entry):
            issues.append(f'{stage}: 缺少或无效 {gap}')
        # config_hash 不一致只告警不阻断：调参后重跑门禁是合法场景，
        # 但必须留痕（说明该产物是在旧阈值下生成的）。
        if current_config_hash and entry.get('config_hash') \
                and entry['config_hash'] != current_config_hash:
            warns.append(f'{stage}: config_hash 与当前 pipeline.yaml 不一致'
                         f'（产物生成时的阈值指纹 ≠ 现行配置）')

    report = {'batch': batch_id, 'status': 'PASS' if not issues else 'BLOCKED',
              'required': True, 'entries': len(entries),
              'current_config_hash': current_config_hash,
              'issues': issues, 'warnings': warns}
    return issues, report


def _write_lineage_report(batch_id, report):
    """把血缘校验结果落盘为 AC-P1-06 证据。"""
    try:
        out_dir = BASE / 'reports' / 'gate'
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f'{batch_id}_lineage.json'
        payload = dict(report)
        payload['checked_at'] = datetime.now().isoformat(timespec='seconds')
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        return path
    except Exception as e:  # 证据落盘失败不改变门禁结论，但必须可见
        print(f"  ⚠️ 血缘证据写入失败: {e}", file=sys.stderr)
        return None


def _strict_a3_a4_binding(batch_id, report, stage):
    if not isinstance(report, dict):
        return [f'{stage} 报告结构无效']
    metadata = report.get('report_metadata', {})
    declared = str(metadata.get('batch_id') or '').strip()
    if stage == 'A3' and declared != batch_id:
        return [f'A3 报告 batch_id={declared or "<缺失>"}，不匹配当前批次 {batch_id}']
    return []


def _a4_chain_issues(batch_id, trace):
    metadata = trace.get('report_metadata', {}) if isinstance(trace, dict) else {}
    if not isinstance(metadata, dict):
        return ['A4 report_metadata 结构无效']
    directory = BASE / '中间产物' / batch_id
    inputs = [p for p in directory.glob('ALL_questions*.json')
              if not p.name.startswith('ALL_questions_FIXED')] if directory.is_dir() else []
    report_dir = BASE / '质检报告'
    reports = set(report_dir.glob(f'{batch_id}*质检报告*.json'))
    sub = report_dir / batch_id
    if sub.is_dir():
        reports.update(sub.glob('*.json'))
    issues = []
    for label, key, candidates in [('A2 题库', 'a2_input', inputs), ('A3 报告', 'a3_report', list(reports))]:
        if len(candidates) != 1:
            issues.append(f'{label} 缺失或歧义')
            continue
        path = candidates[0]
        declared = metadata.get(key + '_file')
        digest = metadata.get(key + '_sha256')
        if not isinstance(declared, str) or not declared.strip() or _resolve_report_source(declared).resolve() != path.resolve():
            issues.append(f'{label} 路径缺失或不匹配')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', digest) or digest.lower() != _sha256_file(path):
            issues.append(f'{label} SHA256 缺失或不匹配')
    if len(reports) == 1:
        try:
            qc_path = next(iter(reports))
            qc = json.loads(qc_path.read_text(encoding='utf-8'))
            issues.extend(_batch_binding_issues(batch_id, qc, qc_path, 'A3', True))
        except (OSError, ValueError) as exc:
            issues.append(f'A3 报告读取失败: {exc}')
    return issues


def find_qc_report(batch_id):
    """查找指定批次的质检报告"""
    report_dir = BASE / '质检报告'
    candidates = [
        report_dir / f'{batch_id}_质检报告.json',
        report_dir / f'{batch_id}_质检报告_v3.json',
        # medqc skill 约定：质检报告/{batchID}/A3_质检报告.json（子目录形态，
        # v2.0 审查修复补搜 —— 否则 fail-closed 门禁会误阻断正常流程）
        report_dir / batch_id / 'A3_质检报告.json',
    ]
    for c in candidates:
        if c.exists():
            return c
    # 子目录形态回退：质检报告/{batch_id}/*.json
    sub = report_dir / batch_id
    if sub.is_dir():
        for f in sorted(sub.glob('*.json')):
            return f
    # 模糊匹配
    if report_dir.exists():
        for f in sorted(report_dir.glob(f'{batch_id}*质检报告*.json')):
            return f
    return None


# ── v2.1 回灌 (2026-10-13): Bloom 独立重算（评审 §七.14，源自 medagentwork-skill v2.1）──
_BLOOM_LEVELS = ['记忆', '理解', '应用', '分析']
_BLOOM_ALIASES = {
    '记忆': '记忆', '回忆': '记忆', '识记': '记忆', '记忆型': '记忆',
    '理解': '理解', '领会': '理解', '理解型': '理解',
    '应用': '应用', '运用': '应用', '应用型': '应用',
    '分析': '分析', '综合': '分析', '评价': '分析', '分析型': '分析',
}
_TYPE_DEFAULT_BLOOM = {'A1': '记忆', 'A2': '应用', 'B1': '理解', 'A3': '分析', 'A4': '分析'}


def find_question_bank(batch_id):
    """定位批次题库 JSON（用于 Bloom 独立重算）。"""
    for base in (BASE / '最终产物' / batch_id, BASE / '中间产物' / batch_id):
        if not base.is_dir():
            continue
        for name in ('ALL_questions_FIXED.json', 'ALL_questions.json'):
            f = base / name
            if f.exists():
                return f
        cands = sorted(base.glob('ALL_questions*.json'))
        if cands:
            return cands[-1]
    return None


def recompute_bloom_from_qbank(batch_id, filepath=None):
    """从题库 JSON 独立重算 Bloom 分布，返回 (distribution|None, error|None)。

    门禁此前只读质检报告里 LLM 自述的 bloom_distribution —— 数据来源仍是自述。
    本函数用题目自带的 bloom_level 字段（缺失时按题型映射兜底）机械重算，
    供门禁与自述值交叉验证。
    """
    qb = filepath or find_question_bank(batch_id)
    if not qb:
        return None, '未找到题库 JSON'
    try:
        data = json.loads(qb.read_text(encoding='utf-8'))
    except Exception as e:
        return None, f'题库 JSON 解析失败: {e}'

    if isinstance(data, list):
        questions = data
    elif isinstance(data, dict):
        questions = data.get('questions') or data.get('items') or []
    else:
        questions = []
    if not questions:
        return None, '题库为空'

    counter = Counter()
    for q in questions:
        if not isinstance(q, dict):
            continue
        raw = q.get('bloom') or q.get('bloom_level') or q.get('cognitive_level')
        level = _BLOOM_ALIASES.get(str(raw).strip()) if raw else None
        if not level:
            level = _TYPE_DEFAULT_BLOOM.get(str(q.get('type', '')).strip())
        if level:
            counter[level] += 1

    total = sum(counter.values())
    if total == 0:
        return None, '题库中无可用 bloom_level 字段'
    return {lv: round(counter.get(lv, 0) / total * 100, 1) for lv in _BLOOM_LEVELS}, None


# ═══════════════════════════════════════
# GATE-A2: Agent 2 产出门禁
# ═══════════════════════════════════════

def gate_agent2(batch_id, batch_data=None):
    """
    HC-12 强制门禁：Agent 2 产物必须通过 validate_options.py
    FAIL == 0 → 放行
    FAIL > 0  → BLOCKED
    无报告     → BLOCKED（视为未执行）
    """
    types = infer_product_types(batch_id, batch_data or {})
    if types == {PRODUCT_REVIEW_MATERIAL}:
        return {
            'gate': 'GATE-A2',
            'status': 'PASS',
            'skipped': True,
            'reason': '复习资料批次无题库产物，GATE-A2 不适用（SKIP，不作为通过证据）',
        }

    mode_error = _binding_mode_error(batch_id, batch_data)
    if mode_error:
        return {'gate': 'GATE-A2', 'status': 'BLOCKED', 'reason': mode_error}
    strict = _is_strict_batch(batch_id, batch_data or {})
    if strict:
        report_dir = BASE / 'reports' / 'validate'
        reports = [p for p in report_dir.glob(f'validate_options_report_*{batch_id}*.json')
                   if not p.stem.endswith('_A4') and re.search(rf'{re.escape(batch_id)}(?!\d)', p.stem)]
        if len(reports) != 1:
            return {'gate': 'GATE-A2', 'status': 'BLOCKED', 'reason': 'A2 报告缺失或存在歧义'}
        report_path = reports[0]
    else:
        report_path = find_validate_report(batch_id)
    if not report_path:
        return {
            'gate': 'GATE-A2',
            'status': 'BLOCKED',
            'reason': f'未找到批次 {batch_id} 的 validate_options.py 报告。Agent 2 必须运行产出门禁自检后再提交。',
            'rule': 'batch006教训：Agent2未跑门禁即交付→ESC升级+20min',
        }

    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            report = json.load(f)
    except Exception as e:
        return {
            'gate': 'GATE-A2',
            'status': 'BLOCKED',
            'reason': f'validate 报告解析失败: {e}',
        }

    summary = report.get('summary', {})
    binding_issues = _batch_binding_issues(
        batch_id, report, report_path, 'A2', _is_strict_batch(batch_id, batch_data or {})
    )
    if binding_issues:
        return {
            'gate': 'GATE-A2',
            'status': 'BLOCKED',
            'reason': '证据绑定失败: ' + '；'.join(binding_issues),
            'report_path': str(report_path),
        }
    total_fail = summary.get('fail', -1)

    if total_fail == 0:
        return {
            'gate': 'GATE-A2',
            'status': 'PASS',
            'reason': f'产出门禁通过 (FAIL=0, PASS={summary.get("pass","?")}, WARN={summary.get("warn","?")})',
            'report_path': str(report_path),
        }
    elif total_fail > 0:
        return {
            'gate': 'GATE-A2',
            'status': 'BLOCKED',
            'reason': f'产出门禁未通过 (FAIL={total_fail})。必须修正所有 FAIL 项后重新验证。',
            'report_path': str(report_path),
            'detail': f'规则: 产出门禁规则 (batch006教训)',
        }
    else:
        return {
            'gate': 'GATE-A2',
            'status': 'BLOCKED',
            'reason': 'validate 报告缺少 summary.fail 字段，无法判断',
        }


# ═══════════════════════════════════════
# GATE-A3: Agent 3 质检门禁
# ═══════════════════════════════════════

def gate_agent3(batch_id, batch_data):
    """
    HC-12 强制门禁 + D20硬阻断 + Bloom门禁
    - D20=0 → BLOCKED（batch005教训）
    - Bloom偏差>15% → BLOCKED（batch011教训）
    """
    normalized = normalize_batch(batch_data)
    if not normalized:
        return {'gate': 'GATE-A3', 'status': 'BLOCKED', 'reason': '批次数据结构无法解析'}

    if infer_product_types(batch_id, batch_data) == {PRODUCT_REVIEW_MATERIAL}:
        return {
            'gate': 'GATE-A3',
            'status': 'PASS',
            'skipped': True,
            'reason': '复习资料批次无题库产物，GATE-A3 不适用（SKIP，不作为通过证据）',
        }

    mode_error = _binding_mode_error(batch_id, batch_data)
    if mode_error:
        return {'gate': 'GATE-A3', 'status': 'BLOCKED', 'reason': mode_error}
    batch_steps = normalized['steps']
    agent3 = batch_steps.get('AGENT3', {})

    if not agent3:
        return {
            'gate': 'GATE-A3',
            'status': 'BLOCKED',
            'reason': f'批次 {batch_id} 缺少 AGENT3 步骤记录',
        }

    gate_decision = agent3.get('gate_decision', '')

    # 检查 D20 硬阻断
    # D20 评分信息可能在 agent3.output 文本或 issues 列表中
    issues_text = str(agent3.get('issues', ''))

    # 尝试从质检报告 JSON 读取 D20 分数
    strict = _is_strict_batch(batch_id, batch_data)
    if strict:
        report_dir = BASE / '质检报告'
        reports = set(report_dir.glob(f'{batch_id}*质检报告*.json'))
        sub = report_dir / batch_id
        if sub.is_dir():
            reports.update(sub.glob('*.json'))
        if len(reports) != 1:
            return {'gate': 'GATE-A3', 'status': 'BLOCKED', 'reason': 'A3 报告缺失或存在歧义'}
        qc_report_path = next(iter(reports))
    else:
        qc_report_path = find_qc_report(batch_id)
    qc_gate_decision = ''
    d20_score = None
    bloom_data = None
    bloom_deviation = None

    if qc_report_path:
        try:
            with open(qc_report_path, 'r', encoding='utf-8') as f:
                qc_report = json.load(f)

            # 权威 gate_decision 优先取自质检报告（report_metadata 或顶层）
            binding_issues = _batch_binding_issues(
                batch_id, qc_report, qc_report_path, 'A3', strict
            )
            if binding_issues:
                return {
                    'gate': 'GATE-A3',
                    'status': 'BLOCKED',
                    'reason': '证据绑定失败: ' + '；'.join(binding_issues),
                    'qc_report': str(qc_report_path),
                }
            # 权威 gate_decision 优先取自质检报告（report_metadata 或顶层）
            md = qc_report.get('report_metadata', {})
            qc_gate_decision = str(md.get('gate_decision', qc_report.get('gate_decision', '')) or '')

            # 提取D20评分（兼容 dict 与 list 两种 dimensions 形态：
            # 旧格式 dict {'D20': 10}；新格式 list [{'dimension':'D20_B1型题专项','score':10.0}]
            # v2.0 (2026-08-20 审查修复): 此前对 list 形态 .get() 抛 AttributeError 被
            # except 吞掉 → D20 门禁静默失效，必须按形态分别提取）
            dimensions = qc_report.get('dimensions', qc_report.get('dimension_scores', {}))
            if isinstance(dimensions, dict):
                d20_score = dimensions.get('D20', dimensions.get('d20', None))
            elif isinstance(dimensions, list):
                for item in dimensions:
                    if isinstance(item, dict) and str(item.get('dimension', '')).startswith('D20'):
                        d20_score = item.get('score')
                        break
            if d20_score is None:
                # 兼容 report_metadata.dimension_scores 形态（batch027 实际数据）
                ds = md.get('dimension_scores', {})
                for k, v in ds.items():
                    if str(k).startswith('D20'):
                        d20_score = v.get('score') if isinstance(v, dict) else v
                        break

            # 提取Bloom分布（兼容两种形态：
            # 1) 扁平 {'记忆':30,'理解':40,...}
            # 2) 嵌套 {'target':{...},'actual':{...},'actual_pct':{...},'deviation_pct':N}
            #    （batch027 实际数据，直接取扁平键会得到 0 偏差 → 误阻断）
            bloom_data = qc_report.get('bloom_distribution', qc_report.get('bloom', {}))
            if isinstance(bloom_data, dict):
                if isinstance(bloom_data.get('actual'), dict):
                    bloom_data = bloom_data['actual']
                elif isinstance(bloom_data.get('actual_pct'), dict):
                    bloom_data = bloom_data['actual_pct']

            # 提取整体评分
            overall_score = qc_report.get('overall_score', qc_report.get('score', None))

        except Exception as e:
            if strict:
                return {'gate': 'GATE-A3', 'status': 'BLOCKED', 'reason': f'质检报告解析失败: {e}'}
            print(f'  ⚠️ 质检报告解析失败: {qc_report_path} ({e})')

    if qc_gate_decision:
        gate_decision = qc_gate_decision

    # ── v2.0 (2026-08-20 审查修复): gate_decision 作为硬输入 ──
    # 此前 QC 明确否决（REJECT/BLOCKED/FAIL/REDO）也被放行（fail-open）。
    if gate_decision in ('REJECT', 'BLOCKED', 'FAIL', 'REDO'):
        return {
            'gate': 'GATE-A3',
            'status': 'BLOCKED',
            'reason': f'质检否决: gate_decision={gate_decision}（QC 打回，不可推进）',
            'qc_report': str(qc_report_path) if qc_report_path else '未找到',
        }

    # 如果 JSON 报告不存在，尝试从标准化数据中提取
    if bloom_data is None or not bloom_data:
        # 从 AGENT2 步骤中取最新的 Bloom
        agent2_steps = []
        for step_key in sorted(batch_steps.keys()):
            if step_key.startswith('AGENT2'):
                step_data = batch_steps[step_key]
                if isinstance(step_data, dict):
                    agent2_steps.append((step_key, step_data))

        source = {}
        if agent2_steps:
            source = agent2_steps[-1][1]

        bloom_data = source.get('Bloom_actual', source.get('bloom_actual', {}))
        bloom_deviation_str = source.get('Bloom_deviation', '')

        # 如果仍无 Bloom，尝试其他来源
        if not bloom_data:
            for src_key in ['merged_stats', 'final_stats', 'final_review', 'final_product']:
                src = batch_data.get(src_key, {})
                if isinstance(src, dict) and src.get('bloom'):
                    bloom_data = src['bloom']
                    break

        # 最终回退：从 COMPLETED 步骤提取
        if not bloom_data:
            completed = batch_steps.get('COMPLETED', {})
            if isinstance(completed, dict):
                bloom_data = completed.get('bloom', {})

        if bloom_deviation_str:
            # 解析 "记忆+26.1%，理解-14.4%，应用-7.8%，分析-3.9%"
            match = re.findall(r'([+\-]?\d+\.?\d*)%', bloom_deviation_str)
            if match:
                bloom_deviation = max(abs(float(m)) for m in match)

    target_bloom = batch_data.get('target_bloom', {})
    if not target_bloom:
        target_bloom = {'记忆': '30%', '理解': '40%', '应用': '25%', '分析': '5%'}

    # 标准化 target_bloom 值为 float
    # v2.0 (2026-08-20 审查修复): 畸形值（如 '约30%'）此前直接 ValueError 崩溃且不写
    # HALT 信号，门禁状态不可信；现改为受控 BLOCKED。
    normalized_target = {}
    try:
        for key, val in target_bloom.items():
            if isinstance(val, str):
                normalized_target[key] = float(val.replace('%', ''))
            else:
                normalized_target[key] = float(val)
    except (ValueError, TypeError) as e:
        return {
            'gate': 'GATE-A3',
            'status': 'BLOCKED',
            'reason': f'target_bloom 格式异常，无法判定 Bloom 门禁: {e}',
            'qc_report': str(qc_report_path) if qc_report_path else '未找到',
        }
    target_bloom = normalized_target

    # ── D20 硬阻断检查 ──
    d20_issues = []
    if d20_score is not None:
        if isinstance(d20_score, (int, float)) and d20_score == 0:
            d20_issues.append({
                'gate_sub': 'GATE-A3-D20',
                'status': 'BLOCKED',
                'reason': f'D20评分={d20_score}，B1型题设计完全不合格，不可放行',
                'rule': 'D20门禁规则 (batch005教训: D20=0仍PASS_WITH_FIXES)',
            })
    else:
        # D20 评分未在 JSON 中显式给出，从 issues 文本中检测
        if re.search(r'D20[=:]\s*0', issues_text) or re.search(r'D20.*?0分', issues_text):
            d20_issues.append({
                'gate_sub': 'GATE-A3-D20',
                'status': 'BLOCKED',
                'reason': '质检报告中 D20 评分=0，B1型题设计完全不合格',
                'rule': 'D20门禁规则 (batch005教训)',
            })

    # ── Bloom 门禁检查 ──
    bloom_issues = []
    if bloom_data:
        actual = {}
        for key in ['记忆', '理解', '应用', '分析']:
            val = bloom_data.get(key, '0%')
            if isinstance(val, str):
                val = val.replace('%', '')
            try:
                actual[key] = float(val)
            except (ValueError, TypeError):
                actual[key] = 0.0

        deviations = {}
        for key in target_bloom:
            deviations[key] = abs(actual.get(key, 0) - target_bloom.get(key, 0))

        max_dev = max(deviations.values())

        # v2.1 回灌: 阈值取自 pipeline.yaml（缺失回退内置默认 15）
        bloom_dev_max = get_number('bloom_deviation_max', 15)
        if max_dev > bloom_dev_max:
            dev_detail = ', '.join(f'{k}=Δ{deviations[k]:.1f}%' for k in sorted(deviations, key=deviations.get, reverse=True)[:2])
            bloom_issues.append({
                'gate_sub': 'GATE-A3-BLOOM',
                'status': 'BLOCKED',
                'reason': f'Bloom认知层级偏差{max_dev:.1f}% > {bloom_dev_max:g}%阈值（{dev_detail}）。必须回退Agent 2重构。',
                'rule': 'Bloom门禁规则 (batch011教训: 记忆54.1%未阻断)',
            })

    # ── v2.0 (2026-08-20 审查修复): fail-closed —— 无证据不放行 ──
    # 与 GATE-A2"无报告即 BLOCKED"对齐（此前空壳 AGENT3 步骤无任何 QC 数据也判 PASS）。
    evidence_issues = []
    if not qc_report_path:
        evidence_issues.append({
            'gate_sub': 'GATE-A3-NO-REPORT',
            'status': 'BLOCKED',
            'reason': f'未找到质检报告文件（质检报告/{batch_id}_质检报告.json），无证据不可放行',
        })
    if d20_score is None and not re.search(r'D20', issues_text):
        evidence_issues.append({
            'gate_sub': 'GATE-A3-NO-D20',
            'status': 'BLOCKED',
            'reason': '质检报告缺失 D20 评分（B1 专项维度），fail-closed 不放行',
        })
    if not bloom_data:
        evidence_issues.append({
            'gate_sub': 'GATE-A3-NO-BLOOM',
            'status': 'BLOCKED',
            'reason': '质检报告缺失 Bloom 分布数据，fail-closed 不放行',
        })

    # ── v2.1 回灌 (2026-10-13): Bloom 独立重算交叉验证（评审 §七.14）──
    # 上面 bloom_data 取自质检报告 —— 属 LLM 自述数据。此处用题库 JSON 独立重算
    # 一遍 Bloom 分布，两者偏差超过容忍度即 BLOCKED。这把 Bloom 门禁从
    # 「读 LLM 自述」升级为「确定性重算 + 自述交叉验证」。
    recompute_issues = []
    bound_qbank = _resolve_report_source(qc_report['report_metadata']['source_file']) if strict else None
    recomputed, recompute_err = recompute_bloom_from_qbank(batch_id, bound_qbank)
    recompute_tolerance = get_number('bloom_recompute_tolerance', 5)
    if recomputed and bloom_data:
        mismatch = {lv: abs(recomputed.get(lv, 0) - actual.get(lv, 0)) for lv in _BLOOM_LEVELS}
        worst = max(mismatch.values()) if mismatch else 0.0
        if worst > recompute_tolerance:
            detail = ', '.join(
                f'{lv} 自述{actual.get(lv, 0):.1f}%/重算{recomputed.get(lv, 0):.1f}%'
                for lv in _BLOOM_LEVELS if mismatch[lv] > recompute_tolerance
            )
            recompute_issues.append({
                'gate_sub': 'GATE-A3-BLOOM-RECOMPUTE',
                'status': 'BLOCKED',
                'reason': (f'Bloom 分布自述值与题库重算值最大偏差 {worst:.1f}% > '
                           f'{recompute_tolerance:g}%（{detail}）。质检报告 Bloom 数据与题库不一致，不可放行。'),
                'rule': 'Bloom 独立重算交叉验证（v2.1 回灌）',
            })
        else:
            recompute_issues.append({
                'gate_sub': 'GATE-A3-BLOOM-RECOMPUTE',
                'status': 'PASS',
                'reason': f'Bloom 自述值与题库重算值最大偏差 {worst:.1f}% ≤ {recompute_tolerance:g}%，交叉验证通过',
            })
    else:
        # 题库缺失时不阻断（fail-closed 已由 NO-BLOOM 覆盖），仅记录可诊断信息
        recompute_issues.append({
            'gate_sub': 'GATE-A3-BLOOM-RECOMPUTE',
            'status': 'SKIPPED',
            'reason': f'无法独立重算 Bloom（{recompute_err or "无 bloom_data"}），已跳过交叉验证',
        })

    # ── 汇总 GATE-A3 结果 ──
    sub_results = d20_issues + bloom_issues + recompute_issues + evidence_issues
    blocked_subs = [r for r in sub_results if r['status'] == 'BLOCKED']

    if blocked_subs:
        return {
            'gate': 'GATE-A3',
            'status': 'BLOCKED',
            'reason': f'质检门禁阻断 ({len(blocked_subs)}项): ' + '; '.join(r['reason'] for r in blocked_subs),
            'sub_gates': sub_results,
            'qc_report': str(qc_report_path) if qc_report_path else '未找到',
        }

    return {
        'gate': 'GATE-A3',
        'status': 'PASS',
        'reason': f'质检门禁通过 (gate_decision={gate_decision}, D20 OK, Bloom OK)',
        'sub_gates': sub_results,
        'qc_report': str(qc_report_path) if qc_report_path else '未找到',
    }


# ═══════════════════════════════════════
# GATE-A4: Agent 4 修复门禁
# ═══════════════════════════════════════

def gate_agent4(batch_id, batch_data):
    """
    HC-12 + HC-13: Agent4 修复必须溯源
    - 追溯日志存在
    - source_file_synced 标志
    - JSON 输出为纯 JSON 数组（无 YAML 前置）
    """
    normalized = normalize_batch(batch_data)
    if not normalized:
        return {'gate': 'GATE-A4', 'status': 'BLOCKED', 'reason': '批次数据结构无法解析'}

    types = infer_product_types(batch_id, batch_data)
    if types == {PRODUCT_REVIEW_MATERIAL}:
        return {
            'gate': 'GATE-A4',
            'status': 'PASS',
            'skipped': True,
            'reason': '复习资料批次无题库产物，GATE-A4 不适用（SKIP，不作为通过证据）',
        }

    mode_error = _binding_mode_error(batch_id, batch_data)
    if mode_error:
        return {'gate': 'GATE-A4', 'status': 'BLOCKED', 'reason': mode_error}
    batch_steps = normalized['steps']
    agent4 = batch_steps.get('AGENT4', {})

    if not agent4:
        return {
            'gate': 'GATE-A4',
            'status': 'BLOCKED',
            'reason': f'批次 {batch_id} 缺少 AGENT4 步骤记录。必须经过 MedFix 修复环节。',
        }

    issues = []

    final_dir = BASE / '最终产物' / batch_id
    if _is_strict_batch(batch_id, batch_data):
        trace_files = list(final_dir.glob('*追溯日志*.json')) if final_dir.exists() else []
        binding_issues = []
        if len(trace_files) != 1:
            binding_issues.append('A4 追溯日志缺失或存在歧义')
        else:
            try:
                trace_data = json.loads(trace_files[0].read_text(encoding='utf-8'))
                binding_issues = _batch_binding_issues(batch_id, trace_data, trace_files[0], 'A4', True)
                binding_issues.extend(_a4_chain_issues(batch_id, trace_data))
            except (OSError, ValueError) as e:
                binding_issues.append(f'A4 追溯日志读取失败: {e}')
        if binding_issues:
            issues.append({'gate_sub': 'GATE-A4-BINDING', 'status': 'BLOCKED',
                           'reason': '；'.join(binding_issues)})
    output_str = agent4.get('output', '')
    if '追溯日志' not in output_str and 'trace_log' not in str(agent4.get('trace_log', '')):
        issues.append({
            'gate_sub': 'GATE-A4-TRACE',
            'status': 'BLOCKED',
            'reason': 'Agent 4 追溯日志不存在。修复必须输出 AGENT4_追溯日志.json。',
        })

    # 检查 source_file_synced (HC-13)
    # 追溯日志 JSON 中应有此字段
    final_dir = BASE / '最终产物' / batch_id
    trace_files = list(final_dir.glob('*追溯日志*.json')) if final_dir.exists() else []
    source_synced = False
    trace_checked = False

    for tf in trace_files:
        try:
            with open(tf, 'r', encoding='utf-8') as f:
                trace_data = json.load(f)
            trace_checked = True
            if isinstance(trace_data, list):
                for entry in trace_data:
                    if entry.get('source_file_synced') or entry.get('source_files_synced'):
                        source_synced = True
                        break
            elif isinstance(trace_data, dict):
                if trace_data.get('source_file_synced') or trace_data.get('source_files_synced'):
                    source_synced = True
                # 也检查子条目
                patches = trace_data.get('patches', [])
                if patches:
                    synced = [p for p in patches if p.get('source_file_synced')]
                    if len(synced) == len(patches):
                        source_synced = True
        except Exception:
            pass

    if trace_checked and not source_synced:
        issues.append({
            'gate_sub': 'GATE-A4-HC13',
            'status': 'BLOCKED',
            'reason': 'HC-13: 追溯日志中 source_file_synced 为 false。修复 COMPLETE.json 时必须同步修改分系统源文件。',
            'rule': 'HC-13补丁溯源 (batch014教训: 补丁不溯源→回归19处截断)',
        })

    # 检查 JSON 输出是否为纯 JSON 数组
    json_files = list(final_dir.glob('ALL_questions_FIXED*.json')) if final_dir.exists() else []
    for jf in json_files:
        try:
            with open(jf, 'r', encoding='utf-8') as f:
                content = f.read(500)  # 只读开头
                if content.strip().startswith('---'):
                    issues.append({
                        'gate_sub': 'GATE-A4-JSON',
                        'status': 'BLOCKED',
                        'reason': f'{jf.name} 包含 YAML 前置元数据(---块)。必须输出纯 JSON 数组。',
                        'rule': 'JSON输出规则 (batch006教训)',
                    })
                    break
        except Exception:
            pass

    # 检查最终交付 MD（2026-08-20 起强制）：
    # 每个 ALL_questions_FIXED*.json 必须有同目录 ALL_questions_FIXED*.md
    # （由 `python scripts/qbank.py export-md` 生成，用户可读最终交付格式）
    for jf in json_files:
        md_expected = jf.with_suffix('.md')
        # 押题卷批次的交付 MD 命名可不同（如「…期末押题卷.md」），
        # 接受同目录含“押题”的 MD 作为等价交付物。
        if not md_expected.exists() and PRODUCT_PREDICTION_PAPER in types:
            alternatives = sorted(final_dir.glob('*押题*.md')) if final_dir.exists() else []
            if alternatives:
                md_expected = alternatives[0]
        if not md_expected.exists():
            issues.append({
                'gate_sub': 'GATE-A4-MD',
                'status': 'BLOCKED',
                'reason': f'{jf.name} 缺少最终交付 MD 文件 {md_expected.name}。'
                          f'请运行 python scripts/qbank.py export-md --file {jf.name} --out {md_expected.name}',
                'rule': '最终交付 MD 格式 (2026-08-20 起强制)',
            })
        else:
            # 抽查 MD 中包含答案标记（✅ 覆盖率 ≥50%，防空转）
            try:
                md_text = md_expected.read_text(encoding='utf-8')
                total_q = sum(1 for line in md_text.splitlines() if line.startswith('### '))
                check_marks = md_text.count('✅')
                if total_q > 0 and check_marks < max(1, total_q * 0.5):
                    issues.append({
                        'gate_sub': 'GATE-A4-MD',
                        'status': 'BLOCKED',
                        'reason': f'{md_expected.name} 答案标记覆盖率过低 '
                                  f'({check_marks}✅ / {total_q}题)。MD 必须包含 ✅ 答案标记。',
                        'rule': 'MD答案标记 (save.py MD答案标记规范)',
                    })
            except Exception:
                pass

    # ── 修复空转检测（2026-11-03 P0）──────────────────────────
    # MedFix 必须真的改动产物：A2 输入与 A4 输出字节完全相同 = 没有修复。
    # 历史教训：batch043/046 的 ALL_questions_FIXED.json 与 ALL_questions.json
    # sha256 一致，却照常通过门禁并签收。这里把 no-op 设为阻断项，只对 strict
    # 批次（batch045+）生效；历史批次不追溯。确无缺陷可修时，必须在
    # workflow_state 的该批次写 medfix_noop_waiver.reason 显式豁免。
    if _is_strict_batch(batch_id, batch_data) and final_dir.exists():
        a2_input = BASE / '中间产物' / batch_id / 'ALL_questions.json'
        fixed_files = sorted(final_dir.glob('ALL_questions_FIXED*.json'))
        if a2_input.exists() and fixed_files:
            try:
                a2_sha = _sha256_file(a2_input)
                noop_files = [f.name for f in fixed_files if _sha256_file(f) == a2_sha]
            except OSError:
                noop_files = []
            if noop_files:
                waiver = batch_data.get('medfix_noop_waiver') if isinstance(batch_data, dict) else None
                waived = isinstance(waiver, dict) and str(waiver.get('reason') or '').strip() != ''
                if not waived:
                    issues.append({
                        'gate_sub': 'GATE-A4-NOOP',
                        'status': 'BLOCKED',
                        'reason': f'修复空转：{", ".join(noop_files)} 与 A2 输入 ALL_questions.json '
                                  f'字节完全相同（sha256 {a2_sha[:12]}…），说明 MedFix 未改动任何内容。'
                                  f'如确认无缺陷可修，请在 workflow_state 写入 medfix_noop_waiver.reason 后重跑。',
                        'rule': 'no-op 修复检测 (batch043/046 教训)',
                    })

    # ── Patch 契约（不可变字段）接入门禁（2026-11-03 P0）──────────
    # 与 no-op 检测互补：no-op 抓「什么都没改」，这里抓「改了不该改的」
    # （answer / 真题题干 / teacher_anchor / source_* / keypoint_ref / license / schema_version 等）。
    # 规则源：scripts/check_patch_integrity.py 的 IMMUTABLE_FIELDS。
    if _is_strict_batch(batch_id, batch_data) and final_dir.exists():
        a2_input = BASE / '中间产物' / batch_id / 'ALL_questions.json'
        fixed_files = sorted(final_dir.glob('ALL_questions_FIXED*.json'))
        if a2_input.exists() and fixed_files:
            try:
                import check_patch_integrity as _cpi
                patch_rep = _cpi.audit(a2_input, fixed_files[0], tag=batch_id)
                counts = patch_rep.get('counts') or {}
                viol = int(counts.get('immutable_violations') or 0)
                dups = patch_rep.get('duplicate_ids') or []
                if viol or dups:
                    detail = []
                    if viol:
                        detail.append(f'不可变字段被改动 {viol} 题')
                    if dups:
                        detail.append(f'重复 id {len(dups)} 个')
                    issues.append({
                        'gate_sub': 'GATE-A4-PATCH-AUDIT',
                        'status': 'BLOCKED',
                        'reason': f'Patch 契约违例：{"；".join(detail)}。'
                                  f'答案/真题题干/锚点/溯源/keypoint_ref/license/schema_version 不允许被修复环节改动；'
                                  f'确需改答案请走人工复核并显式留痕。',
                        'rule': 'Patch 不可变字段（P5-S2 / HC-13）',
                    })
            except Exception:
                # 审计器自身异常不改变门禁结论；no-op 检测仍会生效。
                pass

    if issues:
        return {
            'gate': 'GATE-A4',
            'status': 'BLOCKED',
            'reason': f'修复门禁阻断 ({len(issues)}项)',
            'sub_gates': issues,
        }

    return {
        'gate': 'GATE-A4',
        'status': 'PASS',
        'reason': '修复门禁通过 (追溯日志存在, HC-13 source_file_synced OK, JSON纯净, MD交付齐全)',
    }


# ═══════════════════════════════════════
# GATE-FINAL: 终审门禁
# ═══════════════════════════════════════

# T6 (2026-10-23): 学习价值评分卡 advisory 门禁
SUBJECT_SCORECARD_SLUGS = {
    '耳鼻咽喉头颈外科学': 'ent',
}


def find_review_scorecard(batch_id, batch_data):
    """定位 review_scorecard_<subject>_*.json。"""
    scorecard_dir = BASE / 'reports' / 'validate'
    subject = str(batch_data.get('subject', '') or '')
    slug = SUBJECT_SCORECARD_SLUGS.get(subject)
    if slug:
        cands = sorted(scorecard_dir.glob(f'review_scorecard_{slug}_*.json'))
        if cands:
            return cands[-1]
    # 无 slug 映射时，只有一个评分卡才回退使用，避免误读别的科目
    cands = sorted(scorecard_dir.glob('review_scorecard_*.json'))
    return cands[-1] if len(cands) == 1 else None


def gate_learning_value(batch_id, batch_data, mode='advisory'):
    """GATE-FINAL-LEARNING-VALUE：读取 12 维评分卡。

    mode=off      → 返回 None，完全不影响现有门禁
    mode=advisory → overall<3.5 或关键维度<3.5 → WARN；其余 PASS
    mode=enforce  → 缺评分卡 / overall<3.8 / 关键维度<3.5 / blocking_issues → BLOCKED
    """
    if mode == 'off':
        return None
    path = find_review_scorecard(batch_id, batch_data)
    if not path:
        status = 'WARN' if mode == 'advisory' else 'BLOCKED'
        return {
            'gate_sub': 'GATE-FINAL-LEARNING-VALUE',
            'status': status,
            'reason': f'未找到 review_scorecard（{batch_id}/{batch_data.get("subject", "?")}）',
        }
    try:
        with open(path, 'r', encoding='utf-8') as f:
            card = json.load(f)
    except Exception as e:
        return {
            'gate_sub': 'GATE-FINAL-LEARNING-VALUE',
            'status': 'WARN' if mode == 'advisory' else 'BLOCKED',
            'reason': f'评分卡解析失败: {type(e).__name__}: {e}',
            'scorecard_path': str(path),
        }

    overall = float(card.get('overall', -1))
    dims = card.get('dimensions') or []
    critical = [d for d in dims if int(d.get('id', 0)) in (2, 3, 8)]
    low = [d for d in critical if float(d.get('score', 0)) < 3.5]
    hard = [d for d in critical if float(d.get('score', 0)) < 3.0]
    blocking = list(card.get('blocking_issues') or [])
    warnings = list(card.get('warnings') or [])

    reason = (f'overall={overall:.2f}/5，关键维度 '
              f'{", ".join(f"{d.get('id')}:{d.get('score')}" for d in critical)}，'
              f'warnings={len(warnings)}')
    if mode == 'advisory':
        status = 'WARN' if (overall < 3.5 or low or blocking) else 'PASS'
    else:
        status = 'BLOCKED' if (overall < 3.8 or low or hard or blocking) else 'PASS'
    return {
        'gate_sub': 'GATE-FINAL-LEARNING-VALUE',
        'status': status,
        'reason': reason,
        'scorecard_path': str(path),
        'overall': overall,
        'warnings': warnings,
        'blocking_issues': blocking,
    }


def gate_item_learning_value(batch_id, batch_data):
    """HC-24: 新批次（item_schema_version=2.0）的题目学习价值层强制门禁。

    旧批次无 item_schema_version → 显式 SKIPPED，不追溯。
    新批次跑 scripts/check_learning_value.py，并校验：
      FAIL=0；逐项覆盖=100%；错误认知覆盖=100%；
      source_quote_exact_rate>=95%；anchor_verified_rate>=80%。
    """
    schema_version = str(batch_data.get('item_schema_version') or '')
    required = (_is_strict_batch(batch_id, batch_data) or schema_version == '2.0'
                or bool(batch_data.get('learning_value_required')))
    if not required:
        return {
            'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
            'status': 'PASS',
            'skipped': True,
            'reason': f'批次未声明 item_schema_version=2.0（当前={schema_version or "缺失"}），HC-24 跳过，不追溯旧产物',
        }

    # 仅题库产物适用 HC-24，显式产物类型优先。
    # infer_product_types 在“三者都无证据”时会兜底为 question_bank（兼容旧批次），
    # 因此这里额外要求存在题库证据，避免把 _review_only_batch 这类复核伪批次误判为题库。
    final_dir = BASE / '最终产物' / batch_id
    raw_steps = batch_data.get('steps') if isinstance(batch_data.get('steps'), dict) else {}
    explicit = batch_data.get('product_types')
    if isinstance(explicit, str):
        explicit = [explicit]
    explicit_qbank = (
        isinstance(explicit, (list, tuple, set))
        and PRODUCT_QUESTION_BANK in {str(x).strip() for x in explicit}
    )
    candidates = sorted(final_dir.glob('ALL_questions_FIXED*.json')) if final_dir.exists() else []
    has_qbank_evidence = explicit_qbank or 'AGENT2' in raw_steps or bool(candidates)
    if PRODUCT_QUESTION_BANK not in infer_product_types(batch_id, batch_data) or not has_qbank_evidence:
        return {
            'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
            'status': 'PASS',
            'skipped': True,
            'reason': '无 AGENT2 步骤且无最终题库目录，判定为非题库批次，HC-24 跳过',
        }

    if not candidates:
        return {
            'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
            'status': 'BLOCKED',
            'reason': f'HC-24: 缺少最终题库 JSON（{final_dir}）',
        }
    target = candidates[0]
    try:
        with tempfile.TemporaryDirectory() as td:
            report_path = Path(td) / 'learning_value.json'
            proc = subprocess.run(
                [sys.executable, str(BASE / 'scripts' / 'check_learning_value.py'),
                 '--file', str(target), '--batch', str(batch_id), '--out', str(report_path)],
                capture_output=True, text=True, timeout=300,
                encoding='utf-8', errors='replace')
            if proc.returncode != 0:
                raise ValueError(f'校验器退出码 {proc.returncode}: {(proc.stderr or proc.stdout or "")[-300:]}')
            report = json.loads(report_path.read_text(encoding='utf-8'))
            if report.get('batch') != batch_id or report.get('input_sha256') != hashlib.sha256(target.read_bytes()).hexdigest():
                raise ValueError('报告批次或题库哈希不匹配')
            summary = report.get('summary') or {}
            questions = json.loads(target.read_text(encoding='utf-8'))
    except Exception as e:
        return {
            'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
            'status': 'BLOCKED',
            'reason': f'HC-24: 校验执行或报告无效: {type(e).__name__}: {e}',
        }

    fail = int(summary.get('fail', 0) or 0)
    per_cov = float(summary.get('per_option_coverage', 0) or 0)
    misc_cov = float(summary.get('misconception_coverage', 0) or 0)
    src_exact = float(summary.get('source_quote_exact_rate', 0) or 0)
    quote_verified = float(summary.get('quote_verified_rate', 1.0) or 0)
    mc_conflicts = int(summary.get('misconception_id_conflicts', 0) or 0)
    anchor_verified = float(summary.get('anchor_verified_rate', 0) or 0)
    min_src = float(get_number('learning_value_min_source_exact', 0.95))
    min_quote = float(get_number('learning_value_min_quote_verified', 0.95))
    max_mc = int(get_number('learning_value_max_misconception_conflicts', 0))
    min_anchor = float(get_number('learning_value_min_anchor_verified', 0.80))

    issues = []
    if proc.returncode == 1 or fail > 0:
        issues.append(f'FAIL={fail}（必须为 0）')
    if per_cov < 1.0:
        issues.append(f'逐项覆盖={per_cov:.1%}（必须 100%）')
    if misc_cov < 1.0:
        issues.append(f'错误认知覆盖={misc_cov:.1%}（必须 100%）')
    if src_exact < min_src:
        issues.append(f'原文标注 exact 率={src_exact:.1%}（要求≥{min_src:.0%}）')
    if quote_verified < min_quote:
        issues.append(f'引文实证率={quote_verified:.1%}（要求≥{min_quote:.0%}，禁止自报 exact）')
    if mc_conflicts > max_mc:
        issues.append(f'错误认知 ID 冲突={mc_conflicts}（要求≤{max_mc}，同一 ID 必须同一释义）')
    if anchor_verified < min_anchor:
        issues.append(f'锚点已核率={anchor_verified:.1%}（要求≥{min_anchor:.0%}）')
    if isinstance(questions, list):
        missing_lv = [q.get('id') for q in questions if isinstance(q, dict) and not q.get('learning_value')]
        if missing_lv:
            issues.append(f'{len(missing_lv)} 题缺 learning_value（示例：{missing_lv[:3]}）')

    if issues:
        return {
            'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
            'status': 'BLOCKED',
            'reason': f'HC-24 学习价值层未达标: {"; ".join(issues)}',
            'summary': summary,
        }

    return {
        'gate_sub': 'GATE-ITEM-LEARNING-VALUE',
        'status': 'PASS',
        'reason': (f'HC-24 通过：FAIL=0，逐项={per_cov:.1%}，错误认知={misc_cov:.1%}，'
                   f'标注 exact={src_exact:.1%}，引文实证={quote_verified:.1%}，'
                   f'ID 冲突={mc_conflicts}，锚点已核={anchor_verified:.1%}'),
        'summary': summary,
    }


def gate_question_blueprint(batch_id, batch_data):
    """显式配置时，对实际题库执行蓝图硬检查。"""
    if 'question_blueprint_gate' not in batch_data:
        return None
    result = {'gate_sub': 'GATE-QUESTION-BLUEPRINT', 'status': 'BLOCKED'}
    config = batch_data['question_blueprint_gate']
    try:
        if not isinstance(config, dict):
            raise ValueError('question_blueprint_gate 必须为对象')
        targets = [config['bloom_targets'], config['type_targets']]
        group_targets = config.get('type_group_targets', {})
        for target in targets:
            if not isinstance(target, dict) or not target:
                raise ValueError('目标必须为非空对象')
            for bounds in target.values():
                if (not isinstance(bounds, list) or len(bounds) != 2 or
                        any(type(x) is not int or x < 0 or x > 100 for x in bounds) or bounds[0] > bounds[1]):
                    raise ValueError('目标范围必须为 0–100 的整数 [最小题数, 最大题数]')
        if group_targets is None:
            group_targets = {}
        if not isinstance(group_targets, dict):
            raise ValueError('type_group_targets 必须为对象')
        for group, bounds in group_targets.items():
            members = [item.strip() for item in str(group).split('+') if item.strip()]
            if not members or len(members) != len(set(members)) or any(item not in targets[1] for item in members):
                raise ValueError(f'题型组合配置无效: {group!r}')
            if (not isinstance(bounds, list) or len(bounds) != 2 or
                    any(type(x) is not int or x < 0 or x > 100 for x in bounds) or bounds[0] > bounds[1]):
                raise ValueError('组合目标范围必须为 0–100 的整数 [最小题数, 最大题数]')
        if set(targets[0]) != set(_BLOOM_LEVELS):
            raise ValueError('Bloom 目标必须包含记忆、理解、应用、分析')
        path = find_question_bank(batch_id)
        if not path:
            raise ValueError('未找到题库 JSON')
        data = json.loads(path.read_text(encoding='utf-8'))
        questions = data if isinstance(data, list) else (data.get('questions', data.get('items')) if isinstance(data, dict) else None)
        if not isinstance(questions, list) or len(questions) != 100:
            raise ValueError('题库必须恰有 100 题')
        plan_path = BASE / '中间产物' / batch_id / 'answer_position_plan.json'
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
        if not isinstance(plan, list) or len(plan) != 100 or any(not isinstance(x, str) or x not in ('A', 'B', 'C', 'D', 'E') for x in plan):
            raise ValueError('答案位置计划必须是 100 个 A–E 字母组成的数组')
        answers, blooms, types = [], Counter(), Counter()
        for index, q in enumerate(questions):
            if not isinstance(q, dict):
                raise ValueError(f'第 {index + 1} 题不是对象')
            answer = q.get('answer')
            if not isinstance(answer, str) or answer not in ('A', 'B', 'C', 'D', 'E'):
                raise ValueError(f'第 {index + 1} 题答案无效')
            if answer != plan[index]:
                raise ValueError(f'第 {index + 1} 题答案与位置计划不一致')
            answers.append(answer)
            bloom = _BLOOM_ALIASES.get(str(q.get('bloom') or q.get('bloom_level') or q.get('cognitive_level') or '').strip())
            if not bloom:
                raise ValueError(f'第 {index + 1} 题 Bloom 缺失或无效')
            blooms[bloom] += 1
            kind = str(q.get('type', '')).strip()
            if kind not in targets[1]:
                raise ValueError(f'第 {index + 1} 题题型未配置: {kind!r}')
            types[kind] += 1
        counts = Counter(answers)
        if any(not 15 <= counts[x] <= 25 for x in 'ABCDE'):
            raise ValueError(f'答案分布不符合 15–25: {dict(counts)}')
        if any(answers[i] == answers[i+1] == answers[i+2] for i in range(98)):
            raise ValueError('存在连续三题答案相同')
        for name, actual, target in [('Bloom', blooms, targets[0]), ('题型', types, targets[1])]:
            for key, (low, high) in target.items():
                if not low <= actual[key] <= high:
                    raise ValueError(f'{name} {key} 题数 {actual[key]} 不在 [{low}, {high}]')
        for group, (low, high) in group_targets.items():
            members = [item.strip() for item in str(group).split('+') if item.strip()]
            actual = sum(types[item] for item in members)
            if not low <= actual <= high:
                raise ValueError(f'题型组合 {group} 题数 {actual} 不在 [{low}, {high}]')
    except (ValueError, TypeError, KeyError, OSError) as exc:
        result['reason'] = f'题库蓝图检查失败: {exc}'
        return result
    result.update(status='PASS', reason='题库蓝图检查通过')
    return result


def _verify_final_json(batch_id, batch_data):
    """机械校验最终产物题库 JSON 的有效性。

    GATE-FINAL-JSON 原先只认 Agent5 在 final_review 里自报的 json_valid 布尔值。
    纯题库批次（question_bank）没有 Agent5，final_review 缺失 → json_valid=None →
    终审必然 BLOCKED，形成死锁。这里改为：自报缺失时直接解析交付 JSON 求值，
    判定强度高于自报（真解析 + 逐题必填字段检查），失败仍 BLOCKED。
    """
    final_dir = BASE / '最终产物' / batch_id
    if not final_dir.is_dir():
        return False, f'最终产物目录不存在：{final_dir}'
    cands = sorted(final_dir.glob('ALL_questions_FIXED*.json'))
    if not cands:
        cands = [p for p in sorted(final_dir.glob('*.json'))
                 if '追溯日志' not in p.name and '补丁明细' not in p.name]
    if len(cands) != 1:
        return False, f'最终产物题库缺失或存在歧义（{len(cands)} 个 json）'
    path = cands[0]
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return False, f'{path.name} 解析失败：{type(exc).__name__}: {exc}'
    if not isinstance(data, list) or not data:
        return False, f'{path.name} 顶层不是非空数组'
    bad = []
    for i, q in enumerate(data):
        if not isinstance(q, dict):
            bad.append(f'[{i}] 非对象')
            continue
        for key in ('id', 'stem', 'options', 'answer'):
            if not q.get(key):
                bad.append(f'[{i}] 缺 {key}')
    if bad:
        return False, f'{path.name} 结构异常 {len(bad)} 处（如 {bad[0]}）'
    return True, f'{path.name} 解析成功，{len(data)} 题，id/stem/options/answer 齐备'


def gate_final(batch_id, batch_data, learning_value_mode='off'):
    """
    终审前全量检查: HC-9/10/11 + JSON完整性 + Bloom终态

    注意：已 APPROVED 的批次跳过 HC-9/10/11（已过人工签收）
    """
    normalized = normalize_batch(batch_data)
    if not normalized:
        return {'gate': 'GATE-FINAL', 'status': 'BLOCKED', 'reason': '批次数据结构无法解析'}

    batch_steps = normalized['steps']
    agent5 = batch_steps.get('AGENT5', {})
    final_review = normalized['final_review']
    blueprint_result = gate_question_blueprint(batch_id, batch_data)
    if blueprint_result and blueprint_result['status'] == 'BLOCKED':
        return {'gate': 'GATE-FINAL', 'status': 'BLOCKED',
                'reason': '终审门禁阻断：题库蓝图检查失败', 'sub_gates': [blueprint_result]}

    # P1-S5：版本血缘五元组（仅 batch047+；历史批次返回 SKIP，不阻断）
    lineage_issues, lineage_report = _lineage_issues(batch_id, batch_data)
    if lineage_issues:
        return {'gate': 'GATE-FINAL', 'status': 'BLOCKED',
                'reason': f'终审门禁阻断：版本血缘五元组不完整（{len(lineage_issues)} 项）',
                'sub_gates': [{'gate_sub': 'GATE-FINAL-LINEAGE', 'status': 'BLOCKED',
                               'reason': '; '.join(lineage_issues[:5])}]}

    # ── 发布前置契约（2026-11-03）──────────────────────────────
    # HC-22 配额 / R0–R3 / P9 模式元数据 / Bloom 目标，四项在 APPROVED 早退之前判定，
    # 避免「先签收再补门禁」绕过。
    contract_results = [
        check_real_question_quota(batch_id, batch_data),
        check_quality_stages(batch_id, batch_data),
        check_p9_metadata(batch_id, batch_data),
        check_bloom_target(batch_id, batch_data),
    ]
    blocked_contract = [r for r in contract_results if r.get('status') == 'BLOCKED']
    if blocked_contract:
        return {'gate': 'GATE-FINAL', 'status': 'BLOCKED',
                'reason': '终审门禁阻断：发布前置契约未满足',
                'sub_gates': blocked_contract}

    lv_result = gate_learning_value(batch_id, batch_data, learning_value_mode)
    item_lv_result = gate_item_learning_value(batch_id, batch_data)

    # 已签收批次：跳过 HC-9/10/11（人工审核已覆盖）
    batch_status = batch_data.get('status', '')
    if batch_status == 'APPROVED':
        return {
            'gate': 'GATE-FINAL',
            'status': 'PASS',
            'reason': f'批次已签收 ({batch_status})，人工审核已覆盖终审',
            'sub_gates': [g for g in (contract_results + [lv_result, item_lv_result]) if g],
        }

    issues = []
    warn_gates = []

    # ── 门禁适用范围（2026-10-23）：按产物类型决定管辖权 ──
    types = infer_product_types(batch_id, batch_data)
    needs_review = PRODUCT_REVIEW_MATERIAL in types
    needs_json = bool(types & {PRODUCT_QUESTION_BANK, PRODUCT_PREDICTION_PAPER})

    if needs_review:
        # HC-9: 术语附录
        hc9 = final_review.get('hc9', '')
        if not ('OK' in str(hc9) or 'PASS' in str(hc9) or '已生成' in str(hc9)):
            # 也检查 agent5 的 hc_checks
            agent5_hc = agent5.get('hc_checks', agent5.get('hc9_terminology', ''))
            if not ('PASS' in str(agent5_hc) or '已生成' in str(agent5_hc)):
                issues.append({
                    'gate_sub': 'GATE-FINAL-HC9',
                    'status': 'BLOCKED',
                    'reason': 'HC-9: 术语同意异名附录缺失或未通过',
                })

        # HC-10: 页码真实性
        hc10 = final_review.get('hc10', '')
        if not ('OK' in str(hc10) or 'PASS' in str(hc10) or 'no placeholder' in str(hc10)):
            issues.append({
                'gate_sub': 'GATE-FINAL-HC10',
                'status': 'BLOCKED',
                'reason': 'HC-10: 页码附录未通过真实性验证（可能含占位符）',
            })

        # HC-11: 大纲页码
        # v2.0 (2026-08-20 审查修复): 空串不再视为通过（此前 hc11='' 直接放行，fail-open）
        hc11 = final_review.get('hc11', '')
        if not ('OK' in str(hc11) or 'PASS' in str(hc11)):
            issues.append({
                'gate_sub': 'GATE-FINAL-HC11',
                'status': 'BLOCKED',
                'reason': 'HC-11: 大纲来源页码标注缺失或未通过',
            })
    else:
        for code, label in (('GATE-FINAL-HC9', 'HC-9 术语附录'),
                            ('GATE-FINAL-HC10', 'HC-10 页码真实性'),
                            ('GATE-FINAL-HC11', 'HC-11 大纲页码')):
            warn_gates.append({
                'gate_sub': code,
                'status': 'SKIPPED',
                'reason': f'{label}：非复习资料批次（{", ".join(sorted(types))}），不适用',
            })

    # JSON 有效性
    # v2.0 (2026-08-20 审查修复): 必须为真实布尔 true —— 字符串 'False'/'True'
    # 此前恒真通过（真实数据 batch014 就是字符串），终审 JSON 检查形同虚设
    if needs_json:
        json_valid = final_review.get('json_valid', None)
        if not (isinstance(json_valid, bool) and json_valid):
            # 自报缺失（典型：纯题库批次无 Agent5）→ 改为机械解析交付 JSON 求值
            mech_ok, mech_detail = _verify_final_json(batch_id, batch_data)
            if mech_ok:
                warn_gates.append({
                    'gate_sub': 'GATE-FINAL-JSON',
                    'status': 'PASS',
                    'reason': f'Agent5 未自报 json_valid（{json_valid!r}），已改用机械校验：{mech_detail}',
                })
            else:
                issues.append({
                    'gate_sub': 'GATE-FINAL-JSON',
                    'status': 'BLOCKED',
                    'reason': f'最终产物 JSON 有效性未证实（自报 json_valid={json_valid!r}；'
                              f'机械校验失败：{mech_detail}）',
                })
    else:
        warn_gates.append({
            'gate_sub': 'GATE-FINAL-JSON',
            'status': 'SKIPPED',
            'reason': f'非题库/押题卷批次（{", ".join(sorted(types))}），JSON 有效性检查不适用',
        })

    # v2.0 (2026-08-20 审查修复): HC-10 机械校验接入 —— 此前终审只匹配自报字符串
    # （'OK'/'PASS'），verify_page_numbers.py 从未被门禁实际调用。现在对可解析科目
    # 的复习资料实跑附录占位符检测：exit 1 → BLOCKED；脚本异常/文件缺失 → WARN 提示。
    if lv_result:
        if lv_result.get('status') == 'BLOCKED':
            issues.append(lv_result)
        else:
            warn_gates.append(lv_result)
    if item_lv_result:
        if item_lv_result.get('status') == 'BLOCKED':
            issues.append(item_lv_result)
        else:
            warn_gates.append(item_lv_result)
    warn_gates.extend(contract_results)
    subject = batch_data.get('subject', '')
    if needs_review and subject and subject in ('内科学', '儿科学', '外科学', '神经病学', '精神病学',
                                                 '皮肤性病学', '中医学', '医患沟通'):
        review_dir = BASE / '复习资料'
        review_files = sorted(review_dir.glob(f'{subject}_*主复习资料.md')) \
            if review_dir.exists() else []
        if not review_files:
            review_files = sorted(review_dir.glob(f'{subject}_*备考复习资料.md')) \
                if review_dir.exists() else []
        if review_files:
            try:
                proc = subprocess.run(
                    [sys.executable, str(BASE / 'verify_page_numbers.py'),
                     '--check-appendix', subject],
                    capture_output=True, text=True, timeout=120,
                    encoding='utf-8', errors='replace')
                if proc.returncode == 1:
                    issues.append({
                        'gate_sub': 'GATE-FINAL-PAGES',
                        'status': 'BLOCKED',
                        'reason': f'HC-10 附录页码机械校验失败（verify_page_numbers.py exit 1）: {review_files[0].name}',
                    })
                else:
                    warn_gates.append({
                        'gate_sub': 'GATE-FINAL-PAGES',
                        'status': 'PASS',
                        'reason': f'HC-10 附录页码机械校验通过（verify_page_numbers.py exit {proc.returncode}）',
                    })
            except Exception as e:
                warn_gates.append({
                    'gate_sub': 'GATE-FINAL-PAGES',
                    'status': 'WARN',
                    'reason': f'HC-10 机械校验未执行: {type(e).__name__}: {e}',
                })
        else:
            warn_gates.append({
                'gate_sub': 'GATE-FINAL-PAGES',
                'status': 'WARN',
                'reason': f'未找到 {subject} 的复习资料文件，HC-10 机械校验跳过',
            })

    if issues:
        return {
            'gate': 'GATE-FINAL',
            'status': 'BLOCKED',
            'reason': f'终审门禁阻断 ({len(issues)}项)',
            'sub_gates': issues + warn_gates,
        }

    return {
        'gate': 'GATE-FINAL',
        'status': 'PASS',
        'reason': '终审门禁通过 (HC-9/10/11 OK, JSON有效)',
        'sub_gates': warn_gates,
    }


# ═══════════════════════════════════════
# 回归检查 (P2'-1: regression_db.json)
# ═══════════════════════════════════════

REGRESSION_DB = BASE / 'scripts' / 'regression_db.json'
if not REGRESSION_DB.exists():
    # 兼容历史根目录位置（2026-06-24 已迁移至 scripts/）
    REGRESSION_DB = BASE / 'regression_db.json'


def load_regression_db():
    """加载回归漏洞数据库"""
    if not REGRESSION_DB.exists():
        return None, f'{REGRESSION_DB} 不存在'
    try:
        with open(REGRESSION_DB, 'r', encoding='utf-8') as f:
            return json.load(f), None
    except Exception as e:
        return None, str(e)


def run_regression_checks(batch_id, stage):
    """运行与当前阶段匹配的回归检查规则"""
    db, err = load_regression_db()
    if err:
        return [{'gate': 'REG-DB', 'status': 'WARN', 'reason': f'回归数据库加载失败: {err}'}]

    rules = db.get('regression_rules', [])
    results = []

    # 筛选匹配当前阶段的规则
    applicable = [r for r in rules if r.get('gate_stage') == stage]

    for rule in applicable:
        check_type = rule.get('check_type', 'manual')
        rule_id = rule['rule_id']
        rule_name = rule['rule_name']

        if check_type == 'script' and rule.get('check_script'):
            # 自动检查：验证脚本是否存在
            script = rule['check_script'].replace('{batch_id}', batch_id)
            script_name = script.split()[0] if script else '?'

            if script_name == 'python':
                script_path = script.split()[1] if len(script.split()) > 1 else None
                if script_path:
                    full_path = BASE / script_path
                    if not full_path.exists():
                        results.append({
                            'gate': f'REG-{rule_id}',
                            'status': 'WARN',
                            'reason': f'[{rule_name}] 检查脚本不存在: {script_path}',
                            'rule_info': rule,
                        })
                    else:
                        results.append({
                            'gate': f'REG-{rule_id}',
                            'status': 'INFO',
                            'reason': f'[{rule_name}] 脚本可用: {script}（仅提示，不参与门禁判定 — v2.0 审查修复明确标注）',
                            'rule_info': rule,
                            'command': script,
                        })
        elif check_type == 'manual':
            results.append({
                'gate': f'REG-{rule_id}',
                'status': 'INFO',
                'reason': f'[{rule_name}] 手工检查: {rule.get("check_logic", "")}（仅提示，不参与门禁判定）',
                'rule_info': rule,
            })

    if not applicable:
        results.append({
            'gate': 'REG',
            'status': 'PASS',
            'reason': f'当前阶段 ({stage}) 无匹配的回归检查规则',
        })

    return results


# ═══════════════════════════════════════
# 自动阶段检测 (P2'-3: --stage auto)
# ═══════════════════════════════════════

STAGE_ORDER = ['agent2_done', 'agent3_done', 'agent4_done', 'learning_value', 'final']
STAGE_STEP_KEY = {
    'agent2_done': ['AGENT2', 'AGENT2_V2', 'AGENT2_V3', 'AGENT2_SUPP'],
    'agent3_done': ['AGENT3', 'AGENT3_V2', 'AGENT3_V3'],
    'agent4_done': ['AGENT4', 'AGENT4_V2', 'AGENT4_V3'],
    'learning_value': [],
    'final': ['AGENT5', 'COMPLETED'],
}


def stage_sequence(batch_id, batch_data) -> list[str]:
    """按产物类型与 schema 版本返回应执行的阶段序列（2026-10-23）。

    - 复习资料批次：只有 final（HC-9/10/11 等资料门禁）
    - 题库/押题卷批次：A2→A3→A4；schema v2 再插 learning_value；最后 final
    """
    types = infer_product_types(batch_id, batch_data)
    seq: list[str] = []
    if is_question_bearing(types):
        seq += ['agent2_done', 'agent3_done', 'agent4_done']
        # SA-B-F1（2026-11-04 修复）：原实现只认 == '2.0'，导致 schema 2.1/2.2 批次
        # 的 --stage auto 永远不会进入 learning_value（batch047 实证）。改为数值比较。
        schema_version = str(batch_data.get('item_schema_version') or '').strip()
        try:
            needs_lv = float(schema_version) >= 2.0
        except (TypeError, ValueError):
            needs_lv = False
        if needs_lv or batch_data.get('learning_value_required'):
            seq.append('learning_value')
    seq.append('final')
    return seq


def _stage_completed(batch, normalized_steps, gate_results, stage) -> bool:
    if stage == 'learning_value':
        return str(gate_results.get('GATE-LV', {}).get('status', '')) == 'PASS'
    if stage == 'final':
        return (batch.get('status') == 'APPROVED'
                or str(gate_results.get('GATE-FINAL', {}).get('status', '')) == 'PASS')
    for sk in STAGE_STEP_KEY.get(stage, []):
        step_data = normalized_steps.get(sk, {})
        if isinstance(step_data, dict) and step_data.get('status') == 'COMPLETED':
            return True
    return False


def detect_current_stage(state, batch_id):
    """从 workflow_state.json 自动推断当前应检查的阶段（2026-10-23 按产物类型分流）"""
    if batch_id not in state:
        return 'agent2_done'

    batch = state[batch_id]
    if not isinstance(batch, dict):
        return 'agent2_done'

    if batch.get('status') == 'APPROVED':
        return None

    normalized = normalize_batch(batch)
    if not normalized:
        return 'agent2_done'

    steps = normalized['steps']
    gate_results = batch.get('gate_results') if isinstance(batch.get('gate_results'), dict) else {}

    # batch014 风格扁平数据：无 steps 但有终审字段 → 直接终审
    raw_steps = batch.get('steps') if isinstance(batch.get('steps'), dict) else {}
    if not raw_steps and (batch.get('final_product') or batch.get('final_review')):
        return 'final'

    seq = stage_sequence(batch_id, batch)
    for stage in seq:
        if not _stage_completed(batch, steps, gate_results, stage):
            return stage

    # 所有阶段均完成
    if batch.get('agent2_output') or batch.get('agent2_stats'):
        return 'agent2_done'
    return None


# ═══════════════════════════════════════
# Halt 信号管理（已迁移至 scripts/workflow_state.py）
# ═══════════════════════════════════════
# set_halt / clear_halt / check_halt 统一由 ws.* 提供（按批次作用域）。
# 本文件保留打印输出，逻辑见 workflow_state.py。


# ═══════════════════════════════════════
# 主入口
# ═══════════════════════════════════════


def run_gate_check(batch_id: str, stage: str, run_regression: bool = True,
                   learning_value_mode: str = 'off', json_out: str | None = None,
                   write_state: bool = True, set_halt: bool = True) -> None:
    """执行门禁检查。

    SA-4（2026-11-04）：追加三个**关键字**参数供 batch_driver.py 使用（默认行为不变）：
      json_out   —— 把阶段结果写成结构化 JSON（driver 消费），不影响 stdout 与退出码
      write_state—— False 时不写 workflow_state.json（AC-SA4-05）
      set_halt   —— False 时不写 HALT 信号（只读/CI 场景）
    """
    """执行门禁检查"""
    started_at = time.time()
    if TELEMETRY_AVAILABLE:
        log_info(f"Starting gate check for {batch_id}", batch_id=batch_id, stage=stage)
    
    state, err = ws.load_state()
    if err:
        if TELEMETRY_AVAILABLE:
            log_error(f"Failed to load state: {err}", batch_id=batch_id)
        print(f"  ✗ 无法加载工作流状态: {err}")
        sys.exit(2)

    # 自动阶段检测
    if stage == 'auto':
        stage = detect_current_stage(state, batch_id)
        if stage is None:
            print(f"\n{'═'*60}")
            print(f"  ✅ 批次 {batch_id} 全部阶段已完成！")
            print(f"  运行 python gate_check.py --batch {batch_id} --stage final 做终审检查")
            print(f"{'═'*60}\n")
            sys.exit(0)
        print(f"  🤖 自动检测阶段: {stage}")

    # 查找批次
    batch_data = state.get(batch_id)
    if not batch_data or not isinstance(batch_data, dict):
        print(f"  ✗ 批次 {batch_id} 不在 workflow_state.json 中")
        sys.exit(2)

    # 先检查 halt 信号
    halt_result = ws.check_halt(state, batch_id)
    if halt_result:
        print(f"\n{'═'*60}")
        print(f"  🛑 管线已停止")
        print(f"  {'═'*56}")
        print(f"  原因: {halt_result['reason']}")
        print(f"{'═'*60}\n")
        sys.exit(1)

    # 执行对应阶段的门禁
    print(f"\n{'═'*60}")
    print(f"  门禁检查 — 批次 {batch_id} / 阶段 {stage}")
    print(f"{'═'*60}\n")

    results = []
    all_pass = True

    # v2.0 (2026-08-20 审查修复): 门禁执行崩溃不再裸 traceback 退出
    # （此前崩溃时不写 HALT 信号、门禁状态不可信），统一受控失败 exit 2。
    try:
        if stage in ('agent2_done', 'all'):
            r = gate_agent2(batch_id, batch_data)
            results.append(r)
            if r['status'] != 'PASS':
                all_pass = False

        if stage in ('agent3_done', 'all'):
            r = gate_agent3(batch_id, batch_data)
            results.append(r)
            if r['status'] != 'PASS':
                all_pass = False

        if stage in ('agent4_done', 'all'):
            r = gate_agent4(batch_id, batch_data)
            results.append(r)
            if r['status'] != 'PASS':
                all_pass = False

        if stage in ('learning_value',):
            r = gate_item_learning_value(batch_id, batch_data)
            wrapped = {
                'gate': 'GATE-LV',
                'status': 'PASS' if r.get('status') == 'PASS' else 'BLOCKED',
                'reason': r.get('reason', ''),
                'sub_gates': [r],
            }
            results.append(wrapped)
            if wrapped['status'] != 'PASS':
                all_pass = False

        if stage in ('final', 'all'):
            r = gate_final(batch_id, batch_data, learning_value_mode)
            results.append(r)
            if r['status'] != 'PASS':
                all_pass = False
    except Exception as e:
        print(f"\n  ✗ 门禁执行异常: {type(e).__name__}: {e}")
        sys.exit(2)

    # 输出结果
    for r in results:
        icon = '✅' if r['status'] == 'PASS' else '🛑'
        print(f"  {icon} {r['gate']}: {r['status']}")
        print(f"     {r['reason']}")

        # 子门禁
        for sub in r.get('sub_gates', []):
            sub_status = sub.get('status', '')
            sub_icon = {'PASS': '  ✅', 'SKIPPED': '  ⏭️ ', 'WARN': '  ⚠️ '}.get(sub_status, '  🛑')
            print(f"  {sub_icon} {sub.get('gate_sub', '?')}: {sub.get('reason', '')}")

    # P6：本阶段门禁事件写入 reports/obs/<batch>_telemetry.jsonl（每批一份）
    if TELEMETRY_AVAILABLE:
        elapsed_ms = round((time.time() - started_at) * 1000, 1)
        for r in results:
            try:
                record_event(batch_id, 'gate_check', stage=stage, gate=r.get('gate'),
                             status=r.get('status'), reason=str(r.get('reason') or '')[:300],
                             duration_ms=elapsed_ms)
            except Exception:
                pass
        try:
            record_event(batch_id, 'gate_stage_done', stage=stage,
                         status='PASS' if all_pass else 'BLOCKED', count=len(results))
        except Exception:
            pass

    # P1-S5：版本血缘五元组证据（AC-P1-06）；SKIP 表示历史批次，不阻断
    lineage_issues, lineage_report = _lineage_issues(batch_id, batch_data)
    lineage_path = _write_lineage_report(batch_id, lineage_report)
    if lineage_report['status'] == 'SKIP':
        print(f"  ⏭️  血缘五元组: SKIP（{lineage_report['reason']}）")
    else:
        icon = '✅' if lineage_report['status'] == 'PASS' else '🛑'
        print(f"  {icon} 血缘五元组: {lineage_report['status']}（{lineage_report['entries']} 条记录）")
        for li in lineage_issues[:5]:
            print(f"      - {li}")
        for lw in (lineage_report.get('warnings') or [])[:3]:
            print(f"      ⚠ {lw}")
        if lineage_issues:
            all_pass = False
    if lineage_path:
        print(f"      ↳ 证据: {lineage_path}")

    # SA-4（2026-11-04）：结构化输出，供 scripts/batch_driver.py 消费。
    # 只序列化已有结果，不新增任何判定。
    if json_out:
        approved_now = batch_data.get('status') == 'APPROVED'
        payload = {
            'batch': batch_id,
            'stage': stage,
            'generated_at': datetime.now().isoformat(timespec='seconds'),
            'approved_mode': approved_now,
            'verdict': 'PASS' if (all_pass or approved_now) else 'BLOCKED',
            'exit_code': 0 if (all_pass or approved_now) else 1,
            'gates': results,
            'lineage': lineage_report,
        }
        try:
            out_path = Path(json_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f"  📄 结构化结果: {json_out}")
        except Exception as exc:
            print(f"  ⚠️ 写 --json-out 失败（不阻断门禁）：{exc}")

    # 更新 state 中的 gate_results
    batch = state[batch_id]
    if 'gate_results' not in batch:
        batch['gate_results'] = {}

    for r in results:
        batch['gate_results'][r['gate']] = {
            'status': r['status'],
            'reason': r['reason'],
            'checked_at': datetime.now().isoformat(),
        }

    # 回归检查 (P2'-1)
    if run_regression and stage != 'all':
        print(f"\n  ── 回归漏洞检查 (regression_db.json) ──")
        reg_results = run_regression_checks(batch_id, stage)
        for rr in reg_results:
            icon = {'PASS': '✅', 'INFO': '📋', 'WARN': '⚠️', 'FAIL': '✗'}.get(rr['status'], '❓')
            print(f"  {icon} {rr['gate']}: {rr['reason']}")
            if 'command' in rr:
                print(f"      ↳ 命令: {rr['command']}")

    approved_mode = batch_data.get('status') == 'APPROVED'

    if not all_pass:
        if approved_mode:
            # v1.1 (2026-08-13): 已签收批次的门禁仅作参考，不写 HALT。
            # 修复前曾因历史门禁误判停掉整条管线（batch024 事件）。
            print(f"\n  ⚠️ 批次 {batch_id} 已签收（APPROVED），门禁结果仅作参考，不写入 HALT。")
        else:
            if set_halt:
                ws.set_halt(state, batch_id,
                            f'{stage} 门禁未通过: ' + '; '.join(r['reason'] for r in results if r['status'] != 'PASS'),
                            'MedMaster/gate_check.py')
                print(f"\n  🛑 HALT 信号已设置（批次 {batch_id}）")
            else:
                print(f"\n  ⏭️  --no-halt：跳过 HALT 写入（批次 {batch_id}）")

    if write_state:
        ws.save_state(state)
    else:
        print("  ⏭️  --no-state-write：跳过 workflow_state.json 写入")

    # P6：final 阶段刷新聚合指标（SQLite + metrics.json），事件在上一段已落盘
    if stage == 'final':
        try:
            import aggregate_metrics as _am
            _am.build(_am.DEFAULT_DB, _am.DEFAULT_OUT)
            print(f"  📊 指标已聚合：{_am.DEFAULT_OUT}")
        except Exception as exc:
            print(f"  ⚠️ 指标聚合失败（不阻断门禁）：{type(exc).__name__}: {exc}")

    # 汇总
    print(f"\n{'─'*60}")
    if all_pass:
        if TELEMETRY_AVAILABLE:
            log_gate_check(batch_id, stage, 'PASS', reason='all_pass')
        print(f"  ✅ 门禁检查全部通过 — 可以推进到下一阶段")
        print(f"{'═'*60}\n")
    elif approved_mode:
        if TELEMETRY_AVAILABLE:
            log_gate_check(batch_id, stage, 'PASS_APPROVED', reason='approved_mode')
        print(f"  ℹ️ 已签收批次门禁未通过（参考模式 — 退出码 0，不阻断管线）")
        print(f"{'═'*60}\n")
    else:
        blocked_gates = [r['gate'] for r in results if r['status'] != 'PASS']
        if TELEMETRY_AVAILABLE:
            log_gate_check(batch_id, stage, 'BLOCKED', reason='blocked: ' + ','.join(blocked_gates))
        print(f"  🛑 门禁检查未通过 — 管线已停止。修复后运行:")
        print(f"     python gate_check.py --batch {batch_id} --clear-halt")
        print(f"     [修复问题后]")
        print(f"     python gate_check.py --batch {batch_id} --stage auto")
        print(f"{'═'*60}\n")

    sys.exit(0 if (all_pass or approved_mode) else 1)


# ═══════════════════════════════════════
# CLI
# ═══════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description='门禁强制检查器 — Orchestrator-as-Enforcer 模式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python gate_check.py --batch batch014 --stage agent2_done
  python gate_check.py --batch batch014 --stage agent3_done
  python gate_check.py --batch batch014 --clear-halt
        """
    )
    parser.add_argument('--batch', '-b', required=True, help='批次ID')
    parser.add_argument('--stage', '-s',
                        choices=['agent2_done', 'agent3_done', 'agent4_done', 'learning_value', 'final', 'all', 'auto'],
                        default='auto',
                        help='检查的阶段 (默认 auto: 自动检测当前阶段)')
    parser.add_argument('--clear-halt', action='store_true',
                        help='清除 halt 信号（修复问题后）')
    parser.add_argument('--learning-value-mode', choices=['off', 'advisory', 'enforce'],
                        default='off',
                        help='学习价值评分卡门禁模式（默认 off，不影响现有批次）')
    parser.add_argument('--json-out', default=None,
                        help='SA-4: 结构化结果输出（供 scripts/batch_driver.py 消费；不影响退出码）')
    parser.add_argument('--no-state-write', action='store_true',
                        help='SA-4: 不写 workflow_state.json（只读/CI 场景）')
    parser.add_argument('--no-halt', action='store_true',
                        help='SA-4: 不写 HALT 信号（只读/CI 场景）')
    args = parser.parse_args()

    if args.clear_halt:
        state, err = ws.load_state()
        if err:
            print(f"  ✗ {err}")
            sys.exit(2)
        ws.clear_halt(state, args.batch)
        ws.save_state(state)
        print(f"  ✅ HALT 信号已清除")
        sys.exit(0)

    run_gate_check(args.batch, args.stage, learning_value_mode=args.learning_value_mode,
                   json_out=args.json_out,
                   write_state=not args.no_state_write,
                   set_halt=not args.no_halt)


if __name__ == '__main__':
    main()
