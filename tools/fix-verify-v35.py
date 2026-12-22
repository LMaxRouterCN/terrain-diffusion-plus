# -*- coding: utf-8 -*-
# fix-verify-v35.py: 修正 verify-v35parts.py 两处 (2026-12-18 轮332)
# ① 第1节 read_text 的 universal newlines 把 CRLF 全归一成 \n, split("\r\n")
#    只得到一行, 打印出整个 FRN 文件 — 轮331 回执超长截断与轮330 GBK 崩溃的
#    共同根因 (\xb2 位于整文件 strip 后第 7843 位). 改 read_bytes().decode.
# ② 探针 p2-sig41 过期: solveWaterLevels 续行前导空格实测 44 (L1030, 4+40=44),
#    p2 已按 44 交付, 探针查 41 必 FAIL. 改 44.
# 幂等守卫: 已修过的文件直接放行 (轮331 实锤同消息被执行两次, 回执只含第二次).
from pathlib import Path

P = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\verify-v35parts.py")
raw = P.read_bytes().decode("utf-8")
assert raw.count("\n") == raw.count("\r\n"), "verify has bare LF - unexpected"
text = raw.replace("\r\n", "\n")

# 带文件名前缀唯一定位, 避开 section 0 对 parts 的合法 read_text
BAD1 = 'FluvialRiverNetwork.java").read_text(encoding="utf-8")'
GOOD1 = 'FluvialRiverNetwork.java").read_bytes().decode("utf-8")'
BAD2 = 'probe("p2-sig41", p2, " " * 41 + "int[] order, int orderSize, boolean[] visible, float[] lake,")'
GOOD2 = 'probe("p2-sig44", p2, " " * 44 + "int[] order, int orderSize, boolean[] visible, float[] lake,")'

fixed = []
if BAD1 in text:
    assert text.count(BAD1) == 1, "BAD1 not unique"
    text = text.replace(BAD1, GOOD1)
    fixed.append("read_bytes")
elif GOOD1 in text:
    fixed.append("read_bytes:already")
else:
    raise SystemExit("FATAL: verify frn-read anchor not found in either form")

if BAD2 in text:
    assert text.count(BAD2) == 1, "BAD2 not unique"
    text = text.replace(BAD2, GOOD2)
    fixed.append("sig44")
elif GOOD2 in text:
    fixed.append("sig44:already")
else:
    raise SystemExit("FATAL: probe anchor not found in either form")

if fixed and not all(f.endswith(":already") for f in fixed):
    P.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    back = P.read_bytes().decode("utf-8")
    assert GOOD1 in back and GOOD2 in back and BAD1 not in back and BAD2 not in back, "post-fix check failed"
    print("ok  fix-verify: %s" % ", ".join(fixed))
else:
    print("ok  fix-verify: nothing to do (%s)" % ", ".join(fixed))