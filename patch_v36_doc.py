# -*- coding: utf-8 -*-
# patch_v36_doc.py — docs/HYDROLOGY.md §4.2 v36 岸稳定地板回装记录 (2026-12-18)
# 三对编辑: ①§4 章节头补 v36 ②WDR 公式行钳位注改现行(保留 max 2026-12-08 拍板史) ③§4.2 末追加 v36 段
# 工艺同 patch_v36.py: 锚点唯一断言 / BOM 保持 / 行尾跟随原文件 / 回读验证 / 幂等(ALREADY)
import sys

PATH = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\docs\HYDROLOGY.md"

raw = open(PATH, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
text = raw.decode('utf-8-sig')
nl = '\r\n' if '\r\n' in text else '\n'
report = []
ok = True

def apply(name, old, new):
    # 三态: EDITED / ALREADY(新文已在) / ABSENT 或 ANCHOR-FAIL(n)(锚点数!=1) -> 全程不落盘
    global text, ok
    if old not in text:
        if new in text:
            report.append('%s -> ALREADY' % name)
            return
        report.append('%s -> ABSENT' % name)
        ok = False
        return
    if text.count(old) != 1:
        report.append('%s -> ANCHOR-FAIL(%d)' % (name, text.count(old)))
        ok = False
        return
    text = text.replace(old, new)
    report.append('%s -> EDITED' % name)

# ① §4 章节头: 立法史追加 v36 (原行保留, 只插一节)
apply('header',
    '## 4. 物理律 (v19 立法, v20 去钳, v22 显示解耦 — 现行)',
    '## 4. 物理律 (v19 立法, v20 去钳, v22 显示解耦, v36 岸稳定地板 — 现行)')

# ② §4.2 公式行钳位注: 现行改 v36; 尾部拍板史原文保留不动
apply('formula',
    '; v20 起不钳 (max 2026-12-08 拍板',
    '; 下限 8 v36 起回装(岸稳定, 见下); 上限不钳 — v20 史: max 2026-12-08 拍板')

# ③ §4.2 末追加 v36 段 (锚在 v22 段落尾句; 段首 marker 作幂等预检, 防重复追加)
block = nl.join([
    'v36 岸稳定地板 (2026-12-18): v20 拆下限后 S^0.3 尾巴在死平底发散 — WDR 压到 2~3, 深度 = W/WDR',
    '抬到全图最大, 平缓河段出现窄深坑 (实测 12.3 m 宽河 5.14 m 律深)。现实冲积河泥沙岸撑不住',
    'WDR < 8 的岸高: 岸塌, 河撑宽或床淤高, W/8 是冲积河下界。回装 WDR_BANK_FLOOR = 8 (v19 同值,',
    '今有物理依据; FRN widthDepthRatio 单点钳位), 深度帽自动 ∝ 半径 — 小河帽浅大河帽深, 无全局魔数。',
    '峡谷例外零特判涌现: 谷壁钳制加深系数 (≤2, §4.4) 与地板叠加, 有效地板 4, 基岩岸撑得住更深。',
    '上表 0.1% 行 4/5 格与 1% 行首格 (7.26) 在 v36 后按 max(8, ·) 读。已知近似: 被钳河段宽度未回填',
    '(现实里岸塌物质去撑宽河面), 只影响平坡端, 观感无感。5e-5 坡度地板降级为纯防除零护栏。效果:',
    '坑河段律深 5.14 → 1.54 m (12.3 ÷ 8), 游戏内格深按 §4.1 的 G 放大。',
])
if 'v36 岸稳定地板 (2026-12-18)' in text:
    report.append('section -> ALREADY')
else:
    apply('section',
        'v22 游戏内实测表待复核后回填。',
        'v22 游戏内实测表待复核后回填。' + nl + nl + block)

if not ok:
    print('\n'.join(report))
    print('ABORT - no write')
    sys.exit(1)

data = text.encode('utf-8')
if bom:
    data = b'\xef\xbb\xbf' + data
open(PATH, 'wb').write(data)

# 回读验证: 新文 needles 全在 + 旧钳位注已灭
back = open(PATH, 'rb').read().decode('utf-8-sig')
needles = ['v36 岸稳定地板 — 现行', '下限 8 v36 起回装', 'WDR_BANK_FLOOR', '5.14 → 1.54 m']
bad = '; v20 起不钳 (max 2026-12-08 拍板'
verify = all(x in back for x in needles) and (bad not in back)
print('\n'.join(report))
print('verify: ' + ('OK' if verify else 'FAIL'))
sys.exit(0 if verify else 1)