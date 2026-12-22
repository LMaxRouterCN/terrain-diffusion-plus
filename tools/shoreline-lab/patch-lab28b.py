# -*- coding: utf-8 -*-
# lab28b 补丁: rs.index(main) 在 numpy 数组上 == 广播炸 -> enumerate 下标
p = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\shoreline-lab\lab28b-seamtracks.py"
s = open(p, encoding='utf-8').read()
a1 = """        main = min(rs, key=lambda r: min(abs(r[0]-srow), abs(r[-1]-srow), abs(r.mean()-srow)))
        mc = (main[0] + main[-1]) * 0.5
        mi = rs.index(main)"""
a2 = """        main = min(rs, key=lambda r: min(abs(r[0]-srow), abs(r[-1]-srow), abs(r.mean()-srow)))
        mc = (main[0] + main[-1]) * 0.5
        mi = next(i for i, r in enumerate(rs) if r is main)"""
assert a1 in s, 'anchor missing'
s = s.replace(a1, a2)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patch OK')