# -*- coding: utf-8 -*-
# verify-c2-symbols.py (2026-12-14): pre-build static symbol sweep, READ-ONLY.
# The C2 insert (insert-c2-v32.py r2) was anchor-verified structurally, but the EXTERNAL
# symbols the new code calls outward are design-round assumptions, never checked against
# the real source. Any red line here = compile error = a wasted build cycle.
#   [S1] TerrainDiffusionConfig import/usage in FRN
#   [S2] CenterlineGeometry accessors: row()/col()/tangentRow()/tangentCol() as methods?
#   [S3] hermite() signature (assumed p0, m0, p1, m1, s)
#   [S4] clampVectorLength() signature (assumed float[], float[], int, float)
#   [S5] hypotFloat() signature (assumed float, float -> float)
#   [S6] `lake` in scope at the call site + full rasterizeHermiteChannels signature
#   [S7] smoothCenterlineGeometry param types (downstream/accumulation/visible/channelCells)
import re, os

FORK = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'
FRN = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java'

with open(FRN, 'rb') as f:
    raw = f.read()
java = raw.decode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8')
lines = java.split('\n')
print('FRN lines=%d' % len(lines))

print('===== [S1] TerrainDiffusionConfig import / usage =====')
imp = [(i, l.strip()) for i, l in enumerate(lines) if l.strip().startswith('import') and 'TerrainDiffusionConfig' in l]
for i, s in imp:
    print('   %5d: %s' % (i + 1, s))
if not imp:
    print('   !! no import line found')
print('   usage count "TerrainDiffusionConfig." = %d' % java.count('TerrainDiffusionConfig.'))

def balanced_body(text, start_idx):
    j = text.find('{', start_idx)
    depth = 0
    k = j
    while k < len(text):
        if text[k] == '{':
            depth += 1
        elif text[k] == '}':
            depth -= 1
            if depth == 0:
                break
        k += 1
    return j, k

print('===== [S2] CenterlineGeometry definition =====')
m = re.search(r'\b(?:class|record)\s+CenterlineGeometry\b', java)
if m:
    i0 = java.rfind('\n', 0, m.start()) + 1
    j, k = balanced_body(java, m.end())
    body = java[i0:k + 1].split('\n')
    print('   in FRN, %d lines (first 90):' % len(body))
    for l in body[:90]:
        print('   ' + l.rstrip())
else:
    print('   NOT in FRN - searching tree...')
    for root, dirs, files in os.walk(FORK):
        dirs[:] = [d for d in dirs if d not in {'build', '.git', '.gradle', 'run', '.idea', 'tools', '.agent_trash', '.agent'}]
        for fn in files:
            if not fn.endswith('.java'):
                continue
            p = os.path.join(root, fn)
            with open(p, 'rb') as f:
                t = f.read().decode('utf-8', errors='replace')
            mm = re.search(r'\b(?:class|record)\s+CenterlineGeometry\b', t)
            if mm:
                print('   --- file: %s' % os.path.relpath(p, FORK))
                i0 = t.rfind('\n', 0, mm.start()) + 1
                j, k = balanced_body(t, mm.end())
                for l in t[i0:k + 1].split('\n')[:90]:
                    print('   ' + l.rstrip())

for tag, sym in (('[S3] hermite', 'hermite'), ('[S4] clampVectorLength', 'clampVectorLength'), ('[S5] hypotFloat', 'hypotFloat')):
    print('===== %s =====' % tag)
    hit = False
    for i, l in enumerate(lines):
        if re.search(r'\b' + sym + r'\s*\(', l) and re.match(r'\s*(private|public|protected|static|final)', l):
            hit = True
            j = i
            while j < len(lines) and j < i + 10:
                print('   %5d: %s' % (j + 1, lines[j].rstrip()))
                if '{' in lines[j] or ';' in lines[j]:
                    break
                j += 1
            print('   ---')
    if not hit:
        print('   !! no definition-like line found')

print('===== [S6] call-site scope in rasterizeHermiteChannels =====')
ci = None
for i, l in enumerate(lines):
    if 'reshapeTributaryApproach(geometry' in l:
        ci = i
        break
assert ci is not None, 'call site not found'
print('   call site at line %d' % (ci + 1))
cands = [(i, lines[i]) for i in range(ci, -1, -1) if 'rasterizeHermiteChannels' in lines[i]]
print('   mentions at/before call site: %d' % len(cands))
for i, l in cands[:6]:
    print('   %5d: %s' % (i + 1, l.rstrip()))
mi = None
for i, l in cands:
    if re.match(r'\s*(private|public|protected|static|final)', l) and '(' in l:
        mi = i
        break
assert mi is not None, 'method decl not found above call site'
print('   --- rasterizeHermiteChannels signature (line %d):' % (mi + 1))
j = mi
while j < len(lines) and j < mi + 12:
    print('   %5d: %s' % (j + 1, lines[j].rstrip()))
    if '{' in lines[j]:
        break
    j += 1
print('   --- lake occurrences between decl and call site:')
cnt = 0
for i in range(mi, ci):
    if re.search(r'\blake\b', lines[i]):
        cnt += 1
        print('   %5d: %s' % (i + 1, lines[i].rstrip()))
if cnt == 0:
    print('   !! NO lake variable in scope -> compile error risk')
print('   --- call site context:')
for i in range(max(0, ci - 6), min(len(lines), ci + 7)):
    print('   %5d: %s' % (i + 1, lines[i].rstrip()))

print('===== [S7] smoothCenterlineGeometry signature =====')
for i, l in enumerate(lines):
    if 'smoothCenterlineGeometry' in l and re.match(r'\s*(private|public|protected|static|final)', l):
        j = i
        while j < len(lines) and j < i + 12:
            print('   %5d: %s' % (j + 1, lines[j].rstrip()))
            if '{' in lines[j]:
                break
            j += 1
        break
print('=== sweep done (read-only) ===')
