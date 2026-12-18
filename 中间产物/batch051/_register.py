import json,sys,io,datetime,hashlib,os
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
ws=json.load(open("workflow_state.json",encoding="utf-8"))
q="最终产物/batch050/ALL_questions_FIXED.json"
sha=hashlib.sha256(open(q,"rb").read()).hexdigest()
kp="输入素材/大四上/传染病学/传染病学_教师重点_锚定清单_20261126.md"
ksha=hashlib.sha256(open(kp,"rb").read()).hexdigest()
ws["batch051"]={
 "batch_id":"batch051","subject":"传染病学","created":datetime.datetime.now().isoformat(),
 "status":"IN_PROGRESS","workflow":"Agent 5(MedReview)",
 "product_types":["review_material"],
 "review_profile":"release_teacher_keypoint_condensed",
 "review_standard":"TKC v1.0（教师重点浓缩版，教材浓缩型母本）",
 "p9_mode":"teacher_keypoint","target_count":0,
 "lineage":{"source_batch":"batch050",
   "review_upstream":{"question_bank":q,"question_bank_sha256":sha,
     "keypoints":kp,"keypoints_sha256":ksha,
     "teacher_keypoint_items":40}},
 "note":"传染病学 2026秋教师重点 40 条 → TKC 浓缩版复习资料；题库复用 batch050（250题），不重出题",
 "steps":{}}
json.dump(ws,open("workflow_state.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("registered batch051", sha[:12], ksha[:12])
