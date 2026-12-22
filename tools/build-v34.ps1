# build-v34.ps1 - 构建 v34 中心线样条平滑 jar。
# 背景: exec 通道对 cmd 块内逐行解析, 只有带指令前缀的行是指令,
#      其余行整行被当指令名报"未知指令"; 且多条独立 exec 间会话状态不保证延续。
#      故将 env 四件套 + Set-Location + gradlew 全部固化进本脚本, 用 powershell -File 一次跑完
#      (顺带绕开记忆009的 -Command 双引号 $ 插值坑: -File 直接读文件, 无插值层)。
# 构建配方来自长期记忆045: -p versions\1.20.1 姿势 + fork 根 wrapper + env 四件套。
# 输出纪律(记忆025): gradle 全量日志落盘 D:\temp, 回执只显示尾部, 防洪水。

$env:TD_MIRROR='1'
$env:GRADLE_USER_HOME='F:\MOVED\.gradle'
$env:JAVA_HOME='E:\Java\Zulu\zulu-17'
$env:TEMP='D:\temp'
$env:TMP='D:\temp'
Set-Location 'D:\Documents\mcmod\LMaxs Terrain Diffusion fork'

$log = 'D:\temp\build-v34.log'
# & 调用 + 全量重定向(含stderr), 2>&1 必须放重定向链里
& .\gradlew.bat -p versions\1.20.1 buildForgeWindows --console=plain > $log 2>&1
$code = $LASTEXITCODE
Write-Output ("gradle exit code: " + $code)

if ($code -ne 0) {
    Write-Output "=== FAILED, tail 80 lines ==="
    Get-Content $log -Tail 80
    exit $code
}

# 双验证(记忆081): 退出码 + BUILD SUCCESSFUL 文本, 两者齐备才算绿
$ok = Select-String -Path $log -Pattern 'BUILD SUCCESSFUL' -SimpleMatch
if (-not $ok) {
    Write-Output "=== exit=0 but BUILD SUCCESSFUL text missing, tail 40 lines ==="
    Get-Content $log -Tail 40
    exit 2
}

Write-Output "=== BUILD SUCCESSFUL, tail 12 lines ==="
Get-Content $log -Tail 12