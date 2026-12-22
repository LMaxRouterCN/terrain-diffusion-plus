# -*- coding: utf-8 -*-
# patch-c2-resource.py r4 (2026-12-14): 11-key template parity patch.
# r3 aborted BY DESIGN: the audit surfaced two strangers beyond the 9-key whitelist.
# Judgment: biome.japan_region_share + biome.sengoku_surface_rules are the same omission
# class - they have getters and DEFAULT constants (they even sit in the legacy hardcoded
# loadDefaults fallback list), but never entered the template, so seeded user configs
# could never show them. Decision: patch all 11, values pulled from the DEFAULT constants
# (identical to current behaviour, zero behaviour change); overruling later = deleting lines.
# Placement: 9 river keys after the river section tail key; 2 biome keys at EOF under a
# recovery header (no biome section verified in the template; EOF mirrors what
# backfillMissingKeys appends to old user files).
# Verify: head-identity + structural equality + every key exactly once.
import re, sys

FORK = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'
CFG_JAVA = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\config\TerrainDiffusionConfig.java'
TPL = FORK + r'\common\src\main\resources\terrain-diffusion-mc.properties'
TAIL_KEY = 'river.meander_min_wavelength_px'
RIVER_KEYS = ['river.meander_second_wavelength_widths', 'river.meander_second_amplitude_widths',
              'river.width_modulation_fraction', 'river.width_modulation_wavelength_widths',
              'river.bank_outer_fraction', 'river.bank_outer_wavelength_widths',
              'river.bank_inner_fraction', 'river.bank_inner_wavelength_widths',
              'river.tributary_merge_angle_deg']
BIOME_KEYS = ['biome.japan_region_share', 'biome.sengoku_surface_rules']
ALL = RIVER_KEYS + BIOME_KEYS

with open(CFG_JAVA, 'rb') as f:
    java = f.read().decode('utf-8')
with open(TPL, 'rb') as f:
    raw = f.read()

# ---- [1] audit: getter keys vs template keys, diff must be exactly the 11 ----
const_vals = dict(re.findall(r'DEFAULT_(\w+)\s*=\s*([^;\n]+);', java))
def norm(v):
    v = v.strip()
    if v.endswith('f') or v.endswith('F'):
        v = v[:-1]
    return v
getter = dict(re.findall(r'read\w+\(\s*"([^"]+)"\s*,\s*DEFAULT_(\w+)', java))
tpl_keys = []
for line in raw.decode('utf-8', errors='replace').splitlines():
    s = line.strip()
    if s and not s.startswith('#') and '=' in s:
        tpl_keys.append(s.split('=', 1)[0].strip())
missing = sorted(set(getter) - set(tpl_keys))
print('[audit] template keys=%d getter keys=%d missing=%d' % (len(tpl_keys), len(getter), len(missing)))
if set(missing) != set(ALL):
    print('[ABORT] missing != 11-key set: %s' % ', '.join(missing))
    sys.exit(1)

def val(key):
    c = getter[key]
    assert c in const_vals, '[ABORT] no DEFAULT constant for %s' % key
    return norm(const_vals[c])

# ---- [2] record: anchor region, section headers, biome javadocs ----
text = raw.decode('utf-8', errors='replace')
lines = text.splitlines()
ai = [i for i, l in enumerate(lines) if l.strip().startswith(TAIL_KEY + '=')]
assert len(ai) == 1, '[ABORT] tail anchor count=%d' % len(ai)
a = ai[0]
print('[record] anchor region:')
for j in range(max(0, a - 6), min(len(lines), a + 3)):
    print('   %5d: %s' % (j + 1, lines[j]))
print('[record] section headers (# === style):')
for j, l in enumerate(lines):
    if l.strip().startswith('#') and '===' in l:
        print('   %5d: %s' % (j + 1, l.strip()))

def javadoc_for(const):
    jl = java.split('\n')
    for i, l in enumerate(jl):
        if re.search(r'DEFAULT_' + const + r'\b\s*=', l):
            doc = []
            k = i - 1
            while k >= 0 and jl[k].strip().startswith(('*', '/**', '*/', '//', '/*')):
                doc.insert(0, jl[k])
                k -= 1
            txt = ' '.join(d.strip().lstrip('/*').rstrip('*/').strip('* ') for d in doc)
            txt = ' '.join(txt.split())
            return txt[:200]
    return None
