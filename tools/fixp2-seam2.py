# -*- coding: utf-8 -*-
# fixp2-seam2.py: 修复 v35p2.py 的 FRN-6a/6b 断缝 (2026-12-18 轮331)
# 轮330 版 fixp2-seam.py 的 extract() 正则有 bug: 分组2 (.*?)\Z 把收尾三引号
# 一起吞进 new 文本 (回执 tail repr '...pixelSizeM) {\n"""' 为证), 断言在
# 写盘前正确拦截, v35p2.py 未被改动. 本版修正: (.*?)"""\Z 定界.
# 断缝根因(不变): 轮329 把 FRN-6 拆两个 append 块投递, 6a 新文本只到签名行 '{',
# 6b 旧锚(方法体前缀)从未被任何 patch 引入, 手术跑到 6b 必 ANCHOR FAIL (count=0).
# 修法: 6a 新文本末尾原样接上 6b 旧锚 (6a_new += 6b_old); 术后 java 与原
# FRN-6 单块设计完全一致, p3 术后断言 (reachSlope=5/stepDistanceM=3) 不变.
import sys
import re
from pathlib import Path

P = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\v35p2.py")
raw = P.read_bytes().decode("utf-8")
# create/append 通道写的文件应为全 CRLF; 出现裸 LF 说明通道行为有变, 立即报警
assert raw.count("\n") == raw.count("\r\n"), "v35p2.py has bare LF - transport changed"
text = raw.replace("\r\n", "\n")

def extract(desc):
    """按尾部标签定位 patch 调用, 返回 (old, new) 字符串字面量的值."""
    lab = text.find(', "%s' % desc)
    assert lab > 0, "label not found: %s" % desc
    start = text.rfind('patch("FRN", """', 0, lab)
    assert start >= 0, "patch start not found for %s" % desc
    # 分组2以收尾三引号定界, 不把 """ 吞进捕获组 (轮330 bug 的修正)
    m = re.match(r'patch\("FRN", """(.*?)""", """(.*?)"""\Z', text[start:lab], re.S)
    assert m, "parse failed for %s" % desc
    return m.group(1), m.group(2)

old6a, new6a = extract("FRN-6a")
old6b, new6b = extract("FRN-6b")

# 重跑守卫: 已修过的文件直接放行, 防止二次插入
if new6a.endswith(old6b):
    print("ok  seam already fixed - nothing to do")
    sys.exit(0)

# 断缝现状断言 (替换前拦截任何形状意外)
assert old6a.startswith("    private static float channelSlope("), "6a old head mismatch"
assert new6a.endswith("int width, float pixelSizeM) {\n"), "6a new tail: %r" % new6a[-60:]
assert "stepCap < 1" not in new6a, "6a new already has body - fixed before?"
assert old6b.startswith("        if (profile == null || idx < 0 || stepCap < 1)"), "6b old head mismatch"
assert old6b.endswith("        }\n"), "6b old tail: %r" % old6b[-20:]
assert new6b.startswith(old6b), "6b new must extend 6b old (prefix shape)"

# 接缝修复: 6a 新文本末尾原样补上 6b 旧锚 (javadoc 文本全文唯一, 钉住替换点)
assert text.count(new6a) == 1, "6a new text not unique"
text = text.replace(new6a, new6a + old6b)

# 修复后自检: 重新提取的 6a 新文本必须以 6b 旧锚收尾
_, new6a2 = extract("FRN-6a")
assert new6a2.endswith(old6b), "post-fix 6a new does not end with 6b old"

P.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("ok  fixp2-seam2: 6a new += 6b old (%d chars appended)" % len(old6b))
final = P.read_bytes().decode("utf-8")
print("v35p2.py now: %d chars, FRN patches=%d, PART2END=%s" % (
    len(final), final.count('patch("FRN"'), "PART 2 END" in final))
print("record: reachSlope=%d stepDistanceM=%d freeboardScale=%d channelSlope=%d" % (
    final.count("reachSlope"), final.count("stepDistanceM"),
    final.count("freeboardScale"), final.count("channelSlope")))