# Virtual-Bank 部署后探活（只读：只发 GET，不写数据）
# 用法: powershell -ExecutionPolicy Bypass -File smoke.ps1 [-ApiPort 8030] [-ClientPort 8040]

param(
    [int]$ApiPort = 8030,
    [int]$ClientPort = 8040,
    [int]$TimeoutSec = 90
)

$ErrorActionPreference = 'SilentlyContinue'
$deadline = (Get-Date).AddSeconds($TimeoutSec)

function Test-Url([string]$url) {
    try {
        $r = Invoke-WebRequest -Uri $url -TimeoutSec 5 -UseBasicParsing -MaximumRedirection 3
        return $r.StatusCode
    } catch {
        return 0
    }
}

Write-Host "等待 Virtual-Bank 就绪，最多 $TimeoutSec 秒 ..."
$api = 0
$web = 0
$ok = $false

while ((Get-Date) -lt $deadline) {
    $api = Test-Url "http://localhost:$ApiPort/api/"
    $web = Test-Url "http://localhost:$ClientPort/"
    $ok = (($api -ge 200) -and ($api -lt 500) -and ($web -ge 200) -and ($web -lt 400))
    if ($ok) { break }
    Start-Sleep -Seconds 2
}

Write-Host ""
Write-Host "API    http://localhost:$ApiPort/api/  ->  $api"
Write-Host "Client http://localhost:$ClientPort/      ->  $web"

if ($ok) {
    Write-Host ""
    Write-Host "[OK] 服务可用，可以开始 sniff / 手工验收。" -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "[FAIL] 服务未就绪，排查顺序：" -ForegroundColor Red
Write-Host "  1) Docker Desktop 是否已启动，docker info 是否有输出"
Write-Host "  2) docker compose ps 容器是否 Up / healthy"
Write-Host "  3) docker compose logs --tail=80 api client"
Write-Host "  4) 8030/8040 是否被占用；Postgres 冲突请用 55432 映射"
exit 1
