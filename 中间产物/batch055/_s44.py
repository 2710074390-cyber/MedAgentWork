S=open("scripts/batch_driver.py",encoding="utf-8").read()
i=S.find('argv = _py("scripts/check_keypoint_coverage.py"')
print(S[i-200:i+700])
