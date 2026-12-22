# -*- coding: utf-8 -*-
# fix-patch4-v33.py - 修复 insert-tangent-v33.py 的 patch 4 (dominantUpstream javadoc)。
# 首跑 FAIL 原因: 锚点假设 "Both" 在行首, 实际 FRN L1236 该词在行中
# ("* channel cell of every channel cell. Both the centre-line smoother...")。
# 修正: 锚点/替换串改为行中匹配 (去掉行首 "     * " 前缀),
# 并给替换文本补上第三消费者 (the tangent smoother) - 原文本只列了两个消费者。
# 工艺与 insert 脚本一致: 逐字节读写 utf-8, CRLF/LF 探测, 整块唯一性断言。

import sys

PATH = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\insert-tangent-v33.py"

with open(PATH, "rb") as f:
    raw = f.read()
text = raw.decode("utf-8")
nl = "\r\n" if "\r\n" in text else "\n"

# insert 脚本 patch 4 现状 (源码行, \\n = 字面量反斜杠n):
old = (
    '    text = patch(text, nl,\n'
    '        "     * Both the centre-line smoother and the tributary\\n"\n'
    '        "     * reshape pass walk trunk chains through it.",\n'
    '        "     * The centre-line smoother, the tributary\\n"\n'
    '        "     * reshape pass walk trunk chains through it.",\n'
    '        1, "FRN dominantUpstream javadoc")'
)
# 修正后: 锚点串从 "channel cell..." 开始 (行中匹配 FRN L1236),
# 替换串同步行中 + 第二行补 "and the tangent smoother" (第三消费者)。
new = (
    '    text = patch(text, nl,\n'
    '        "channel cell of every channel cell. Both the centre-line smoother and the tributary\\n"\n'
    '        "     * reshape pass walk trunk chains through it.",\n'
    '        "cell of every channel cell. The centre-line smoother, the tributary\\n"\n'
    '        "     * reshape pass and the tangent smoother walk trunk chains through it.",\n'
    '        1, "FRN dominantUpstream javadoc")'
)

if 'the tangent smoother walk trunk chains' in text:
    print("[skip] patch 4 already fixed (idempotent guard)")
    sys.exit(0)

old = old.replace("\n", nl)
new = new.replace("\n", nl)
found = text.count(old)
if found != 1:
    print("[FAIL] patch-4 block found x%d, expected 1" % found)
    sys.exit(1)

text = text.replace(old, new)
with open(PATH, "wb") as f:
    f.write(text.encode("utf-8"))
print("[ok] patch 4 anchor + replacement fixed")