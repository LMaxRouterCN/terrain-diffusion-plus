# -*- coding: utf-8 -*-
# fix-verify-v35b.py: verify 修正 v2 + 三组诊断 (2026-12-18 轮333)
# 轮332 版死在自家断言 "verify has bare LF": verify 是 exec 通道时代落盘的 LF
# 文件, "全 CRLF" 预设错误. 教训: 替换锚不含换行符时直接在解码原文上替换,
# 行尾一个字节都不用动. 三修:
#   ① verify 第1节 read_text 的 universal newlines 把 FRN 的 CRLF 归一成 \n,
#      split("\r\n") 只得一行 -> 打印整个 FRN (300KB 输出两轮冲爆回执的根因).
#      改 read_bytes().decode("utf-8").
#   ② 探针 p2-sig41 过期: solveWaterLevels 续行实测 44 空格 (transport-test,
#      FRN L1030), p2 已按 44 交付. 探针改 44.
#   ③ 条件修 p3 brk8 行: 若为 exec 投递的双反斜杠转义损坏 (与 CRLF 断言行
#      同类), 原地修回单反斜杠; 已正确则不动.
# 幂等: 每锚 "坏+好恰好其一" 断言 + 已修放行 (同消息可能被完整重放, 见记忆144).
from pathlib import Path

T = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools")

# --- 诊断A: 四个脚本文件的行尾实况 ---
for name in ("v35p1.py", "v35p2.py", "v35p3.py", "verify-v35parts.py"):
    r = (T / name).read_bytes().decode("utf-8")
    print("endings %-18s lf=%d crlf=%d bare=%d" % (name, r.count("\n"), r.count("\r\n"), r.count("\n") - r.count("\r\n")))

# --- 诊断B: p2 签名续行 / p3 brk8 / p3 CRLF 断言行的实际形态 ---
p2raw = (T / "v35p2.py").read_bytes().decode("utf-8")
p3raw = (T / "v35p3.py").read_bytes().decode("utf-8")
for ln in p2raw.split("\n"):
    if "int[] order, int orderSize, boolean[] visible, float[] lake," in ln:
        print("p2 sig line lead=%d" % (len(ln) - len(ln.lstrip(" "))))
for ln in p3raw.split("\n"):
    if "unexpected layout after method close" in ln:
        print("p3 brk8: %r" % ln.strip()[:100])
for ln in p3raw.split("\n"):
    if "bare LF after patches" in ln:
        print("p3 crlf: %r" % ln.strip()[:100])

# --- 修 verify: 原文直替, 不碰行尾 ---
P = T / "verify-v35parts.py"
raw = P.read_bytes().decode("utf-8")
BAD1 = 'FluvialRiverNetwork.java").read_text(encoding="utf-8")'
GOOD1 = 'FluvialRiverNetwork.java").read_bytes().decode("utf-8")'
BAD2 = 'probe("p2-sig41", p2, " " * 41 + "int[] order, int orderSize, boolean[] visible, float[] lake,")'
GOOD2 = 'probe("p2-sig44", p2, " " * 44 + "int[] order, int orderSize, boolean[] visible, float[] lake,")'
assert raw.count(BAD1) + raw.count(GOOD1) == 1, "frn-read anchor: bad=%d good=%d" % (raw.count(BAD1), raw.count(GOOD1))
assert raw.count(BAD2) + raw.count(GOOD2) == 1, "sig-probe anchor: bad=%d good=%d" % (raw.count(BAD2), raw.count(GOOD2))
text = raw.replace(BAD1, GOOD1).replace(BAD2, GOOD2)
if text != raw:
    P.write_bytes(text.encode("utf-8"))
    back = P.read_bytes().decode("utf-8")
    assert GOOD1 in back and GOOD2 in back and BAD1 not in back and BAD2 not in back, "verify post-fix check failed"
    print("ok  verify fixed: frn-read -> read_bytes; probe sig41 -> sig44")
else:
    print("ok  verify already fixed")

# --- 修③ p3 brk8 (条件) ---
BRK_GOOD = 'assert t[k + 1:k + 5] == "\\r\\n\\r\\n", "FRN-8: unexpected layout after method close: %r" % t[k + 1:k + 9]'
BRK_BAD = 'assert t[k + 1:k + 5] == "\\\\r\\\\n\\\\r\\\\n", "FRN-8: unexpected layout after method close: %r" % t[k + 1:k + 9]'
if BRK_GOOD in p3raw:
    print("ok  p3 brk8 already correct")
elif BRK_BAD in p3raw:
    assert p3raw.count(BRK_BAD) == 1, "brk8 bad form not unique"
    (T / "v35p3.py").write_bytes(p3raw.replace(BRK_BAD, BRK_GOOD).encode("utf-8"))
    print("ok  p3 brk8 fixed (doubled -> single backslash)")
else:
    print("WARN  p3 brk8 neither form found - probe p3-brk8 will FAIL, manual read needed")
print("fix-verify-v35b done")