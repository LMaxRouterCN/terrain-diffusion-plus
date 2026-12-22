# -*- coding: utf-8 -*-
# fix-channelcount.py v2 (2026-12-14): census-first cleanup of the r2 extraction residue.
# v1 bug: asserted the computeDominantUpstream call string was globally unique - it is NOT
# (r2's own symbol check said x3: 1 definition + 2 call sites: smoothCenterlineGeometry and
# the C2 method both call it). v1 aborted at that assert = zero write (by design).
# v2 makes NO call-site assumptions at all. Census every channelCount token file-wide:
#   - declaration string absent -> NOTHING-TO-DO (the round-90 residue claim was wrong)
#   - exactly 1 token in the whole file and it is that declaration -> nothing anywhere
#     reads it -> remove the line (multi-assert, CRLF/BOM preserved)
#   - more than 1 token -> print merged contexts, JUDGMENT (defer, NO WRITE)
import re

FORK = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'
FRN = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java'

with open(FRN, 'rb') as f:
    raw = f.read()
text = raw.decode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8')
crlf = text.count('\r\n') == text.count('\n') and text.count('\n') > 0
print('[eol] crlf=%s' % crlf)
lines = text.split('\n')

DECL = 'int channelCount = channelCells.length;'
occ = [m for m in re.finditer(r'\bchannelCount\b', text)]
decls = [m for m in re.finditer(re.escape(DECL), text)]
print('[census] channelCount tokens file-wide: %d; declaration strings: %d' % (len(occ), len(decls)))

def show_contexts():
    lns = sorted(set(text[:m.start()].count('\n') + 1 for m in occ))
    wins = []
    for ln in lns:
        if wins and ln - 6 <= wins[-1][1]:
            wins[-1][1] = max(wins[-1][1], ln + 3)
        else:
            wins.append([ln - 5, ln + 3])
    for a, b in wins:
        a2 = max(1, a); b2 = min(len(lines), b)
        print('--- context L%d..L%d ---' % (a2, b2))
        for j in range(a2, b2 + 1):
            mark = '>>' if j in lns else '  '
            print('%s %5d: %s' % (mark, j, lines[j - 1].rstrip()))

show_contexts()

if len(decls) == 0:
    print('ACTION: NOTHING-TO-DO (declaration string not found; residue does not exist)')
elif len(occ) == 1:
    assert len(decls) == 1
    dp = decls[0].start()
    ls = text.rfind('\n', 0, dp) + 1
    le = text.find('\n', dp + len(DECL))
    line = text[ls:le + 1]
    assert line.strip() == DECL, 'sanity: %r' % line[:80]
    print('[removed line] %r' % line)
    new_text = text[:ls] + text[le + 1:]
    assert len(re.findall(r'\bchannelCount\b', new_text)) == 0
    assert new_text.count('{') == text.count('{') and new_text.count('}') == text.count('}')
    assert new_text.count('(') == text.count(')')
    assert len(new_text) == len(text) - len(line)
    data = new_text.encode('utf-8')
    if raw.startswith(b'\xef\xbb\xbf'):
        data = b'\xef\xbb\xbf' + data
    with open(FRN, 'wb') as f:
        f.write(data)
    print('--- post-removal junction ---')
    nl = new_text.split('\n')
    at = new_text[:ls].count('\n')
    for j in range(max(0, at - 3), min(len(nl) - 1, at + 2) + 1):
        print('   %5d: %s' % (j + 1, nl[j].rstrip()))
    print('ACTION: REMOVED (sole occurrence in the whole file; nothing reads it)')
else:
    print('ACTION: JUDGMENT (%d occurrences - contexts above, deferred to next round, NO WRITE)' % len(occ))
