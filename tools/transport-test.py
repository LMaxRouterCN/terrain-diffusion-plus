# -*- coding: utf-8 -*-
# transport-test.py: 原生通道认证 + CRLF字面量裁决 + FRN锚点空格实测 (create段)
import sys

raw = open(__file__, "rb").read()
text = raw.decode("utf-8")
n_crlf = raw.count(b"\r\n")
n_lf = raw.count(b"\n")
print("bytes=%d crlf=%d bare_lf=%d python=%s" % (len(raw), n_crlf, n_lf - n_crlf, sys.version.split()[0]))

X41 = "                                           int[] order, int orderSize, boolean[] visible, float[] lake,"
LIT = """     * profile (P0) the reach-baseline slope is measured on;
     */
"""
TSP = "trailing spaces check:   "

for label, needle in [
    ("asterisk", "     * profile (P0) the reach-baseline slope is measured on;"),
    ("x41", X41),
    ("chinese", "行首空格+中文混合检查"),
    ("triplequote", '"""'),
    ("append-marker", "APPEND-TAIL-SEGMENT-OK"),
    ("trailing-spaces", TSP),
    ("backslash-path", "mcmod\\LMaxs"),
]:
    print("%s %s" % ("PASS" if needle in text else "FAIL", label))

print("literal-has-CR=%s" % ("\r" in LIT))

FRN = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java"
frn = open(FRN, encoding="utf-8").read()
for i, ln in enumerate(frn.replace("\r\n", "\n").split("\n"), 1):
    if "int[] order, int orderSize, boolean[] visible, float[] lake," in ln or "int[] channelCells, float[] radius, float[] boost," in ln:
        print("anchor L%d lead=%d tail=%d %s" % (i, len(ln) - len(ln.lstrip(" ")), len(ln) - len(ln.rstrip()), ln.strip()[:50]))
# --- create段结束 ---
# transport-test append段
TAIL = "APPEND-TAIL-SEGMENT-OK 中文尾段"
print("append-tail=%s" % ("PASS" if TAIL in text else "FAIL"))
print("self-check-complete")