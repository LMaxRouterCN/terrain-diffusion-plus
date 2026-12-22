# -*- coding: utf-8 -*-
# lab28 补丁: 物理管/显示管元组补半径参数(build 拆三元组, 原二元组解包炸)
p = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\shoreline-lab\lab28-compose.py"
s = open(p, encoding='utf-8').read()
a1 = "A_phys = (line_A(chA), chA)\nB_phys = (line_B(chB), chB)"
a2 = "A_phys = (line_A(chA), chA, R_A)\nB_phys = (line_B(chB), chB, R_B)"
b1 = "A_disp = display_line(line_A, 80.0, 90.0, 280.0, 45.0, 296.0)\nB_disp = display_line(line_B, 100.0, 90.0, 330.0, 60.0, 340.0)"
b2 = "A_disp = display_line(line_A, 80.0, 90.0, 280.0, 45.0, 296.0) + (R_A,)\nB_disp = display_line(line_B, 100.0, 90.0, 330.0, 60.0, 340.0) + (R_B,)"
assert a1 in s and b1 in s, 'patch anchor missing'
s = s.replace(a1, a2).replace(b1, b2)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patch OK')