# -*- coding: utf-8 -*-
# finish-v35.py: GOAL-PLAN v35 施工章 + commit + push (2026-12-18 轮345)
# commit message 走 -F 文件绕过 PowerShell/argv 的中文 GBK 编码层.
# add 范围 = 4 源文件 + GOAL-PLAN.md; 施工脚本不入库(repo 惯例); .agent 记忆文件
# 是否随 commit 由 max 定, 本轮不 add.
import subprocess
from pathlib import Path

ROOT = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
GP = ROOT / "GOAL-PLAN.md"
MSGFILE = Path(r"D:\temp\v35-commitmsg.txt")

SECTION = "\r\n".join([
    "## 2026-12-18 v35 纵剖面根修施工完成(隔板案正修, max 轮306批文)",
    "- 施工: tools/insert-reach-v35.py 外科手术 49 ops 全绿落盘——FRN x15(FRN-1 ts调用+t4c删 / FRN-2 管线重排 P0+基线坡度depth+P1 / FRN-3 相位LOG槽 / FRN-4abc solveWaterLevels freeboardScale参数化+freeboard门 / FRN-5ab channelDepths签名+reachSlope / FRN-6ab channelSlope退役->reachSlope双向走链+stepDistanceM / FRN-7abc 校准javadoc/签名/slope源 / FRN-8 ts方法brace-match删除 / FRN-9/FRN-10 注释语义) + CFG x2(DEFAULT_RIVER_REACH_SLOPE_BASELINE_M=2000f + getter) + HP x9(ALGO 34->35, DFV 10->11, TileKey ts字段原位换rb, 双构造, 读校验/写盘, 路径段-ts->-rb, 注释x2) + PROPS x1(ts键->river.reach_slope_baseline_m, 键数守恒60); 残留断言全绿(reachSlope=5/stepDistanceM=3/freeboardScale=5, tangent词根四文件清零), 原件备份 tools/backup-v35-src/.",
    "- 途中两锚修正: FRN-8前置断言预设ts总数3, 实测2(javadoc不提自己名), preflight-v35.py全场锚预检后改==1; HP-4/5锚凭记忆多写'[v31] three freedoms +'段, 手术fail-safe拦停零落盘, fix-hp45.py实测全文落地修正. 教训: 锚带注释段必须实测全文, 不能凭记忆.",
    "- 构建+部署: build-prep-v35.py 全仓254文件悬空引用零 -> build-deploy-v35.py(env四件套 + :forge:build --offline同步等待) BUILD SUCCESSFUL 42s; 坑: dict(os.environ)拷贝丢大小写不敏感性, 本机路径键实为PATH, KeyError后改探测式(长期记忆145); jar 20261218044850(8200224B)入TEST实例mods, 旧v34(20261217033058)转.bak-v35.",
    "- 施工脚本不入库(repo惯例, v33/v34同款); HydrologyProvider.java.bak-20261217仍挂账待清理; .agent/note.md入库与否仍挂.",
    "- 待验证环: max开游戏生成v35盘 -> lab37c钢琴谱复验(D:\\temp\\lab37c-slice.py, 方波消失=坝灭) -> max游戏内过目(验收锚=纸条).",
    "",
])

MSG = ("v35: 纵剖面根修reachSlope双向河段基线(隔板案正修: channelSlope一步差分退役, "
       "坡度=上下游走链落差/距离+遇湖停+步帽halo约束, 地板5e-5保留; P0/P1双趟管线重排解freeboard自环, "
       "depth读无freeboard的P0剖面; 2026-12-17堰坝案根); ts全链退役(tangent_smooth_footprint_widths: "
       "FRN方法/调用/LOG槽+CFG常量getter+HP字段/构造/读写/路径段+PROPS键, 键数守恒, "
       "river.reach_slope_baseline_m默认2000.0替位); ALGO 34->35 + 盘格式 DFV 10->11(ts段原位换rb段, "
       "旧盘全量重生成); 模板60键; 附GOAL-PLAN v35施工记录")

FILES = [
    "GOAL-PLAN.md",
    "common/src/main/java/com/github/xandergos/terraindiffusionmc/config/TerrainDiffusionConfig.java",
    "common/src/main/java/com/github/xandergos/terraindiffusionmc/hydrology/FluvialRiverNetwork.java",
    "common/src/main/java/com/github/xandergos/terraindiffusionmc/hydrology/HydrologyProvider.java",
    "common/src/main/resources/terrain-diffusion-mc.properties",
]

def run_git(args, timeout=300):
    r = subprocess.run(["git"] + args, cwd=str(ROOT), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return r.returncode, r.stdout.decode("utf-8", errors="replace")

# --- 1. GOAL-PLAN append (尾部锚断言 + CRLF 保真) ---
gp = GP.read_bytes()
assert gp.count("序: 脚本 -> build -> deploy护栏 -> 验证环.".encode("utf-8")) == 1, "GOAL-PLAN tail anchor missing"
if not gp.endswith(b"\n"):
    gp += b"\r\n"
GP.write_bytes(gp + SECTION.encode("utf-8"))
chk = GP.read_bytes()
assert chk.count("纵剖面根修施工完成".encode("utf-8")) == 1
assert chk.count(b"lab37c") >= 1
print("ok  GOAL-PLAN v35 施工章 appended (%d chars)" % len(SECTION))

# --- 2. commit message 文件 (UTF-8 no BOM, 绕过命令行编码层) ---
MSGFILE.write_bytes(MSG.encode("utf-8"))
print("ok  commit msg file %s (%d chars)" % (MSGFILE, len(MSG)))

# --- 3. add + commit ---
rc, out = run_git(["add"] + FILES)
print("git add rc=%d" % rc)
rc, out = run_git(["status", "--short"])
print(out)
rc, out = run_git(["commit", "-F", str(MSGFILE)])
print("git commit rc=%d" % rc)
print("\n".join(out.split("\n")[:3]))
assert rc == 0, "commit failed"
rc, out = run_git(["log", "-1", "--stat"])
print("\n".join(ln for ln in out.split("\n") if ln.strip())[:1200])

# --- 4. push (直连; 失败下轮走 gh-proxy) ---
try:
    rc, out = run_git(["push"], timeout=180)
    print("git push rc=%d" % rc)
    for ln in out.replace("\r", "\n").split("\n"):
        if ln.strip():
            print("  | " + ln[:150])
    if rc != 0:
        print("PUSH FAILED - 下轮走 gh-proxy 重试")
    else:
        print("PUSH OK - v35 全链闭环, 剩游戏内验收")
except subprocess.TimeoutExpired:
    print("git push TIMEOUT(180s) - 下轮走 gh-proxy 重试")