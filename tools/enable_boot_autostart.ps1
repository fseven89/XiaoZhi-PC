#Requires -RunAsAdministrator
<#
enable_boot_autostart.ps1 — включает автозапуск контура XiaoZhi-PC БЕЗ входа пользователя.
Зачем: сейчас триггер задачи — «при входе». Если ПК завис/перезагрузился, пока вас нет дома,
контур не поднимается и Джонни теряет все инструменты ПК (инцидент 05.12: 25 часов простоя).

Что делает:
  1) бэкапит текущее определение задачи в $env:TEMP;
  2) добавляет триггер «при запуске системы» (сохраняя «при входе»);
  3) переводит задачу в режим «выполнять вне зависимости от входа пользователя»:
       - по умолчанию — S4U (без пароля: локальные ресурсы, .env читается как обычно);
       - с ключом -WithPassword — спрашивает пароль и использует его (максимальная совместимость:
         доступен DPAPI-сейф и сетевые учётные данные);
  4) по ключу -SetAutoReboot ставит AutoReboot=1 (перезагрузка после BSOD автоматически).
  5) проверяет результат тестовым пуском задачи (лок не даст дублей).

Запуск (обязательно от имени администратора):
  .\tools\enable_boot_autostart.ps1
  .\tools\enable_boot_autostart.ps1 -WithPassword
  .\tools\enable_boot_autostart.ps1 -WithPassword -SetAutoReboot
Откат: -Revert (вернёт XML-определение из бэкапа).
#>
param(
    [switch]$WithPassword,
    [switch]$SetAutoReboot,
    [switch]$Revert
)

$ErrorActionPreference = 'Stop'
$taskName = 'XiaoZhi-MCP-Bridge'
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupPath = Join-Path $env:TEMP "XiaoZhi-MCP-Bridge_$stamp.xml"

function Step($text) { Write-Host ("[ * ] " + $text) -ForegroundColor Cyan }
function Ok($text)   { Write-Host ("[ OK ] " + $text) -ForegroundColor Green }
function Warn($text) { Write-Host ("[WARN] " + $text) -ForegroundColor Yellow }
function Fail($text) { Write-Host ("[FAIL] " + $text) -ForegroundColor Red }

# --- контроль прав ---
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Fail 'Нужны права администратора. Запустите PowerShell от имени администратора.'; exit 1 }

$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if (-not $task) { Fail "Задача $taskName не найдена."; exit 1 }

# --- откат ---
if ($Revert) {
    $latest = Get-ChildItem $env:TEMP -Filter 'XiaoZhi-MCP-Bridge_*.xml' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $latest) { Fail 'Бэкап задачи не найден в $env:TEMP'; exit 1 }
    Step "Восстанавливаю задачу из $($latest.Name)"
    schtasks /create /tn $taskName /xml $latest.FullName /f | Out-Null
    Ok 'Задача восстановлена из бэкапа.'
    Get-ScheduledTask -TaskName $taskName | Select-Object TaskName,State | Format-Table -AutoSize | Out-String -Width 50
    exit 0
}

# --- бэкап ---
Step "Бэкап текущего определения -> $backupPath"
schtasks /query /tn $taskName /xml | Out-File -FilePath $backupPath -Encoding utf8
Ok "Бэкап сохранён ($((Get-Item $backupPath).Length) байт)"

# --- триггеры ---
$triggers = @($task.Triggers)
$hasStartup = $false
foreach ($t in $triggers) { if ($t.CimClass.CimClassName -eq 'MSFT_TaskBootTrigger') { $hasStartup = $true } }
if (-not $hasStartup) { $triggers += (New-ScheduledTaskTrigger -AtStartup); Ok 'Добавлен триггер «при запуске системы»' }
else { Warn 'Триггер «при запуске системы» уже есть' }

# --- принципал ---
if ($WithPassword) {
    Step 'Введите пароль учётной записи justm (он сохранится в защищённом хранилище планировщика)'
    $cred = Get-Credential -UserName 'justm' -Message 'Пароль пользователя justm для задачи XiaoZhi-MCP-Bridge'
    $principal = New-ScheduledTaskPrincipal -UserId $cred.UserName -LogonType Password -RunLevel Limited
    $plain = $cred.GetNetworkCredential().Password
    Set-ScheduledTask -TaskName $taskName -Trigger $triggers -Principal $principal -User $cred.UserName -Password $plain | Out-Null
    Ok 'Принципал: «выполнять вне зависимости от входа», с паролем (DPAPI и сеть доступны)'
    $plain = $null
} else {
    $principal = New-ScheduledTaskPrincipal -UserId 'justm' -LogonType S4U -RunLevel Limited
    Set-ScheduledTask -TaskName $taskName -Trigger $triggers -Principal $principal | Out-Null
    Ok 'Принципал: «выполнять вне зависимости от входа», S4U (без пароля)'
    Warn 'В S4U недоступен DPAPI-сейф — это нормально: секреты берутся из .env (приоритет .env сохранён).'
}

# --- настройки задачи ---
# ExecutionTimeLimit = [TimeSpan]::Zero → PT0S, то есть БЕЗ ограничения по времени.
# Без этого параметра Windows ставит умолчание 72 часа и убивает сторожа каждые 3 суток.
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) `
    -ExecutionTimeLimit ([TimeSpan]::Zero)
Set-ScheduledTask -TaskName $taskName -Settings $settings | Out-Null
Ok 'Настройки: без лимита времени, не останавливать на батарее, до 3 перезапусков через 5 мин, дубли исключены'

# --- AutoReboot (по желанию) ---
if ($SetAutoReboot) {
    Step 'Ставлю AutoReboot=1 (автоперезагрузка после BSOD)'
    Set-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl' -Name AutoReboot -Value 1 -Type DWord
    Ok 'AutoReboot=1'
}

# --- проверка результата ---
Write-Host ''
Step 'Итоговая конфигурация'
$after = Get-ScheduledTask -TaskName $taskName
foreach ($t in $after.Triggers) { Write-Host ('   триггер: ' + $t.CimClass.CimClassName + ' | Enabled=' + $t.Enabled) }
$after.Principal | Select-Object UserId,LogonType,RunLevel | Format-List | Out-String | Write-Host
Write-Host ('   состояние: ' + $after.State)
$lim = $after.Settings.ExecutionTimeLimit
if ($lim -eq 'PT0S') { Write-Host '   лимит времени: без ограничения (PT0S)' -ForegroundColor Green }
else { Warn ('лимит времени: ' + $lim + ' — должно быть PT0S (без ограничения)!') }

Step 'Тестовый пуск (дублей не будет: работает файловый лок и IgnoreNew)'
Start-ScheduledTask -TaskName $taskName
Start-Sleep -Seconds 8
$info = Get-ScheduledTaskInfo -TaskName $taskName
Write-Host ('   LastTaskResult: ' + $info.LastTaskResult)
$guard = Join-Path 'C:\XiaoZhi-PC\logs' 'watchdog_guard.log'
if (Test-Path $guard) {
    Write-Host '   последние строки лока:'
    Get-Content $guard -Tail 2 | ForEach-Object { Write-Host ('     ' + $_) }
}
Write-Host ''
Ok "Готово. Бэкап: $backupPath"
Write-Host 'Проверка сценария: перезагрузить ПК и НЕ входить в систему — через 2-3 минуты' -ForegroundColor Gray
Write-Host 'в облаке должен появиться пульс (GET /sbge-status -> ONLINE).' -ForegroundColor Gray
