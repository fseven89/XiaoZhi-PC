#Requires -RunAsAdministrator
<#
stabilize_host.ps1 — приведение хоста и Docker в предсказуемое состояние.
Запускать ОТ АДМИНИСТРАТОРА. Всё обратимо, разрушительное — только по явным ключам.

По умолчанию (без ключей) делает ТОЛЬКО безопасное:
  1) CrashDumpEnabled = 3 (малый дамп: сохраняется надёжно, даёт код и список драйверов);
  2) AutoReboot = 1 (после BSOD машина возвращается сама, а не ждёт владельца);
  3) быстрая загрузка off (powercfg /h off) — убирает гибридную гибернацию,
     заодно освобождает hiberfil.sys (~12 ГБ);
  4) печатает отчёт: SMART (если доступен), состояние драйверов-фильтров, место на диске.

Ключи:
  -WhatIfOnly            ничего не менять, только показать план
  -DisableRadmin         выключить Radmin VPN (RvControlSvc + драйвер RvNetMP60) — ранее уже
                         отключался как мера против BSOD, затем вернулся
  -EnableRadmin          вернуть Radmin VPN
  -DisableDaemonTools    выключить драйвер Xvdd (виртуальный SCSI от DAEMON Tools)
  -EnableDaemonTools     вернуть Xvdd
  -DockerManual          убрать Docker Desktop из автозапуска (запуск вручную) — меньше нагрузка,
                         пока не проверена память
  -RestoreDocker         вернуть Docker Desktop в автозапуск
  -PruneDockerImages     УДАЛИТЬ неиспользуемые образы (IDF ~12.8 ГБ, playwright 1.44 ГБ, alpine)
  -CompactVhdx           сжать файл диска Docker после остановки: docker_data.vhdx (~21 ГБ)
#>
param(
    [switch]$WhatIfOnly,
    [switch]$DisableRadmin,
    [switch]$EnableRadmin,
    [switch]$DisableDaemonTools,
    [switch]$EnableDaemonTools,
    [switch]$DockerManual,
    [switch]$RestoreDocker,
    [switch]$PruneDockerImages,
    [switch]$CompactVhdx
)

$ErrorActionPreference = 'Continue'
function Step($t) { Write-Host ("[ * ] " + $t) -ForegroundColor Cyan }
function Ok($t)   { Write-Host ("[ OK ] " + $t) -ForegroundColor Green }
function Warn($t) { Write-Host ("[WARN] " + $t) -ForegroundColor Yellow }
function Do($t)   { if ($WhatIfOnly) { Write-Host ("[план] " + $t) -ForegroundColor DarkGray; return $false } ; return $true }

$cc = 'HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl'

Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  ЛЕЧЕНИЕ ХОСТА И DOCKER — XiaoZhi-PC' -ForegroundColor Cyan
if ($WhatIfOnly) { Write-Host '  РЕЖИМ: только план, изменений не будет' -ForegroundColor Yellow }
Write-Host '============================================================' -ForegroundColor Cyan

# --- 1. Дамп и автоперезагрузка ---
$cur = Get-ItemProperty $cc
Step ("Сейчас: AutoReboot=$($cur.AutoReboot), CrashDumpEnabled=$($cur.CrashDumpEnabled)")
if (Do 'CrashDumpEnabled = 3 (малый дамп)') {
    Set-ItemProperty $cc -Name CrashDumpEnabled -Value 3 -Type DWord
    Ok 'CrashDumpEnabled = 3 (малый дамп будет сохраняться надёжнее крупного)'
}
if (Do 'AutoReboot = 1') {
    Set-ItemProperty $cc -Name AutoReboot -Value 1 -Type DWord
    Ok 'AutoReboot = 1 (после BSOD машина вернётся сама)'
}

# --- 2. Быстрая загрузка и гибернация ---
$hb = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -ErrorAction SilentlyContinue).HiberbootEnabled
Step ("Сейчас: HiberbootEnabled=$hb (быстрая загрузка)")
if ($hb -ne 0 -and (Do 'powercfg /h off (быстрая загрузка и гибернация off)')) {
    powercfg /h off | Out-Null
    Ok 'Быстрая загрузка выключена; hiberfil.sys освобождён'
}

