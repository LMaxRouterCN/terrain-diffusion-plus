# -*- coding: utf-8 -*-
"""fixp3-residue.py: p3 残留断言修正 (freeboardScope 计数 + angent -> 精确名)"""
from pathlib import Path
p = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\v35p3.py")
t = p.read_text(encoding="utf-8")
o1 = '    ("FRN", "freeboardScale", 4), ("FRN", "angent", 2),'
n1 = '    ("FRN", "freeboardScale", 5), ("FRN", "tangentSmooth", 0), ("FRN", "TangentSmooth", 0),'
o2 = '    ("HP", "angent", 2), ("HP", "reachSlopeBaselineM", 4),'
n2 = '    ("HP", "tangentSmoothFootprintWidths", 0), ("HP", "TangentSmoothFootprintWidths", 0),\n    ("HP", "reachSlopeBaselineM", 4),'
assert t.count(o1) == 1, "fix anchor 1 not unique: %d" % t.count(o1)
assert t.count(o2) == 1, "fix anchor 2 not unique: %d" % t.count(o2)
t = t.replace(o1, n1).replace(o2, n2)
with open(p, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(t)
print("ok  p3 residue checks fixed: freeboardScale 4->5, angent -> precise name checks")