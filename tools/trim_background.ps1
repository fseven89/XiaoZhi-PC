<#
  tools/trim_background.ps1
  Отключает выбранные фоновые службы и убирает автозапуск Edge.
  Запуск (от администратора):  pwsh -NoProfile -File tools\trim_background.ps1
  Откат:                       pwsh -NoProfile -File tools\trim_background.ps1 -Rollback
  Бэкап конфигов:  backups\trim_background_<timestamp>.json
  Отчёт:           logs\trim_background.out.txt
#>
[CmdletBinding()]
param([switch]$Rollback)

$root   = 'C:\XiaoZhi-PC'
$bkDir  = Join-Path $root 'backups'
$logDir = Join-Path $root 'logs'
$svcList = @('GameInputRedistService','GamingServices','GamingServicesNet')
$runKey  = 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run'
New-Item -ItemType Directory -Force -Path $bkDir,$logDir | Out-Null
$report = Join-Path $logDir 'trim_background.out.txt'
$lines  = New-Object System.Collections.Generic.List[string]
function Say($m){ $lines.Add([string]$m) | Out-Null; Write-Host $m }

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Say ("== trim_background {0}  admin={1} ==" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $admin)

if ($Rollback) {
  $bk = Get-ChildItem $bkDir -Filter 'trim_background_*.json' -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $bk) { Say 'Бэкап не найден.'; $lines | Set-Content $report -Encoding UTF8; return }
  $d = Get-Content $bk.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
  Say ("Откат по {0}" -f $bk.Name)
  foreach ($p in $d.services.PSObject.Properties) {
    try { Set-Service -Name $p.Name -StartupType $p.Value.StartType; Say ("  {0} -> {1}" -f $p.Name, $p.Value.StartType) }
    catch { Say ("  {0}: ОШИБКА {1}" -f $p.Name, $_.Exception.Message) }
  }
  if ($d.run) {
    New-ItemProperty -Path $runKey -Name $d.run.Name -Value $d.run.Value -PropertyType String -Force | Out-Null
    Say ("  автозапуск {0} восстановлен" -f $d.run.Name)
  }
  $lines | Set-Content $report -Encoding UTF8
  return
}

# ---- бэкап текущего состояния ----
$b = [ordered]@{ timestamp = (Get-Date -Format o); admin = $admin; services = @{}; run = $null }
foreach ($n in $svcList) {
  $s = Get-Service -Name $n -ErrorAction SilentlyContinue
  if ($s) { $b.services[$n] = @{ StartType = $s.StartType.ToString(); Status = $s.Status.ToString() } }
}
$rp = Get-ItemProperty -Path $runKey -ErrorAction SilentlyContinue
$edgeName = ($rp | Get-Member -MemberType NoteProperty | Where-Object { $_.Name -like 'MicrosoftEdgeAutoLaunch*' }).Name
if ($edgeName) { $b.run = @{ Name = $edgeName; Value = $rp.$edgeName } }
$bkFile = Join-Path $bkDir ("trim_background_{0}.json" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
($b | ConvertTo-Json -Depth 5) | Set-Content -Path $bkFile -Encoding UTF8
Say ("Бэкап: {0}" -f $bkFile)

if (-not $admin) { Say '!! Не администратор — правки служб не применятся.' }

# ---- применение ----
foreach ($n in $svcList) {
  $s = Get-Service -Name $n -ErrorAction SilentlyContinue
  if (-not $s) { Say ("{0}: не найдена" -f $n); continue }
  $was = $s.StartType
  try {
    if ($s.Status -eq 'Running') { Stop-Service -Name $n -Force -ErrorAction SilentlyContinue }
    Set-Service -Name $n -StartupType Disabled -ErrorAction Stop
    Say ("{0}: {1} -> {2}" -f $n, $was, (Get-Service -Name $n).StartType)
  } catch { Say ("{0}: ОШИБКА {1}" -f $n, $_.Exception.Message) }
}

if ($edgeName) {
  try { Remove-ItemProperty -Path $runKey -Name $edgeName -ErrorAction Stop; Say ("автозапуск {0}: удалён" -f $edgeName) }
  catch { Say ("автозапуск: ОШИБКА {0}" -f $_.Exception.Message) }
} else { Say 'автозапуск Edge: не найден' }

$lines | Set-Content $report -Encoding UTF8
Say 'Готово.'
