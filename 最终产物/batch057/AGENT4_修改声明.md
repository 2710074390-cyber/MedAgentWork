# batch057《康复医学》AGENT4 修改声明（HC-13 / HC-24 / HC-28）

- **批次**：batch057（题目前缀 `MC-KF-01`～`MC-KF-53` 概念标签，题号 `batch057-Q001`～`batch057-Q300`）
- **科目**：康复医学（第 7 版教材，黄晓琳、王宁华主编，人民卫生出版社，2024 年 8 月）
- **执行依据**：`质检报告/batch057/A3_质检报告.json`（`gate_decision = PASS_WITH_FIXES`）
- **修复产物**：`最终产物/batch057/ALL_questions_FIXED.json`（SHA256 `82be540f987d4871c78201b8ddb04a30c84bd35dc1033d3c72c4f06547557a82`）
- **人读导出**：`最终产物/batch057/ALL_questions_FIXED.md`（SHA256 `013a5ca4d04bf3de82892e19adfb57e6d5413e2d3b0982e44efbdb2e77fffc99`）
- **追溯日志**：`最终产物/batch057/AGENT4_追溯日志.json`

## 1. 输入绑定（HC-13 位置与哈希契约）

`AGENT4_追溯日志.json` 顶层 `report_metadata` 与溯源字段：

| 字段 | 值 |
|---|---|
| `batch_id` / `stage` | `batch057` / `A4` |
| `a2_input_file` | `中间产物/batch057/ALL_questions.json` |
| `a2_input_sha256` | `ea342620cc8373f492a7543b8df116a39d469df6655e14a007a72422b462dc04` |
| `a3_report_file` | `质检报告/batch057/A3_质检报告.json` |
| `source_file` | `最终产物/batch057/ALL_questions_FIXED.json` |
| `source_sha256` | `82be540f987d4871c78201b8ddb04a30c84bd35dc1033d3c72c4f06547557a82` |
| `source_file_synced` | `true`（顶层） |
| `noop` | `false` |

## 2. 补丁执行范围与明细

A3 报告给出 3 条结构化 `issues`、`fix_plan_for_agent4.expected_fields = ["stem", "learning_value", "explanation", "concepts"]`，`escalations = []`。MedFix 仅执行上述结构化指令，未自行扩大修改范围；每条补丁均记录 `matched_a3_issues` 与实测 `changed_fields`。

| A3 问题编号 | 类型 | 题数 | 实际修改字段（allowed only） | 修复内容 |
|---|---|---:|---|---|
| QC-01 | `D23_R4_NEGATION_BOLD` | 21 | `stem`、`learning_value`、`explanation` | 原创反选题题干设问处否定词加 `**` 加粗；同步保持 `negative_cues`、极性 `polarity="negative"`、答案键与解析表述一致。真题按 HC-4b 不改一字，未纳入修改 |
| QC-02 | `D24_CONCEPT_EVIDENCE_GENERIC` | 45 | `concepts` | 将通用连接句式替换为结合本题病例情境、教材页码与主/竞争概念具体差异的证据描述 |
| QC-03 | `D4_KEYTAKEAWAY_ACTIONABILITY` | 15 | `learning_value`、`explanation` | 针对含绝对化副词的陈述，在 `key_takeaway` 与整题解析中补足成立/不成立的条件边界，杜绝脱离条件机械记绝对句 |
| **合计** | 非 NOOP 修复题数 **81** | **81** | 仅白名单字段 | `must_escalate` 未执行补丁数：**0** |

## 3. 补丁完整性与不可变字段保护

`check_patch_integrity.py` 实测结果（`patch_integrity` 字段）：

- `result = PASS`
- `added = 0`、`removed = 0`、`unchanged = 219`、`changed = 81`（`items_patched = 81`）
- `immutable_violations = 0`：`id`/`question_id`、`answer`、`options`、`type`、`module`、`polarity`、`keypoint_ref`、`teacher_anchor`、`source_anchors`、`source_page`、`schema_version`、`license`、`kaoyan_origin`/`zhiyi_origin` 等全部零改动
- `option_padding_items = 0`、`option_padding_boilerplate = 0`：无纯追加凑长度补丁
- `undeclared_changes = 0`、`unclassified_fields = 0`

## 4. 修改后复检结果

- `python -m scripts.validate`（整库 FAIL 计数）：`fail = 0`（A2 与 FIXED 均以 `--batch batch057` 复检通过，`gate_audit --recheck` 实测 `rc=0`）
- 批次阻断规则 `rules_batch`：`violated_rules = []`（X7/X8/X9/X10/X11/X12 全过；题型 A1 110 / A2 70 / 判断 30 / X 90；多选 2/3/4 正确项均覆盖；判断 A 占比在 30%–70% 内；难度 L1/L2/L3/L4 = 30/90/120/60）
- `check_bank_conformance` 与 `shuffle_option_positions.py --check`：PASS
- 门禁 LV（`check_learning_value.py`）：PASS，`source_quote_exact_rate = 100%`、`anchor_verified_rate = 100%`、`misconception_id_conflicts = 0`（报告 `reports/validate/learning_value_batch057_final.json`）
- HC-22 真题双族：`real_question_cli check` PASS（`real_question_plan.json` 两族均为 `reduced / candidates_exhausted`，考研 4、执医 9、原创 287）
- 官方驱动门禁回执（`最终产物/batch057/_gate_ledger.json`）：
  - `a4`：回执 `seq=3` PASS（CHAIN-a2/a3 + 补丁完整性 + 题库一致性）
  - `lv`：回执 `seq=4` PASS
  - `a5`：回执 `seq=5`，复习资料补充配套题库题号索引后按规范重跑 `seq=7` PASS
  - `final`：回执 `seq=6`，随 `a5` 更新后按规范重跑 `seq=8` PASS（`GATE-REALQ`、`GATE-FINAL` 全过）

## 5. 发布与复核队列状态（HC-28）

- `review_queue.json` 由官方 `qbank.py export-md --review-queue-out` 生成（`generation_status=DONE`、`release_status=READY`；300 题均为 A 级证据、低风险、`publishable`，因此机器队列 `items` 为 0 条）。
- 按 HC-28（2026-11-03 修订），生成完成与 `READY` 不等于医学正确性背书；本批未自行置 `status=APPROVED`（留待用户签收），教师口径差异等非阻断人工知悉事项见同目录 `escalations_for_human.md`。
