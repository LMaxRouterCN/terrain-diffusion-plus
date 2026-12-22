# -*- coding: utf-8 -*-
# fix-template-comment.py (2026-12-14 r2 resend): two cosmetic finishes on the r4 template block.
# [A] japan_region_share comment was cut mid-word ("hot s") -> full javadoc first two sentences, wrapped at 100 cols.
# [B] EOF "Keys recovered" header + two [v32-config-parity] dev-history lines -> one "# === Biome ===" section header.
# Byte-anchored single-region replacements; everything else bit-identical. Any assert failure = no write.
import re, textwrap

FORK = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'
CFG_JAVA = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\config\TerrainDiffusionConfig.java'
TPL = FORK + r'\common\src\main\resources\terrain-diffusion-mc.properties'

with open(CFG_JAVA, 'rb') as f:
    java = f.read().decode('utf-8')

# [1] full javadoc of DEFAULT_JAPAN_REGION_SHARE
jl = java.split('\n')
decl = [i for i, l in enumerate(jl) if re.search(r'\bDEFAULT_JAPAN_REGION_SHARE\b\s*=', l)]
assert len(decl) == 1, 'decl count=%d' % len(decl)
k = decl[0] - 1
doc = []
while k >= 0:
    s = jl[k].strip()
    if s.startswith('/**') or s.startswith('*') or s.startswith('*/') or s.startswith('//') or s.startswith('/*'):
        doc.insert(0, s)
        k -= 1
    else:
        break
parts = []
for d in doc:
    t = ' '.join(d.strip().lstrip('/*').rstrip('*/').strip('* ').split())
    if t:
        parts.append(t)
full = ' '.join(parts)
print('[javadoc] (%d chars) %s' % (len(full), full))
sents = re.split(r'(?<=[.!?])\s+', full)
take = sents[:2] if len(sents) >= 2 else sents
short = ' '.join(take)
wrapped = textwrap.wrap(short, width=100)
for w in wrapped:
    print('[wrap] %s' % w)
comment_lines = ['# ' + w for w in wrapped]

with open(TPL, 'rb') as f:
    raw = f.read()

# [2] replace the truncated comment line
mark = b'# Whole world by default: Sengoku Jidai rethemes'
assert raw.count(mark) == 1, 'marker count=%d' % raw.count(mark)
p = raw.find(mark)
ls = raw.rfind(b'\n', 0, p) + 1
le = raw.find(b'\n', p)
assert le != -1
old_line = raw[ls:le]
assert old_line.rstrip(b'\r').endswith(b'hot s'), 'old line not the truncated one'
eol = b'\r\n' if raw[le - 1:le] == b'\r' else b'\n'
newblock = eol.join(l.encode('utf-8') for l in comment_lines)
raw2 = raw[:ls] + newblock + raw[le:]

# [3] header block (Keys recovered + 2 parity lines) -> "# === Biome ==="
hdr = b'# === Keys recovered into the template'
assert raw2.count(hdr) == 1
h = raw2.find(hdr)
hls = raw2.rfind(b'\n', 0, h) + 1
tailmark = b'values are the constants themselves.'
t = raw2.find(tailmark, h)
assert t != -1
tle = raw2.find(b'\n', t)
assert tle != -1
raw3 = raw2[:hls] + b'# === Biome ===' + raw2[tle:]

# [4] verify before write
assert b'Keys recovered' not in raw3
assert b'v32-config-parity' not in raw3
assert raw3.count(b'# === Biome ===') == 1
assert raw3.find(old_line) == -1, 'truncated line survived'
assert raw3.count(mark) == 1
lines = raw3.decode('utf-8').splitlines()
keys = [l.split('=', 1)[0].strip() for l in lines if l.strip() and not l.strip().startswith('#') and '=' in l]
assert len(keys) == 58, 'keys=%d' % len(keys)
bi = next(i for i, l in enumerate(lines) if l == '# === Biome ===')
print('[verify] keys=58, biome header at line %d' % (bi + 1))
for l in lines[bi:bi + 8]:
    print('   ' + l)
with open(TPL, 'wb') as f:
    f.write(raw3)
print('=== cosmetic fix done (eol=%r) ===' % (eol,))
