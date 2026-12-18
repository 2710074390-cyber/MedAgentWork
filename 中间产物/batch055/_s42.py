S=open("scripts/batch_driver.py",encoding="utf-8").read()
i=S.find("def _find_keypoints")
print(S[i:i+700])
