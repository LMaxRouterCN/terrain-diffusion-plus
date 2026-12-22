# pin-hosts-v34.ps1 - hosts 临时钉 IP + 跑 v34 构建 + finally 自动回退。
# 背景(2026-12-17): OS 级 DNS 间歇死(路由器 192.168.2.1 抽风, ~50% UnknownHost),
#   gradle 插件解析(mixin 0.7-SNAPSHOT)两次死于此; 用 DoH 真 IP 预填 hosts 绕开抽风。
# 战术复用[长期记忆: 112] (12-11 v26 实证): DoH->hosts 预填->构建->finally 回退;
#   这些 maven 域挂 Cloudflare, 只吃 DNS 抽风不吃 SNI 阻断, hosts 有效。
# IP 来源: DoH(doh.pub) A 记录(2026-12-17), 均 Cloudflare anycast。
# 回退 = 备份整文件字节级还原, 不逐行改写, 消除编码/行尾风险。

$hostsPath = 'C:\Windows\System32\drivers\etc\hosts'
$backup    = 'C:\Windows\System32\drivers\etc\hosts.bak-tdv34'

try {
    # 1) 备份(仅首次, 保留最原始版本)
    if (-not (Test-Path -LiteralPath $backup)) {
        Copy-Item -LiteralPath $hostsPath -Destination $backup
        Write-Output '[ok] hosts backed up'
    }
    # 2) 追加钉行(已有标记=重入, 跳过防重复; 前置换行防 glue 到原末行)
    $raw = Get-Content -LiteralPath $hostsPath -Raw
    if ($raw -notmatch 'TD-PIN-v34') {
        $pins = @(
            '# TD-PIN-v34 (temp, auto-rollback)',
            '104.16.72.101 plugins.gradle.org',
            '104.21.58.163 maven.minecraftforge.net',
            '172.67.151.177 maven.fabricmc.net',
            '104.26.2.187 repo.spongepowered.org'
        )
        Add-Content -LiteralPath $hostsPath -Value ([Environment]::NewLine + ($pins -join [Environment]::NewLine))
        Write-Output '[ok] hosts pinned (4 domains)'
    } else {
        Write-Output '[warn] pin already present, skip add'
    }
    # 3) 刷新 DNS 缓存并验证(hosts 应优先于路由器 DNS; 单域失败不致命, 打印供判读)
    ipconfig /flushdns | Out-Null
    foreach ($d in @('plugins.gradle.org','maven.minecraftforge.net','maven.fabricmc.net','repo.spongepowered.org')) {
        try {
            $ips = ([System.Net.Dns]::GetHostAddresses($d) | ForEach-Object { $_.IPAddressToString }) -join ' '
            Write-Output ('resolve ' + $d + ' -> ' + $ips)
        } catch {
            Write-Output ('resolve ' + $d + ' ERR ' + $_.Exception.Message)
        }
    }
    # 4) 构建(嵌套 powershell 跑 build-v34.ps1, 内部 exit 码透传 $LASTEXITCODE)
    & powershell -NoProfile -File 'D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\build-v34.ps1'
    Write-Output ('build exit code: ' + $LASTEXITCODE)
} finally {
    # 5) 回退: 备份整文件还原 + 清缓存(任何失败路径都走这里)
    if (Test-Path -LiteralPath $backup) {
        Copy-Item -LiteralPath $backup -Destination $hostsPath -Force
        ipconfig /flushdns | Out-Null
        Write-Output '[ok] hosts restored from backup, dns flushed'
    }
}