# deploy-v34.ps1 - 部署 v34 jar 到测试实例(带护栏, 防双 jar 共存)。
# 护栏: 旧 jar 存在 + 新 jar 存在 + mods 里活跃 lmaxs jar 恰好 1 个, 三条全过才执行;
#       任一失败立即 exit, 绝不出现"改名失败但新 jar 已拷入"的双 jar 状态。
# 旧 jar 身份: 20261216023926 构建于 12-16 02:40 = v33(扇形河岸修复首验版)。
#             备份名用日期 .bak-1217 零猜测。历史备份 v29/v31/v32/v33 同款命名法。
# 新 jar: buildForgeWindows 产物(2026-12-17 03:30:58, v34, hosts 钉 IP 方案下构建成功)。
# 实例路径来自长期记忆041; 部署流程为战役既定验证环步骤(build→部署→实测→渲染→过目)。

$mods = 'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\mods'
$oldName = 'lmaxs-terrain-diffusion-fork-230.1.6.0+1.20.1+forge-20261216023926.jar'
$old = Join-Path $mods $oldName
$new = 'D:\Documents\mcmod\LMaxs Terrain Diffusion fork\versions\1.20.1\forge\build\libs\lmaxs-terrain-diffusion-fork-230.1.6.0+1.20.1+forge-20261217033058.jar'

if (-not (Test-Path -LiteralPath $old)) { Write-Output "[FAIL] old jar not found"; exit 1 }
if (-not (Test-Path -LiteralPath $new)) { Write-Output "[FAIL] new jar not found"; exit 1 }

# 活跃 jar 计数(排除 .bak* 备份), 必须恰好 1 个(就是 $old)
$active = @(Get-ChildItem -LiteralPath $mods -Filter 'lmaxs*jar' | Where-Object { $_.Name -notmatch '\.bak' })
if ($active.Count -ne 1) {
    Write-Output ("[FAIL] expected 1 active lmaxs jar, found " + $active.Count + ": " + ($active.Name -join ', '))
    exit 1
}
if ($active[0].Name -ne $oldName) {
    Write-Output ("[FAIL] active jar mismatch: " + $active[0].Name)
    exit 1
}

# 旧 jar 改名备份(失败=文件被占用等, 中止)
try {
    Rename-Item -LiteralPath $old -NewName ($oldName + '.bak-1217') -ErrorAction Stop
} catch {
    Write-Output ("[FAIL] rename old jar: " + $_.Exception.Message)
    exit 1
}

# 新 jar 拷入(失败则中止, 此时 mods 无活跃 jar, 状态可回退: 把备份名改回去)
Copy-Item -LiteralPath $new -Destination $mods -ErrorAction Stop

Write-Output "[ok] deployed, current lmaxs jars:"
Get-ChildItem -LiteralPath $mods -Filter 'lmaxs*' | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize | Out-String -Width 130