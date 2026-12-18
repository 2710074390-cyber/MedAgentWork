# -*- coding: utf-8 -*-
"""登记 batch055（外科学（二）教师重点版：复习资料 + 300 题库）到 workflow_state.json。"""
import sys, datetime

sys.path.insert(0, r"C:\Users\38063\Desktop\MedAgentWork\scripts")
import workflow_state as ws

MODULES = [
    ("M01", "胸部外科疾病", 1, 12, 30),
    ("M02", "甲状腺、乳腺疾病", 13, 20, 20),
    ("M03", "腹外疝", 21, 25, 13),
    ("M04", "急性腹膜炎与腹腔脓肿", 26, 29, 10),
    ("M05", "胃十二指肠疾病", 30, 37, 20),
    ("M06", "小肠、阑尾、结直肠肛管疾病", 38, 50, 33),
    ("M07", "肝胆外科", 51, 62, 31),
    ("M08", "胰腺疾病", 63, 67, 13),
    ("M09", "周围血管疾病", 68, 74, 18),
    ("M10", "泌尿、男生殖系外科", 75, 89, 38),
    ("M11", "神经外科基础", 90, 93, 10),
    ("M12", "骨科", 94, 118, 64),
]

s, err = ws.load_state()
assert err is None, err
b, created = ws.ensure_batch(s, "batch055")
b.update({
    "batch_id": "batch055",
    "subject": "外科学",
    "chapter": "外科学（二）",
    "exam_type": "期末考试（26秋）",
    "created": datetime.datetime.now().isoformat(timespec="seconds"),
    "status": "IN_PROGRESS",
    "workflow": "Agent 2(MedGen)->Agent 3(MedQC)->Agent 4(MedFix)->Agent 5(MedReview)",
    "product_types": ["review_material", "question_bank"],
    "item_schema_version": "2.3",
    "evidence_binding_mode": "strict",
    "p9_mode": "teacher_keypoint",
    "target_count": 300,
    "type_distribution": {"A1": 100, "A2": 80, "B1": 40, "判断": 50, "X": 30},
    "target_bloom": {"记忆": 20, "理解": 20, "应用": 45, "分析": 15},
    "difficulty_target": {"L1": 10, "L2": 30, "L3": 40, "L4": 20},
    "exam_profile": {
        "source": "26秋《外科学二》期末复习提纲.doc（教师重点原文 20261218）",
        "卷面原文": "单选题60题60分；多选题5题10分；判断题10题10分；案例分析题（主观题）1题3小问共20分",
        "题量放大": "300 = 卷面 75 道客观题 × 4；折算 A1 100/A2 80/B1 40/判断 50/X 30",
        "模块分布推导": "12 个模块按锚定条数（共 118 条）等比分配 300 题（M01 30/M02 20/M03 13/M04 10/M05 20/M06 33/M07 31/M08 13/M09 18/M10 38/M11 10/M12 64）",
        "教材": "人民卫生出版社《外科学》第10版（2024，陈孝平/张英泽/兰平主编），本地 TXT 印刷页 = TXT页 − 39（verified）",
        "参考": "考试大纲 + 教师重点 118 条；案例分析方向 AOSC/输尿管结石/急性阑尾炎/肠梗阻/骨折/气胸",
    },
    "syllabus_scope": {
        "teacher_original": "输入素材/大四上/外科学/外科学（二）_教师重点_原文_20261218.txt",
        "anchor_list": "输入素材/大四上/外科学/外科学（二）_教师重点_锚定清单_20261218.md",
        "anchor_count": 118,
        "note": "教师原文 12 节 61 bullet 全部立条（拆分后 118 条）；卷首试卷组成与第十三节总复习提示 3 条属结构性/方法性内容，不立条并已写明理由。",
        "modules": [
            {
                "id": m, "name": name,
                "keypoints": [f"第{i}条" for i in range(a, c + 1)],
                "target": t,
            }
            for m, name, a, c, t in MODULES
        ],
    },
    "quota_plan": {
        "target_kaoyan": 75,
        "target_zhiyi": 0,
        "original": 225,
        "note": "用户 2026-12-18 裁定：考研真题 75/300 = 25%，落在 HC-22 合格带 15%–25% 的上限；执业医师族本批不落位（disabled），缺口全部原创补齐。",
    },
    "review_material_plan": {
        "style": "TKC v1.0 教师重点浓缩版",
        "target_pages": 200,
        "modules": 12,
        "delivery": "Obsidian产物/教师重点浓缩版/外科学（二）_教师重点浓缩版_主复习资料.md",
        "engineering_copy": "复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md",
    },
    "note": "batch055：外科学（二）26秋教师重点版；复习资料 TKC v1.0（约200面）+ 题库300题（考研75 / 原创225）；题型 A1 100/A2 80/B1 40/判断50/X 30；模块=教师原文12节按锚定条数等比分配；教材=外科学第10版。",
    "steps": {},
    "gate_results": {},
    "deliverables": {},
    "gates": {},
    "lineage": [],
})
s["active_batch"] = "batch055"
ws.save_state(s)
print("registered batch055; created =", created)
print("type_distribution =", b["type_distribution"])
print("modules =", len(b["syllabus_scope"]["modules"]), "targets sum =", sum(m["target"] for m in b["syllabus_scope"]["modules"]))