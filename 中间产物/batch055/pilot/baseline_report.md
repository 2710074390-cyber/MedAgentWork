# MedAgentWork 试点基线冻结报告

> 批次：batch055 ｜ 范围：耳鼻咽喉头颈外科学教师重点版（batch040） ｜ 生成：2026-12-18T22:30:16
> 用途：T1 基线冻结；任何源文件变动都会导致 `pilot_baseline.py verify` FAIL。

## 1. 输入文件

| 输入 | 路径 | SHA256（前 16 位） | 字节 | 行数 | 关键计数 |
|---|---|---|---:|---:|---|
| review | `复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md` | `aced88208cd51747` | 551310 | 3940 | 118 卡 / 118 重点 / 140 自测 / 0 答案行 |
| questions | `中间产物/batch055/ALL_questions.json` | `f39f4af309b3d515` | 1986038 | - | 300 题 / 300 有引用 / 0 含补充引用 |
| keypoints | `输入素材/大四上/外科学/外科学（二）_教师重点_锚定清单_20261218.md` | `32cedad7bad6c928` | 8449 | 155 | 0 条 / 连续=True |
| blueprint | `中间产物/batch055/出题蓝图_batch055.md` | `11aea5ce44c46c27` | 6845 | 75 | 300 题配额 / 12 模块 |
| learning_value | `reports/learning_value_batch055.json` | `84c6eeda8c69c4aa` | 259770 | - | 6 题 / kc_id 0 题 / exact 0 |
| pilot | `中间产物/batch055/pilot/kc_registry.json` | `d0a20b950a0ceb65` | 77220 | - | 7 题人工试点 |

## 2. 汇总

| 指标 | 数值 |
|---|---:|
| 复习资料卡片 | 118 |
| 教师重点条数 | 118 |
| 主动回忆题 | 140 |
| 附录答案行 | 0 |
| 题库题量 | 300 |
| 含补充引用题 | 0 |
| 锚定清单条目 | 0 |
| 出题蓝图配额 | 300 |
| 题目 v2 数据 | 6 |
| 人工试点样本 | 7 |

## 3. 复现

```bash
python scripts/pilot_baseline.py verify \
  --manifest "中间产物/batch040/pilot/baseline_manifest.json"
```

> 说明：本报告只记录结构计数与哈希，不评价内容质量；12 维评分见 `review_scorecard`。
