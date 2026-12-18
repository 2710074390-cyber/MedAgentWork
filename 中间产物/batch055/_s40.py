S=open("scripts/batch_driver.py",encoding="utf-8").read()
for k in ["def _review_profile","def _find_keypoints","def _find_review_md"]:
    i=S.find(k); print("="*20,k); print(S[i:i+1300])
