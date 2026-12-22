# -*- coding: utf-8 -*-
# v36-bank-stability patch (WDR floor 8 + ALGO 36 + 230.1.7.0)
# Craft: create/append delivery + py_compile gate + idempotent anchor asserts
import os, sys, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

repo = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork"
FRN = os.path.join(repo, r"common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java")
HP = os.path.join(repo, r"common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\HydrologyProvider.java")
PROPS = os.path.join(repo, r"versions\1.20.1\gradle.properties")

def load(path):
    raw = open(path, 'rb').read()
    return raw.decode('utf-8-sig'), raw.startswith(b'\xef\xbb\xbf')

def save(path, flat, bom, nl):
    data = flat.replace('\n', nl).encode('utf-8')
    if bom:
        data = b'\xef\xbb\xbf' + data
    open(path, 'wb').write(data)

def patch(path, edits, marker):
    # idempotent: ALREADY passes; anchor must appear exactly once; marker must
    # land on disk after write - any failure leaves the file untouched
    text, bom = load(path)
    if marker in text:
        return 'ALREADY'
    nl = '\r\n' if '\r\n' in text else '\n'
    flat = text.replace('\r\n', '\n')
    for old, _ in edits:
        n = flat.count(old)
        if n != 1:
            return 'ANCHOR-FAIL(%d): %s' % (n, old[:60])
    for old, new in edits:
        flat = flat.replace(old, new)
    if marker not in flat:
        return 'MARKER-LOST'
    save(path, flat, bom, nl)
    back = open(path, 'rb').read().decode('utf-8-sig')
    if marker not in back:
        return 'WRITE-FAIL'
    return 'EDITED'

FRN_BLOCK = '''    /** [v36-bank-stability 2026-12-18] Minimum width-to-depth ratio an alluvial channel can hold:
     * below ~8 the bank height grows past what alluvial banks can stand, so the channel widens or
     * aggrades instead of digging deeper (field single-thread rivers sit at W/D ~8-40+; bedrock
     * canyons go lower and are already paid for by the confinement depth boost below, floor 4).
     * Restores the v19 floor that v20 removed ("no manual limits") - that floor was load-bearing
     * physics, not a cosmetic clamp: without it the Manning tail (WDR ~ S^0.3) runs down to 1.6-2.5
     * on dead-flat reaches pinned at the 5e-5 slope guard and carves 5 m slots through 12 m rivers
     * (the 4861,-2029 pit). Max 2026-12-18: "不在乎原来的设计,按最贴近现实最完美的解法".
     * The depth cap is scale-free: D <= W / 8 - small streams cap shallow, trunks cap deep. */
    private static final float WDR_BANK_FLOOR = 8.0f;'''
FRN_MARKER = 'private static final float WDR_BANK_FLOOR = 8.0f;'
FRN_EDITS = [
    ('steep steps unchanged.', 'steep steps unchanged.\n' + FRN_BLOCK),
    ('return WDR_BASE * dischargeTerm * slopeTerm;',
     'return Math.max(WDR_BANK_FLOOR, WDR_BASE * dischargeTerm * slopeTerm);'),
    ('// [wdr-v20 2026-12-08] unclamped per max - no manual limits',
     '// [wdr-v20 2026-12-08] unclamped per max - no manual limits // [v36-bank-stability 2026-12-18] superseded - the bank floor returns with physics behind it, see WDR_BANK_FLOOR'),
    ('the old 0.5 over-deepened gentle lowlands by ~4x.',
     "the old 0.5 over-deepened gentle lowlands by ~4x.\n     * [v36-bank-stability 2026-12-18] one floor returns, with physics this time: the ratio never drops\n     * below WDR_BANK_FLOOR (alluvial bank stability). Manning's tail diverges as S^-0.3, but real flat\n     * rivers answer by widening or aggrading - never by carving W/D < 8 slots."),
]
HP_MARKER = 'private static final int ALGORITHM_VERSION = 36;'
HP_EDITS = [
    ('private static final int ALGORITHM_VERSION = 35;',
     'private static final int ALGORITHM_VERSION = 36; // [v36-bank-stability 2026-12-18] the WDR bank-stability floor (FluvialRiverNetwork.WDR_BANK_FLOOR) changes depth on flat reaches; per the v23 errata rule the version bumps and old tiles regenerate.'),
]
PROPS_MARKER = 'version=230.1.7.0'
PROPS_EDITS = [('version=230.1.6.0', 'version=230.1.7.0')]

results = [
    ('FRN', patch(FRN, FRN_EDITS, FRN_MARKER)),
    ('HP', patch(HP, HP_EDITS, HP_MARKER)),
    ('props', patch(PROPS, PROPS_EDITS, PROPS_MARKER)),
]
for name, r in results:
    print(name, '->', r)
if any(('FAIL' in r) or ('LOST' in r) for _, r in results):
    print('ABORT before build')
    sys.exit(1)

# build per the proven recipe: offline forge build, four env vars
env = dict(os.environ)
env['TD_MIRROR'] = '1'
env['GRADLE_USER_HOME'] = r'F:\MOVED\.gradle'
env['JAVA_HOME'] = r'E:\Java\Zulu\zulu-17'
env['TEMP'] = r'D:\temp'
env['TMP'] = r'D:\temp'
logp = os.path.join(repo, 'build-v36.log')
with open(logp, 'wb') as log:
    p = subprocess.run(['cmd', '/c', '.\\gradlew.bat', '-p', 'versions\\1.20.1', ':forge:build', '--console=plain', '--offline'], cwd=repo, env=env, stdout=log, stderr=subprocess.STDOUT)
print('gradle exit:', p.returncode)
with open(logp, 'rb') as f:
    for line in f.read().decode('utf-8', errors='replace').splitlines()[-30:]:
        print(line)
libs = os.path.join(repo, r'versions\1.20.1\forge\build\libs')
if os.path.isdir(libs):
    import time
    jars = sorted(os.listdir(libs), key=lambda n: os.path.getmtime(os.path.join(libs, n)), reverse=True)
    for n in jars[:3]:
        fp = os.path.join(libs, n)
        print(n, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(fp))))