# --- 3. Radmin VPN ---
if ($DisableRadmin -and (Do 'выключить Radmin VPN (служба + драйвер)')) {
    try { Stop-Service RvControlSvc -Force -ErrorAction SilentlyContinue; Set-Service RvControlSvc -StartupType Disabled; Ok 'Служба RvControlSvc остановлена и отключена' } catch { Warn ('RvControlSvc: ' + $_.Exception.Message) }
    try { Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\RvNetMP60' -Name Start -Value 4 -Type DWord; Ok 'Драйвер RvNetMP60 переведён в отключённый (Start=4), применится после перезагрузки' } catch { Warn ('RvNetMP60: ' + $_.Exception.Message) }
}
if ($EnableRadmin -and (Do 'вернуть Radmin VPN')) {
    try { Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\RvNetMP60' -Name Start -Value 3 -Type DWord; Set-Service RvControlSvc -StartupType Automatic; Start-Service RvControlSvc; Ok 'Radmin VPN возвращён' } catch { Warn ('Radmin: ' + $_.Exception.Message) }
}

# --- 4. DAEMON Tools (Xvdd) ---
if ($DisableDaemonTools -and (Do 'выключить драйвер Xvdd (DAEMON Tools)')) {
    try { Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\Xvdd' -Name Start -Value 4 -Type DWord; Ok 'Xvdd -> отключён (Start=4), применится после перезагрузки' } catch { Warn ('Xvdd: ' + $_.Exception.Message) }
}
if ($EnableDaemonTools -and (Do 'вернуть Xvdd')) {
    try { Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\Xvdd' -Name Start -Value 3 -Type DWord; Ok 'Xvdd возвращён' } catch { Warn ('Xvdd: ' + $_.Exception.Message) }
}

# --- 5. Автозапуск Docker ---
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$ddPath = 'C:\Users\justm\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe'
if ($DockerManual -and (Do 'убрать Docker Desktop из автозапуска')) {
    Remove-ItemProperty -Path $runKey -Name 'Docker Desktop' -ErrorAction SilentlyContinue
    Ok 'Docker Desktop убран из автозапуска (запускать вручную или сторожем по требованию)'
}
if ($RestoreDocker -and (Do 'вернуть Docker Desktop в автозапуск')) {
    New-ItemProperty -Path $runKey -Name 'Docker Desktop' -Value $ddPath -PropertyType String -Force | Out-Null
    Ok 'Docker Desktop возвращён в автозапуск'
}

# --- 6. Чистка образов Docker ---
if ($PruneDockerImages -and (Do 'удалить неиспользуемые образы Docker')) {
    Write-Host 'Будут удалены образы, не используемые контейнерами:' -ForegroundColor Yellow
    docker images --format '   {{.Repository}}:{{.Tag}} — {{.Size}}' | Out-String | Write-Host
    docker image prune -a -f | Write-Host
    Ok 'Неиспользуемые образы удалены (IDF-образ при необходимости скачается заново)'
}

# --- 7. Сжатие vhdx Docker ---
if ($CompactVhdx -and (Do 'сжать диск Docker (docker_data.vhdx)')) {
    $vhdx = Get-ChildItem "$env:LOCALAPPDATA\Docker\wsl" -Recurse -Filter *.vhdx -ErrorAction SilentlyContinue | Sort-Object Length -Desc | Select-Object -First 1
    if (-not $vhdx) { Warn 'vhdx не найден' }
    else {
        $before = [math]::Round($vhdx.Length / 1GB, 2)
        Step ("Останавливаю Docker Desktop и WSL... (файл сейчас $before ГБ)")
        Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 5
        wsl --shutdown | Out-Null
        Start-Sleep -Seconds 5
        $dp = @"
select vdisk file="$($vhdx.FullName)"
attach vdisk readonly
compact vdisk
detach vdisk
exit
"@
        $tmp = Join-Path $env:TEMP 'compact_vhdx.txt'
        Set-Content -Path $tmp -Value $dp -Encoding ASCII
        diskpart /s $tmp | Out-Null
        Remove-Item $tmp -Force -ErrorAction SilentlyContinue
        $after = [math]::Round((Get-Item $vhdx.FullName).Length / 1GB, 2)
        Ok ("Сжатие выполнено: $before ГБ -> $after ГБ (освобождено " + [math]::Round($before - $after, 2) + ' ГБ)')
    }
}

# --- 8. Отчёт ---
Write-Host ''
Write-Host '--- ОТЧЁТ ---' -ForegroundColor Cyan
$cc2 = Get-ItemProperty $cc
Write-Host ("Дамп: CrashDumpEnabled={0}, AutoReboot={1}, MinidumpDir={2}" -f $cc2.CrashDumpEnabled, $cc2.AutoReboot, $cc2.MinidumpDir)
$hb2 = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -ErrorAction SilentlyContinue).HiberbootEnabled
Write-Host ("Быстрая загрузка: HiberbootEnabled={0}" -f $hb2)
foreach ($svc in 'RvControlSvc') {
    $s = Get-Service $svc -ErrorAction SilentlyContinue
    if ($s) { Write-Host ("Служба {0}: {1} / {2}" -f $svc, $s.Status, $s.StartType) }
}
foreach ($drv in 'RvNetMP60', 'Xvdd') {
    $v = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$drv" -Name Start -ErrorAction SilentlyContinue).Start
    if ($null -ne $v) { Write-Host ("Драйвер {0}: Start={1} (4 = отключён)" -f $drv, $v) }
}
$run = (Get-ItemProperty $runKey -Name 'Docker Desktop' -ErrorAction SilentlyContinue).'Docker Desktop'
if ($run) { Write-Host "Автозапуск Docker Desktop: включён" } else { Write-Host "Автозапуск Docker Desktop: выключен" }
try { Get-PhysicalDisk | Get-StorageReliabilityCounter -ErrorAction Stop | Select-Object DeviceId,Temperature,ReadErrorsTotal,WriteErrorsTotal | Format-Table -AutoSize | Out-String | Write-Host } catch { Warn 'SMART недоступен' }
Get-PSDrive C | ForEach-Object { Write-Host ("Диск C: свободно {0} ГБ" -f [math]::Round($_.Free / 1GB, 1)) }
Write-Host ''
Write-Host 'Помните: это гигиена, а не причина. Корень — память: нужен MemTest86 (4+ прохода).' -ForegroundColor Yellow
