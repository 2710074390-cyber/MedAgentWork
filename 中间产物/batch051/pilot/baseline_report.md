# MedAgentWork 试点基线冻结报告

> 批次：batch051 ｜ 范围：耳鼻咽喉头颈外科学教师重点版（batch040） ｜ 生成：2026-11-26T16:51:15
> 用途：T1 基线冻结；任何源文件变动都会导致 `pilot_baseline.py verify` FAIL。

## 1. 输入文件

| 输入 | 路径 | SHA256（前 16 位） | 字节 | 行数 | 关键计数 |
|---|---|---|---:|---:|---|
| review | `最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md` | `1f7cc1a7bb714276` | 186058 | 1965 | 0 卡 / 40 重点 / 0 自测 / 0 答案行 |
| questions | `最终产物/batch050/ALL_questions_FIXED.json` | `98c5967672769fb3` | 1550007 | - | 250 题 / 250 有引用 / 0 含补充引用 |
| keypoints | `输入素材/大四上/传染病学/传染病学_教师重点_锚定清单_20261126.md` | `825a06b48ce39ae7` | 8648 | 51 | 0 条 / 连续=True |
| blueprint | `中间产物/batch051/出题蓝图_batch051.md` | `7c6f65aea4de7aab` | 5559 | 75 | 250 题配额 / 8 模块 |
| learning_value | `reports/validate/learning_value_batch050.json` | `344689d303f0468a` | 215073 | - | 6 题 / kc_id 0 题 / exact 0 |
| pilot | `中间产物/batch050/pilot/kc_registry.json` | `9c8f292e49c29bef` | 25278 | - | 7 题人工试点 |

## 2. 汇总

| 指标 | 数值 |
|---|---:|
| 复习资料卡片 | 0 |
| 教师重点条数 | 40 |
| 主动回忆题 | 0 |
| 附录答案行 | 0 |
| 题库题量 | 250 |
| 含补充引用题 | 0 |
| 锚定清单条目 | 0 |
| 出题蓝图配额 | 250 |
| 题目 v2 数据 | 6 |
| 人工试点样本 | 7 |

## 3. 复现

```bash
python scripts/pilot_baseline.py verify \
  --manifest "中间产物/batch040/pilot/baseline_manifest.json"
```

> 说明：本报告只记录结构计数与哈希，不评价内容质量；12 维评分见 `review_scorecard`。
