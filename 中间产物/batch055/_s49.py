S=open("scripts/quality_gate.py",encoding="utf-8").read()
i=S.find("def check_scorecard")
print(S[i:i+2600])
