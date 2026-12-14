<#
  tools/optimize_more.ps1
  Разгрузка системы XiaoZhi-PC:
    1) исключения Defender (ускоряет сборку, снижает CPU);
    2) .wslconfig: autoMemoryReclaim (возврат памяти хосту из WSL);
    3) отключение лишних фоновых служб;
    4) выключение «Виджетов» и подсказок.
  Запуск от администратора: powershell -NoProfile -File tools\optimize_more.ps1
  Откат:                    powershell -NoProfile -File tools\optimize_more.ps1 -Rollback
  Бэкап: backups\optimize_more_<ts>.json   Отчёт: logs\optimize_more.out.txt
#>
[CmdletBinding()]
param([switch]$Rollback)

$root='C:\XiaoZhi-PC'; $bkDir=Join-Path $root 'backups'; $logDir=Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $bkDir,$logDir | Out-Null
$report=Join-Path $logDir 'optimize_more.out.txt'
$L=New-Object System.Collections.Generic.List[string]
function Say($m){ $L.Add([string]$m) | Out-Null; Write-Host $m }
$admin=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Say ("== optimize_more {0}  admin={1} ==" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $admin)

$svcDisable=@('ImControllerService','FvSvc','DiagTrack','WerSvc','PcaSvc','TrkWks','DusmSvc','MapsBroker','WMPNetworkSvc','InstallService','stisvc','SysMain')
$svcManual =@('ClickToRunSvc','NvContainerLocalSystem')
$exclPath  ='C:\XiaoZhi-PC'
$wslCfg    =Join-Path $env:USERPROFILE '.wslconfig'
$regTips   ='HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
$regTaskbar='HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced'
$regDsh    ='HKLM:\SOFTWARE\Policies\Microsoft\Dsh'
$tipsKeys  =@('SoftLandingEnabled','SystemPaneSuggestionsEnabled','SubscribedContent-338389Enabled')
$map=@{2='Automatic';3='Manual';4='Disabled'}

function Set-SvcStart($n,$start){
  try { Set-Service -Name $n -StartupType $start -ErrorAction Stop; return $true } catch {}
  try {
    $k="HKLM:\SYSTEM\CurrentControlSet\Services\$n"
    $v = if($start -eq 'Disabled'){4}elseif($start -eq 'Manual'){3}else{2}
    Set-ItemProperty -Path $k -Name Start -Value $v -ErrorAction Stop; return $true
  } catch { return $false }
}

if($Rollback){
  $bk=Get-ChildItem $bkDir -Filter 'optimize_more_*.json' -EA SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if(-not $bk){ Say 'Бэкап не найден.'; $L | Set-Content $report -Encoding UTF8; return }
  $d=Get-Content $bk.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
  Say ("Откат по {0}" -f $bk.Name)
  foreach($p in $d.services.PSObject.Properties){ $ok=Set-SvcStart $p.Name $p.Value; Say ("  {0} -> {1} {2}" -f $p.Name,$p.Value,$(if($ok){''}else{'ОШИБКА'})) }
  if($d.wslconfig -ne $null){ Set-Content -Path $wslCfg -Value $d.wslconfig -Encoding UTF8 -NoNewline; Say '  .wslconfig восстановлен' }
  foreach($p in $d.tips.PSObject.Properties){ if($p.Value -ne $null){ Set-ItemProperty -Path $regTips -Name $p.Name -Value ([int]$p.Value) -EA SilentlyContinue; Say ("  {0} восстановлен" -f $p.Name) } }
  $L | Set-Content $report -Encoding UTF8; Say 'Готово.'; return
}

