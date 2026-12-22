# -*- coding: utf-8 -*-
# build-deploy-v35.py: v35 构建+部署 (2026-12-18 轮342)
# 轮341 版死在编辑残留行 "raise SystemLibs := ..." (语法炸, 构建未跑盘未动).
# 本版修正: ①删残留行 ②部署顺序理顺 = 旧 live jar 全部转 .bak-v35 后
# copy 新 jar (不是备份完就拦停). 配方 = 记忆45/121: env四件套 +
# gradlew -p versions\1.20.1 :forge:build --offline, 时长 35-50s 同步等待.
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
LIBS = ROOT / "versions" / "1.20.1" / "forge" / "build" / "libs"
MODS = Path(r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\mods")

# --- 1. 构建: env 四件套 + 同步等待 (配方=记忆45/121/112) ---
env = dict(os.environ)
env["TD_MIRROR"] = "1"
env["GRADLE_USER_HOME"] = r"F:\MOVED\.gradle"
env["JAVA_HOME"] = r"E:\Java\Zulu\zulu-17"
env["TEMP"] = env["TMP"] = r"D:\temp"
# dict(os.environ) 后键名大小写敏感 (os.environ 本身不敏感), 探测实际键名再改
if "Path" in env:
    env["Path"] = env["JAVA_HOME"] + "\\bin;" + env["Path"]
elif "PATH" in env:
    env["PATH"] = env["JAVA_HOME"] + "\\bin;" + env["PATH"]
else:
    env["Path"] = env["JAVA_HOME"] + "\\bin;"

cmd = [str(ROOT / "gradlew.bat"), "-p", str(ROOT / "versions" / "1.20.1"),
       ":forge:build", "--console=plain", "--offline"]
print("BUILD: %s" % " ".join(cmd))
t0 = time.time()
r = subprocess.run(cmd, cwd=str(ROOT), env=env,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1500)
out = r.stdout.decode("utf-8", errors="replace")
(Path(r"D:\temp") / "v35-build.log").write_bytes(out.encode("utf-8"))
print("exit=%d elapsed=%.1fs log=D:\\temp\\v35-build.log" % (r.returncode, time.time() - t0))
tail = [ln for ln in out.split("\n") if ln.strip()][-15:]
for ln in tail:
    print("  | " + ln[:150])
if r.returncode != 0:
    raise SystemExit("BUILD FAILED - read D:\\temp\\v35-build.log")

# --- 2. 找新 jar: 精确前缀过滤 + mtime 晚于构建起点 (禁宽匹配, 记忆123部署坑) ---
jars = [p for p in LIBS.glob("lmaxs-terrain-diffusion-fork-*.jar") if p.stat().st_mtime > t0]
if not jars:
    # 没抓到 mtime 过滤的兜底: 列出 libs 全量现状供诊断
    print("WARN no mtime-new jar; libs listing:")
    for p in sorted(LIBS.glob("lmaxs-terrain-diffusion-fork-*.jar")):
        print("  %s %9d bytes mtime=%d" % (p.name, p.stat().st_size, int(p.stat().st_mtime)))
    raise SystemExit("NO NEW JAR - check listing above")
if len(jars) > 1:
    jars.sort(key=lambda p: p.stat().st_mtime)
    print("WARN multiple new jars, newest kept: %s" % ", ".join(p.name for p in jars))
jar = jars[-1]
print("NEW JAR: %s (%d bytes)" % (jar.name, jar.stat().st_size))

# --- 3. 部署: TEST 实例 mods, 旧 live 全部转 .bak-v35, 再 copy 新 jar ---
if not MODS.is_dir():
    raise SystemExit("FATAL: TEST mods dir not found: %s" % MODS)
live = [p for p in MODS.iterdir()
        if p.name.startswith("lmaxs-terrain-diffusion-fork") and p.suffix == ".jar"]
for old in live:
    bak = old.with_name(old.name + ".bak-v35")
    if bak.exists():
        bak.unlink()
    old.rename(bak)
    print("  bak: %s -> %s" % (old.name, bak.name))
dest = MODS / jar.name
shutil.copyfile(str(jar), str(dest))
got = dest.stat().st_size
assert got == jar.stat().st_size, "copy size mismatch: %d != %d" % (got, jar.stat().st_size)
print("DEPLOYED: %s (%d bytes)" % (dest.name, got))
print("BUILD+DEPLOY OK")