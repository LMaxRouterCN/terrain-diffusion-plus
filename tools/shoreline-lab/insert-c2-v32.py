# -*- coding: utf-8 -*-
# insert-c2-v32.py r2 (2026-12-14): C2 v32-tributary-merge surgical insert, take 2.
# r1 aborted at the symbol-count assertion BEFORE any write (all-or-nothing held; files
# untouched; the GOAL-PLAN "施工完成" entry from that round was premature, corrected).
# r2 fixes:
#   [fix-1] symbol expectations (metadata): reshapeTributaryApproach 2 (call+decl),
#           riverTributaryMergeAngleDeg 1 (decl only in cfg), DEFAULT_..ANGLE_DEG 2.
#   [fix-2] REAL bug caught in review: the replayed tangent centred difference was
#           (up - down), opposite to the smoother convention (down - up = flow
#           direction). Reversed signs hook the consumer hermites and flip bank
#           asymmetry. Family bug #2 of the direction-convention kind (lab18 v5 was #1).
#   [fix-3] line-ending fidelity: binary read, CRLF/BOM detect, normalize to \n for
#           editing, restore on write. r1 would have rewritten whole files as LF.
#   [fix-4] isConfluenceTributary gains a visible[idx] head guard (channelCells may
#           include invisible cells with garbage geometry).
#   [print] loadDefaults() body + backfill region: judge next round whether the new
#           knob needs a registration line (census says seeding is not a key-list).
import re, glob

FORK = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'
FRN  = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java'
CFG  = FORK + r'\common\src\main\java\com\github\xandergos\terraindiffusionmc\config\TerrainDiffusionConfig.java'

def read_text(p):
    with open(p, 'rb') as f:
        raw = f.read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig' if bom else 'utf-8')
    total = text.count('\n')
    crlf = text.count('\r\n')
    if crlf == 0:
        return text, False, bom
    if crlf == total:
        return text.replace('\r\n', '\n'), True, bom
    raise SystemExit('[FAIL] mixed line endings in %s (%d/%d)' % (p, crlf, total))

def write_text(p, text, crlf, bom):
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    if bom:
        data = b'\xef\xbb\xbf' + data
    with open(p, 'wb') as f:
        f.write(data)

def sub_once(text, anchor, replacement, tag):
    n = text.count(anchor)
    assert n == 1, '[FAIL] %s anchor count=%d (expect 1)' % (tag, n)
    print('[ok] %s' % tag)
    return text.replace(anchor, replacement)

frn, frn_crlf, frn_bom = read_text(FRN)
cfg, cfg_crlf, cfg_bom = read_text(CFG)
print('[eol] FRN crlf=%s bom=%s | Config crlf=%s bom=%s' % (frn_crlf, frn_bom, cfg_crlf, cfg_bom))

# ---------- [1] FRN: call site + timing ----------
a1 = '''        CenterlineGeometry geometry = smoothCenterlineGeometry(
                seed, i0, j0, surface, downstream, accumulation, visible, channelCells,
                shape.offsetRow, shape.offsetCol, height, width, pixelSizeM);
        long t4 = System.nanoTime();'''
r1 = '''        CenterlineGeometry geometry = smoothCenterlineGeometry(
                seed, i0, j0, surface, downstream, accumulation, visible, channelCells,
                shape.offsetRow, shape.offsetCol, height, width, pixelSizeM);
        long t4 = System.nanoTime();
        // [v32-tributary-merge] C2 (lab18 v4/v5): re-shape parallel-band confluences - the
        // display centreline only - onto an oblique Hermite entry, before stamping reads it.
        // Physical chain (flow, accumulation, water levels, depth) untouched; config 0 disables.
        reshapeTributaryApproach(geometry, downstream, accumulation, visible, lake, channelCells,
                height, width);
        long t4b = System.nanoTime();'''
frn = sub_once(frn, a1, r1, 'FRN call+timing')

# ---------- [2] FRN: LOG phase ----------
a2 = '''        LOG.info("FluvialRiverNetwork.rasterizeHermiteChannels ({}, {}) n={} visible={} phases (ms): "
                        + "radius={} reachShape={} waterLevels={} centerlineGeometry={} stampChannels={} total={}",
                j0, i0, n, visibleCount, millis(t0, t1), millis(t1, t2), millis(t2, t3), millis(t3, t4),
                millis(t4, t5), millis(t0, t5));'''
