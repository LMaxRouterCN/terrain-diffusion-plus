# -*- coding: utf-8 -*-
# build-prep-v35.py: v35 术后全树引用扫描 + 构建/部署情报收集 (2026-12-18 轮340)
# 轮339 手术 ALL GREEN 落盘, 但残留断言只覆盖 FRN/CFG/HP/PROPS 四文件. 编译前补:
#   ① 全仓库 java/properties 扫已删符号引用 (smoothTangentField / tangent_smooth /
#      TangentSmoothFootprintWidths / tangentSmoothFootprintWidths / TANGENT_SMOOTH /
#      channelSlope) —— 测试类或其他类若还引用, 编译必炸, 提前曝光;
#      顺带核对新符号 riverReachSlopeBaselineM 的消费方 (合法 = CFG 定义 x1 + HP x4).
#   ② GOAL-PLAN.md 工作流行提取 (构建命令/部署实例/lab37c 复验/release 流程).
#   ③ tools/lab* 列表 + backup-v35-src 四件确认.
import os
from pathlib import Path

ROOT = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
SKIP_DIRS = {".git", ".gradle", "build", "run", ".agent", "backup-v35-src", "node_modules", "tools"}

BAD = ["smoothTangentField", "tangent_smooth", "TangentSmoothFootprintWidths",
       "tangentSmoothFootprintWidths", "TANGENT_SMOOTH", "channelSlope"]
WATCH = "riverReachSlopeBaselineM"

bad = 0
scanned = 0
watch_hits = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for fn in filenames:
        if not (fn.endswith(".java") or fn.endswith(".properties")):
            continue
        p = Path(dirpath) / fn
        rel = p.relative_to(ROOT)
        scanned += 1
        text = p.read_bytes().decode("utf-8", errors="replace")
        for needle in BAD:
            c = text.count(needle)
            if c:
                bad += 1
                print("FAIL  %s: '%s' x%d (deleted symbol still referenced)" % (rel, needle, c))
        if text.count(WATCH) and fn not in ("TerrainDiffusionConfig.java", "HydrologyProvider.java"):
            watch_hits += 1
            print("info  %s mentions riverReachSlopeBaselineM (unexpected consumer - review)" % rel)
print("scanned %d java/properties files (tools+build+.git pruned); bad=%d watch_extra=%d" % (
    scanned, bad, watch_hits))

# --- GOAL-PLAN.md 工作流行提取 ---
gp = ROOT / "GOAL-PLAN.md"
if gp.exists():
    lines = gp.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
    keys = ("gradle", "构建", "部署", "deploy", "实例", "jar", "验收", "lab37", "钢琴谱", "release", "0.7.")
    print("--- GOAL-PLAN.md 工作流行 (共 %d 行) ---" % len(lines))
    shown = 0
    for i, ln in enumerate(lines, 1):
        low = ln.lower()
        if ln.strip() and any(k in low for k in keys):
            if shown >= 80:
                print("(输出已截断, 上限 80 行)")
                break
            print("%5d: %s" % (i, ln.strip()[:160]))
            shown += 1
else:
    print("WARN  GOAL-PLAN.md not found at repo root")

# --- tools/lab* 与备份完整性 ---
print("--- tools/lab* ---")
for q in sorted((ROOT / "tools").glob("lab*")):
    print("  %-44s %9d bytes" % (q.name, q.stat().st_size))
print("--- backup-v35-src ---")
bk = ROOT / "tools" / "backup-v35-src"
for f in sorted(bk.iterdir()) if bk.is_dir() else []:
    print("  %-44s %9d bytes" % (f.name, f.stat().st_size))

print("SCAN: %s" % ("CLEAN - safe to build" if bad == 0 else "BLOCKED - %d dangling refs, fix before gradle" % bad))