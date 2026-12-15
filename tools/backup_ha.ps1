# tools/backup_ha.ps1 - резервная копия конфигурации Home Assistant в backups\ha\
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File C:\XiaoZhi-PC\tools\backup_ha.ps1
param([int]$Keep = 10)
$ErrorActionPreference = 'Stop'
$base  = 'C:\XiaoZhi-PC'
$src   = Join-Path $base 'ha-config'
$dst   = Join-Path $base 'backups\ha'
New-Item -ItemType Directory -Force -Path $dst | Out-Null
$ts    = Get-Date -Format 'yyyyMMdd_HHmmss'
$zip   = Join-Path $dst "ha-config_$ts.zip"
$stage = Join-Path $env:TEMP "ha_bk_$ts"
$root  = Join-Path $stage 'ha-config'
New-Item -ItemType Directory -Force -Path $root | Out-Null

$skipDir = '^(\.cache|\.cloud|backups|__pycache__|deps)[\\/]'
$count = 0
Get-ChildItem $src -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
    $rel = $_.FullName.Substring($src.Length + 1)
    if ($rel -match $skipDir) { return }
    if ($_.Name -match '\.corrupt') { return }
    if ($_.Name -match '\.db(-wal|-shm)?$') { return }
    if ($_.Name -like 'home-assistant.log*') { return }
    if ($_.Length -gt 2MB) { return }
    $t = Join-Path $root $rel
    New-Item -ItemType Directory -Force -Path (Split-Path $t) | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $t -Force
    $script:count++
}
Compress-Archive -Path $root -DestinationPath $zip -Force
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem $dst -Filter 'ha-config_*.zip' | Sort-Object LastWriteTime -Descending | Select-Object -Skip $Keep | Remove-Item -Force -ErrorAction SilentlyContinue
$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host ("[HA-backup] {0}  файлов={1}  {2} МБ" -f (Split-Path $zip -Leaf), $count, $mb)