r2 = '''        LOG.info("FluvialRiverNetwork.rasterizeHermiteChannels ({}, {}) n={} visible={} phases (ms): "
                        + "radius={} reachShape={} waterLevels={} centerlineGeometry={} tributaryReshape={} "
                        + "stampChannels={} total={}",
                j0, i0, n, visibleCount, millis(t0, t1), millis(t1, t2), millis(t2, t3), millis(t3, t4),
                millis(t4, t4b), millis(t4b, t5), millis(t0, t5));'''
frn = sub_once(frn, a2, r2, 'FRN LOG phase')

# ---------- [3] FRN: dominantUpstream extraction ----------
a3 = '''        int n = height * width;
        int channelCount = channelCells.length;
        int[] dominantUpstream = new int[n];
        Arrays.fill(dominantUpstream, -1);
        for (int position = 0; position < channelCount; position++) {
            int idx = channelCells[position];
            int down = downstream[idx];
            if (down < 0 || !visible[down]) continue;
            int current = dominantUpstream[down];
            if (current < 0 || accumulation[idx] > accumulation[current]) {
                dominantUpstream[down] = idx;
            }
        }'''
r3 = '''        int n = height * width;
        int channelCount = channelCells.length;
        // [v32-tributary-merge] the dominant-upstream map moved to a shared helper so the
        // tributary reshape pass walks the same trunk attribution this smoother builds on.
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);'''
frn = sub_once(frn, a3, r3, 'FRN dominantUpstream extraction')

# ---------- [4] FRN: new methods ----------
a4 = '''        return new CenterlineGeometry(sourceRow, sourceCol, targetRow, targetCol);
    }

    /** Keeps a centre within {@link #MAX_CENTERLINE_DISPLACEMENT_PX} of its meandered origin. */'''