# ---------- бэкап ----------
$b=[ordered]@{ timestamp=(Get-Date -Format o); services=@{}; wslconfig=$null; tips=@{} }
foreach($n in ($svcDisable + $svcManual)){ $s=Get-Service -Name $n -EA SilentlyContinue; if($s){ $b.services[$n]=$s.StartType.ToString() } }
if(Test-Path $wslCfg){ $b.wslconfig=Get-Content $wslCfg -Raw }
foreach($p in $tipsKeys){ $b.tips[$p]=(Get-ItemProperty $regTips -Name $p -EA SilentlyContinue).$p }
$bkFile=Join-Path $bkDir ("optimize_more_{0}.json" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
($b | ConvertTo-Json -Depth 5) | Set-Content -Path $bkFile -Encoding UTF8
Say ("Бэкап: {0}" -f $bkFile)
if(-not $admin){ Say '!! Не администратор — службы/Defender/политики не применятся.' }

# ---------- 1) Defender ----------
if($admin){
  try { Add-MpPreference -ExclusionPath $exclPath -ErrorAction Stop; Say ("Defender: исключение {0} добавлено" -f $exclPath) }
  catch { Say ("Defender: ОШИБКА {0}" -f $_.Exception.Message) }
}

# ---------- 2) .wslconfig ----------
try {
  $txt = if(Test-Path $wslCfg){ Get-Content $wslCfg -Raw } else { "[wsl2]`r`n" }
  if($txt -notmatch 'autoMemoryReclaim'){
    if($txt -notmatch '\[experimental\]'){ $txt = $txt.TrimEnd() + "`r`n[experimental]`r`nautoMemoryReclaim=gradual`r`nsparseVhd=true`r`n" }
    else { $txt = $txt.TrimEnd() + "`r`nautoMemoryReclaim=gradual`r`n" }
    Set-Content -Path $wslCfg -Value $txt -Encoding UTF8 -NoNewline
    Say '.wslconfig: добавлен autoMemoryReclaim=gradual (память возвращается хосту)'
  } else { Say '.wslconfig: autoMemoryReclaim уже есть' }
} catch { Say (".wslconfig: ОШИБКА {0}" -f $_.Exception.Message) }

# ---------- 3) службы ----------
foreach($n in $svcDisable){
  $s=Get-Service -Name $n -EA SilentlyContinue
  if(-not $s){ Say ("{0}: не найдена" -f $n); continue }
  $was=$s.StartType
  if($s.Status -eq 'Running'){ Stop-Service -Name $n -Force -EA SilentlyContinue }
  $ok=Set-SvcStart $n 'Disabled'
  $now=(Get-Service -Name $n -EA SilentlyContinue).StartType
  Say ("{0}: {1} -> {2}{3}" -f $n,$was,$now,$(if($ok){''}else{'  (ОШИБКА)'}))
}
foreach($n in $svcManual){
  $s=Get-Service -Name $n -EA SilentlyContinue
  if(-not $s){ Say ("{0}: не найдена" -f $n); continue }
  $was=$s.StartType; $ok=Set-SvcStart $n 'Manual'; $now=(Get-Service -Name $n -EA SilentlyContinue).StartType
  Say ("{0}: {1} -> {2}{3}" -f $n,$was,$now,$(if($ok){''}else{'  (ОШИБКА)'}))
}

# ---------- 4) Виджеты и подсказки ----------
try {
  if(-not (Test-Path $regTaskbar)){ New-Item -Path $regTaskbar -Force | Out-Null }
  Set-ItemProperty -Path $regTaskbar -Name TaskbarDa -Value 0 -Type DWord; Say 'Виджеты: кнопка скрыта (TaskbarDa=0)'
  if($admin){ if(-not (Test-Path $regDsh)){ New-Item -Path $regDsh -Force | Out-Null }; Set-ItemProperty -Path $regDsh -Name AllowNewsAndInterests -Value 0 -Type DWord; Say 'Виджеты: политика AllowNewsAndInterests=0' }
  foreach($p in $tipsKeys){ Set-ItemProperty -Path $regTips -Name $p -Value 0 -Type DWord -EA SilentlyContinue }
  Say 'Подсказки/рекомендации Windows: выключены'
} catch { Say ("Виджеты/подсказки: ОШИБКА {0}" -f $_.Exception.Message) }

$L | Set-Content -Path $report -Encoding UTF8
Say 'Готово.'
