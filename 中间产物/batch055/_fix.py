import re
p='filter_ky.py'
s=open(p,encoding='utf-8').read()
s=s.replace('from scripts.validate.rules_numeric import check_r2_length_ratio, check_r13_length_ceiling','from scripts.validate.rules_numeric import check_r2_length_ratio')
s=s.replace('from scripts.validate.rules_structural import check_r10_clue_repetition, check_r11_convergence','from scripts.validate.rules_structural import check_r10_clue_repetition, check_r11_convergence, check_r13_length_ceiling')
open(p,'w',encoding='utf-8').write(s)