NEW = '''        return new CenterlineGeometry(sourceRow, sourceCol, targetRow, targetCol);
    }

    /**
     * [v32-tributary-merge] Shared dominant-upstream map: the largest contributing upstream
     * channel cell of every channel cell. Both the centre-line smoother and the tributary
     * reshape pass walk trunk chains through it.
     */
    private static int[] computeDominantUpstream(int[] downstream, float[] accumulation,
                                                  boolean[] visible, int[] channelCells, int n) {
        int[] dominantUpstream = new int[n];
        Arrays.fill(dominantUpstream, -1);
        for (int position = 0; position < channelCells.length; position++) {
            int idx = channelCells[position];
            int down = downstream[idx];
            if (down < 0 || !visible[down]) continue;
            int current = dominantUpstream[down];
            if (current < 0 || accumulation[idx] > accumulation[current]) {
                dominantUpstream[down] = idx;
            }
        }
        return dominantUpstream;
    }

    /**
     * [v32-tributary-merge] C2 - display-layer confluence reshape (lab18 v4/v5).
     *
     * <p>A tributary that runs parallel to its host river inside a one-band offset and then
     * dives in over a handful of cells stamps a near-vertical seam into the union shoreline
     * (the FUSED class of the fan-seam census). This pass re-shapes only that tributary's
     * display centreline - the geometry arrays - onto a Hermite curve that leaves the
     * corridor early (at the configured angle) and enters the host tangent-first, matching
     * the oblique confluences that already read as normal rivers. Flow, accumulation, water
     * levels and depth are untouched; the host's own cells are never moved.</p>
     *
     * <p>Detection is meander-proof (lab18 v5): per upstream chain cell the distance to the
     * host window is median-filtered (window 7); the plateau distance {@code delta0} is the
     * median of {@code d[15..min(K,60)]}; the first crossing back up to
     * {@code 0.85 * delta0} is the dive start {@code sStar}. {@code sStar <= 10} is a sharp
     * dive (reshape); anything farther is an oblique approach and is skipped untouched.
     * Corridor dips always sit after the first crossing, so meander wobble cannot move
     * {@code sStar}.</p>
     *
     * <p>Hosts are processed largest accumulation first, so a tributary joining an already
     * reshaped tributary reads its new position (nested confluences stay consistent).</p>
     */
    private static void reshapeTributaryApproach(
            CenterlineGeometry geometry, int[] downstream, float[] accumulation,
            boolean[] visible, float[] lake, int[] channelCells, int height, int width) {
        // [v32-tributary-merge] 0 disables the pass entirely (bit-equal v31 stamping).
        float angleDeg = TerrainDiffusionConfig.riverTributaryMergeAngleDeg();
        if (angleDeg <= 0.0f) return;
        int n = height * width;
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);
        boolean[] onChannel = new boolean[n];
        for (int idx : channelCells) onChannel[idx] = true;

        // Collect confluence heads, hosts largest-first below.
        int conflCount = 0;
        for (int idx : channelCells) {
            if (isConfluenceTributary(idx, downstream, visible, lake, onChannel, dominantUpstream)) conflCount++;
        }
        if (conflCount == 0) return;
        Integer[] confls = new Integer[conflCount];
        int fill = 0;
        for (int idx : channelCells) {
            if (isConfluenceTributary(idx, downstream, visible, lake, onChannel, dominantUpstream)) {
                confls[fill++] = idx;
            }
        }
        Arrays.sort(confls, (a, b) ->
                Float.compare(accumulation[downstream[b]], accumulation[downstream[a]]));

        for (int idx : confls) {
            reshapeOneConfluence(idx, geometry, downstream, dominantUpstream, onChannel,
                    angleDeg, height, width);
        }
    }

    /**
     * True when idx drains into a live channel head m that is neither a lake cell nor idx's
     * own trunk continuation. Invisible heads are excluded: their geometry is never stamped.
     */
    private static boolean isConfluenceTributary(int idx, int[] downstream, boolean[] visible,
                                                 float[] lake, boolean[] onChannel, int[] dominantUpstream) {
        if (!visible[idx]) return false;
        int m = downstream[idx];
        if (m < 0 || !visible[m] || !onChannel[m]) return false;
        if (lake[m] > 0.0f) return false; // lake outlets: lake geometry is not channel stamping
        return dominantUpstream[m] != idx; // idx is m's trunk continuation - never reshape the trunk
    }

    private static void reshapeOneConfluence(int idx, CenterlineGeometry geometry, int[] downstream,
                                             int[] dominantUpstream, boolean[] onChannel,
                                             float angleDeg, int height, int width) {
        final int maxK = 160;              // upstream chain cap
        final int winUp = 80, winDown = 40; // host window covers d[15..60] at full chain length
        int m = downstream[idx];

        // Tributary chain: cells[0] = m (distance anchor only, NEVER written), cells[1] = idx,
        // cells[k >= 2] = the dominant-upstream spine of the tributary.
        int[] cells = new int[maxK + 1];
        cells[0] = m;
        cells[1] = idx;
        int K = 1;
        int cur = idx;
        while (K < maxK) {
            int up = dominantUpstream[cur];
            if (up < 0 || !onChannel[up]) break;
            cells[++K] = up;
            cur = up;
        }
        if (K < 30) return; // chain too short to measure a plateau

        // Host window: walk m's dominant spine upstream, then follow downstream through m.
        float[] mwRow = new float[winUp + winDown + 1];
        float[] mwCol = new float[winUp + winDown + 1];
        int win = 0;
        int c = m;
        for (int step = 0; step < winUp; step++) {
            int up = dominantUpstream[c];
            if (up < 0 || !onChannel[up]) break;
            c = up;
        }
        while (win <= winUp + winDown) {
            mwRow[win] = geometry.row()[c];
            mwCol[win] = geometry.col()[c];
            win++;
            int dn = downstream[c];
            if (dn < 0 || !onChannel[dn]) break;
            c = dn;
        }
        if (win < 8) return; // degenerate host window near a source/headwater

        // d[k]: distance from each chain cell to the host window (display coordinates).
        float[] d = new float[K + 1];
        for (int k = 0; k <= K; k++) {
            float best = Float.MAX_VALUE;
            float pr = geometry.row()[cells[k]];
            float pc = geometry.col()[cells[k]];
            for (int w = 0; w < win; w++) {
                float dr = pr - mwRow[w];
                float dc = pc - mwCol[w];
                float q = dr * dr + dc * dc;
                if (q < best) best = q;
            }
            d[k] = (float) Math.sqrt(best);
        }
        // Median filter (window 7): kills meander wobble in d without shifting the plateau.
        float[] ds = new float[K + 1];
        float[] scratch = new float[7];
        for (int k = 0; k <= K; k++) {
            int lo = Math.max(0, k - 3);
            int hi = Math.min(K, k + 3);
            int cnt = 0;
            for (int j = lo; j <= hi; j++) scratch[cnt++] = d[j];
            Arrays.sort(scratch, 0, cnt);
            ds[k] = scratch[cnt / 2];
        }
        // Plateau distance delta0: median of d[15..min(K,60)].
        float delta0 = medianOfRange(ds, 15, Math.min(K, 60));
        if (!(delta0 > 0.5f)) return; // no measurable corridor
        // First crossing back up to 0.85*delta0 = the dive start sStar.
        int sStar = -1;
        for (int k = 0; k <= K; k++) {
            if (ds[k] >= 0.85f * delta0) { sStar = k; break; }
        }
        if (sStar < 0 || sStar > 10) return; // oblique approach (x3725 class): leave untouched
        // Plateau sanity: the corridor must really hold past the crossing.
        if (medianOfRange(ds, Math.min(K, sStar + 6), Math.min(K, sStar + 18)) < 0.8f * delta0) return;

        // Reshape window A: leave the corridor this far upstream of the dive start.
        float tanTheta = (float) Math.tan(Math.toRadians(angleDeg));
        int iA = Math.round(sStar + delta0 / tanTheta);
        iA = Math.min(iA, K);
        if (iA <= sStar + 2) iA = Math.min(K, sStar + 3);
        if (iA < 3) return;

        // Hermite replay: p0 = A (keeps its position), p1 = B (the host cell m, never moved);
        // tangents are the *existing* unit tangents times the chord length - the hermite
        // helper takes position-space tangents, and reusing the stored ones avoids the
        // hand-differenced reversal the synthetic lab hit (lab18 v5 lesson). Both stored
        // tangents follow the pipeline convention (down - up = flow direction), so the
        // curve leaves A downstream-first and arrives at B in the host's flow direction.
        float ax = geometry.row()[cells[iA]];
        float ay = geometry.col()[cells[iA]];
        float tax = geometry.tangentRow()[cells[iA]];
        float tay = geometry.tangentCol()[cells[iA]];
        float bx = geometry.row()[m];
        float by = geometry.col()[m];
        float tbx = geometry.tangentRow()[m];
        float tby = geometry.tangentCol()[m];
        float chord = hypotFloat(bx - ax, by - ay);
        if (chord < 1e-4f) return;
        float m0r = tax * chord, m0c = tay * chord;
        float m1r = tbx * chord, m1c = tby * chord;

        // Replay cells 1..iA on the curve; s=1 at the host end. cell[0] (the host cell m)
        // is a virtual endpoint for tangent differencing only - the host is not ours to move.
        float[] newRow = new float[iA + 2];
        float[] newCol = new float[iA + 2];
        newRow[0] = bx;
        newCol[0] = by;
        for (int i = 1; i <= iA; i++) {
            float s = (float) (iA - i) / (float) iA;
            newRow[i] = Math.max(0.5f, Math.min(height - 0.5f, hermite(ax, m0r, bx, m1r, s)));
            newCol[i] = Math.max(0.5f, Math.min(width - 0.5f, hermite(ay, m0c, by, m1c, s)));
        }
        // The upstream neighbour keeps its position; include it so the end tangent is centred.
        if (iA < K) {
            newRow[iA + 1] = geometry.row()[cells[iA + 1]];
            newCol[iA + 1] = geometry.col()[cells[iA + 1]];
        } else {
            newRow[iA + 1] = 2.0f * newRow[iA] - newRow[iA - 1]; // linear extrapolation at the chain head
            newCol[iA + 1] = 2.0f * newCol[iA] - newCol[iA - 1];
        }
        for (int i = 1; i <= iA; i++) {
            geometry.row()[cells[i]] = newRow[i];
            geometry.col()[cells[i]] = newCol[i];
            // Tangent: centred difference on the replayed curve in the smoother's
            // convention (down - up = flow direction). i-1 is the downstream side here,
            // because chain index grows upstream. A reversed sign would hook the
            // consumer hermites and flip bank asymmetry (r2 fix; family bug #2).
            geometry.tangentRow()[cells[i]] = (newRow[i - 1] - newRow[i + 1]) * 0.5f;
            geometry.tangentCol()[cells[i]] = (newCol[i - 1] - newCol[i + 1]) * 0.5f;
            clampVectorLength(geometry.tangentRow(), geometry.tangentCol(), cells[i], 1.35f);
        }
    }

    /** Median of ds[lo..hi] (inclusive); the caller guarantees hi >= lo. */
    private static float medianOfRange(float[] ds, int lo, int hi) {
        int cnt = hi - lo + 1;
        if (cnt <= 0) return 0.0f;
        float[] copy = Arrays.copyOfRange(ds, lo, hi + 1);
        Arrays.sort(copy);
        return copy[cnt / 2];
    }

    /** Keeps a centre within {@link #MAX_CENTERLINE_DISPLACEMENT_PX} of its meandered origin. */'''
