# -*- coding: utf-8 -*-
# fix2-patch4-v33.py - 第三次修复 insert-tangent-v33.py 的 patch 4, 按行内容精确替换。
# 事故史: 轮163 replace 格式粉碎(零执行); 轮164 fix脚本 guard 串误选 [skip](L199 本来就含第三消费者);
#         轮166 replace 第二次格式粉碎(零执行, 病根=标签换行纪律, 非"缺右括号")。
# 坏点只有两个"第一行" (L196 已 grep 实证; L198 由轮162 create 内容+行号连续性推算):
#   L196 锚点第一行:      "     * Both the centre-line smoother and the tributary\n"  (行首前缀版, 三轮 FAIL 元凶)
#   L198 替换串第一行:    "     * The centre-line smoother, the tributary\n"        (行首前缀版, 落盘会产双星号)
# 修法: 两行都换成行中版, 开头补 "channel cell of every channel cell. " (与 FRN L1236 原文同头)。
# 注意: 行内 \n 是字面量反斜杠+n (insert 脚本的 Python 源码转义), 本脚本用 \\n 表示;
#       L197 锚第二行/L199 替换第二行(含 and the tangent smoother)保持不动。
# 工艺: rb 读 utf-8 + CRLF/LF 探测, 两行各自唯一性断言, 全部成功才写盘; 修复后打印 patch 4 全块供目检。

import sys

PATH = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\insert-tangent-v33.py"

with open(PATH, "rb") as f:
    raw = f.read()
text = raw.decode("utf-8")
nl = "\r\n" if "\r\n" in text else "\n"

OLD1 = '        "     * Both the centre-line smoother and the tributary\\n"'
NEW1 = '        "channel cell of every channel cell. Both the centre-line smoother and the tributary\\n"'
OLD2 = '        "     * The centre-line smoother, the tributary\\n"'
NEW2 = '        "channel cell of every channel cell. The centre-line smoother, the tributary\\n"'

c_old1, c_new1 = text.count(OLD1), text.count(NEW1)
c_old2, c_new2 = text.count(OLD2), text.count(NEW2)

if c_new1 == 1 and c_new2 == 1 and c_old1 == 0 and c_old2 == 0:
    print("[skip] patch 4 first lines already fixed")
    sys.exit(0)

if c_old1 != 1 or c_old2 != 1:
    # L198 若与推算不符会在这里拦截, 不写盘
    print("[FAIL] unexpected state: old1=%d new1=%d old2=%d new2=%d (expected old=1, new=0)"
          % (c_old1, c_new1, c_old2, c_new2))
    sys.exit(1)

text = text.replace(OLD1, NEW1).replace(OLD2, NEW2)
with open(PATH, "wb") as f:
    f.write(text.encode("utf-8"))
print("[ok] patch 4 both first lines fixed (anchor L196 + replacement L198)")

# 修复后打印 patch 4 整块供回执目检 (label 行在块尾, 块高 6 行)
lines = text.split(nl)
for i, line in enumerate(lines):
    if "FRN dominantUpstream javadoc" in line:
        for j in range(i - 5, i + 1):
            print("%d: %s" % (j + 1, lines[j]))
        break