print('[record] biome constant declarations + javadoc:')
for const in ('JAPAN_REGION_SHARE', 'SENGOKU_SURFACE_RULES'):
    for i, l in enumerate(java.split('\n')):
        if re.search(r'DEFAULT_' + const + r'\b\s*=', l):
            print('   %s' % l.strip())
            print('   doc: %s' % javadoc_for(const))
            break

# ---- [3] build blocks ----
RIVER_INSERT = '''# [v31] Meander spectrum second band: mid-frequency curvature, wavelength and amplitude in channel widths.
river.meander_second_wavelength_widths=%s
river.meander_second_amplitude_widths=%s
# [v31] Along-reach width modulation: amplitude as a fraction of the law width, wavelength in channel widths.
river.width_modulation_fraction=%s
river.width_modulation_wavelength_widths=%s
# [v31] Two-bank asymmetry: cut (outer) bank cuts in short, point-bar (inner) bank slopes long.
river.bank_outer_fraction=%s
river.bank_outer_wavelength_widths=%s
river.bank_inner_fraction=%s
river.bank_inner_wavelength_widths=%s
# [v32] Tributary confluence reshape: oblique entry angle in degrees; 0 disables the pass.
river.tributary_merge_angle_deg=%s''' % (
    val('river.meander_second_wavelength_widths'), val('river.meander_second_amplitude_widths'),
    val('river.width_modulation_fraction'), val('river.width_modulation_wavelength_widths'),
    val('river.bank_outer_fraction'), val('river.bank_outer_wavelength_widths'),
    val('river.bank_inner_fraction'), val('river.bank_inner_wavelength_widths'),
    val('river.tributary_merge_angle_deg'))
jd1 = javadoc_for('JAPAN_REGION_SHARE') or 'Japan-region biome share.'
jd2 = javadoc_for('SENGOKU_SURFACE_RULES') or 'Sengoku-era surface rules toggle.'
BIOME_INSERT = '''# === Keys recovered into the template (missing since their introduction) ===
# [v32-config-parity] These keys have getters and DEFAULT constants but never entered the
# template, so seeded config files could not show them; values are the constants themselves.
# %s
biome.japan_region_share=%s
# %s
biome.sengoku_surface_rules=%s''' % (jd1, val('biome.japan_region_share'), jd2, val('biome.sengoku_surface_rules'))
print('[insert] river block:'); print('\n'.join('    ' + l for l in RIVER_INSERT.split('\n')))
print('[insert] biome block:'); print('\n'.join('    ' + l for l in BIOME_INSERT.split('\n')))

# ---- [4] byte-level insert ----
anchor_b = (TAIL_KEY + '=').encode('ascii')
pa = raw.find(anchor_b)
assert pa != -1 and raw.count(anchor_b) == 1 and (pa == 0 or raw[pa-1:pa] == b'\n'), '[ABORT] anchor bad'
le = raw.find(b'\n', pa)
assert le != -1
eol = b'\r\n' if raw[le - 1:le] == b'\r' else b'\n'
rb = RIVER_INSERT.encode('ascii').replace(b'\n', eol)
riverins = eol + rb + eol
out = raw[:le + 1] + riverins + raw[le + 1:]
b2 = BIOME_INSERT.encode('ascii').replace(b'\n', eol)
if not out.endswith(eol):
    out += eol
final = out + b2 + eol
with open(TPL, 'wb') as f:
    f.write(final)

# ---- [5] verify ----
with open(TPL, 'rb') as f:
    chk = f.read()
prefix = raw[:le + 1] + riverins + raw[le + 1:]
assert chk.startswith(prefix), '[FAIL] head/mid drifted'
tail_expected = (b2 + eol) if raw.endswith(eol) else (eol + b2 + eol)
assert chk == prefix + tail_expected, '[FAIL] EOF block mismatch'
cl = chk.decode('utf-8', errors='replace').splitlines()
cks = [l.split('=', 1)[0].strip() for l in cl if l.strip() and not l.strip().startswith('#') and '=' in l]
for k in ALL:
    assert cks.count(k) == 1, '[FAIL] %s count=%d' % (k, cks.count(k))
for k in tpl_keys:
    assert cks.count(k) == 1, '[FAIL] old key %s drifted' % k
assert len(cks) == len(tpl_keys) + 11
print('[verify] head-identical, all %d old keys intact, 11 new keys once each, total %d keys' % (len(tpl_keys), len(cks)))
print('[verify] EOF tail:')
for l in cl[-9:]:
    print('   ' + l)
print('=== template patched r4: 11 keys, eol=%r ===' % (eol,))