frn = sub_once(frn, a4, NEW, 'FRN new methods')

# ---------- [5] Config: DEFAULT constant ----------
a5 = '''    /** [v31] Point-bar (inner) bank modulation wavelength in channel widths. */
    private static final float DEFAULT_BANK_INNER_WAVELENGTH_WIDTHS = 6.0f;'''
r5 = a5 + '''

    /** [v32] Fallback for river.tributary_merge_angle_deg: the oblique entry angle (degrees) a parallel-band tributary is re-shaped to enter its host; 0 disables the reshape pass. */
    private static final float DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG = 30.0f;'''
cfg = sub_once(cfg, a5, r5, 'Config DEFAULT')

# ---------- [6] Config: getter ----------
m = re.search(r'(    public static float riverWidthModulationWavelengthWidths\(\) \{\n[^\n]*\n    \})', cfg)
assert m, '[FAIL] getter anchor (riverWidthModulationWavelengthWidths) not found'
getter_new = m.group(1) + '''

    /** [v32] Tributary confluence reshape: oblique entry angle in degrees; 0 disables the pass (v31 stamping). */
    public static float riverTributaryMergeAngleDeg() {
        return readFloatInRange("river.tributary_merge_angle_deg",
                DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG, 0.0f, 89.0f);
    }'''
cfg = cfg.replace(m.group(1), getter_new, 1)
print('[ok] Config getter')

# ---------- [7] loadDefaults + backfill mechanism (print for next-round judgment) ----------
cfgLines = cfg.split('\n')
i0 = next((i for i, ln in enumerate(cfgLines) if 'private static void loadDefaults()' in ln), None)
if i0 is not None:
    print('--- [loadDefaults] body (L%d..L%d, post-edit numbering) ---' % (i0 + 1, min(len(cfgLines), i0 + 97)))
    for j in range(i0, min(len(cfgLines), i0 + 97)):
        print('%5d: %s' % (j + 1, cfgLines[j]))
else:
    print('!! loadDefaults not found')
i1 = next((i for i, ln in enumerate(cfgLines) if 'Keys added after' in ln), None)
if i1 is not None:
    print('--- [backfill] region (L%d..L%d) ---' % (max(0, i1 - 17) + 1, min(len(cfgLines), i1 + 23)))
    for j in range(max(0, i1 - 17), min(len(cfgLines), i1 + 23)):
        print('%5d: %s' % (j + 1, cfgLines[j]))
else:
    print('!! backfill marker not found')

# ---------- [8] ALGORITHM_VERSION bump ----------
provHits = glob.glob(FORK + r'\common\src\main\java\**\HydrologyProvider.java', recursive=True)
assert provHits, '[FAIL] HydrologyProvider.java not found'
provPath = provHits[0]
prov, prov_crlf, prov_bom = read_text(provPath)
mm = re.search(r'(ALGORITHM_VERSION\s*=\s*)(\d+)', prov)
assert mm, '[FAIL] ALGORITHM_VERSION not found'
cur = int(mm.group(2))
assert cur == 31, '[FAIL] ALGORITHM_VERSION expected 31, got %d' % cur
prov = prov[:mm.start()] + mm.group(1) + '32' + prov[mm.end():]
print('[ok] ALGORITHM_VERSION %d -> 32 (%s)' % (cur, provPath.split('terraindiffusionmc')[-1]))

# ---------- [9] brace sanity + symbol counts (r1 metadata corrected) ----------
for name, s in (('FRN', frn), ('Config', cfg), ('Provider', prov)):
    delta = s.count('{') - s.count('}')
    print('[brace] %s delta=%d' % (name, delta))
checks = [
    (frn, 'reshapeTributaryApproach', 2),
    (frn, 'computeDominantUpstream', 3),
    (frn, 'reshapeOneConfluence', 2),
    (frn, 'isConfluenceTributary', 3),
    (frn, 'medianOfRange', 3),
    (cfg, 'riverTributaryMergeAngleDeg', 1),
    (cfg, 'DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG', 2),
]
for s, sym, want in checks:
    got = s.count(sym)
    assert got == want, '[FAIL] symbol %s count=%d expect %d' % (sym, got, want)
    print('[sym] %s x%d' % (sym, got))

# ---------- [10] write all (line endings + BOM restored) ----------
write_text(FRN, frn, frn_crlf, frn_bom)
write_text(CFG, cfg, cfg_crlf, cfg_bom)
write_text(provPath, prov, prov_crlf, prov_bom)
print('=== C2 v32 WRITTEN: FRN(4) + Config(DEFAULT+getter) + ALGO 31->32, eol/bom preserved ===')
