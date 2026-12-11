# disable_unneeded.ps1 — отключение мусорных служб и задач автозагрузки (обратимо: Manual/Enabled)
# Запуск: от админа. Требует PowerShell 5.1+.
# Что делает: для каждой службы/задачи из списка — если существует и не уже отключена,
# ставит StartupType=Manual (службы) / Disables (задачи) и пишет отчёт в backups\.
# Ничего не удаляет. Повторный запуск безопасен (идемпотентен).

$ErrorActionPreference = 'Continue'
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'
$reportPath = "C:\XiaoZhi-PC\backups\disable_unneeded_report_$ts.txt"

# --- Службы: отключить (Manual) ---
$services = @(
    'schedul2',            # Acronis Scheduler2
    'MSSQL$BARTENDER',     # SQL Server (BARTENDER)
    'SQLAGENT$BARTENDER',  # Агент SQL Server (BARTENDER)
    'SQLWriter',           # SQL Server VSS Writer
    'RvControlSvc',        # Radmin VPN (служба вернулась после 10.12)
    'LenovoVantageService',
    'SUService',           # Lenovo System Update
    'LSBUpdater',          # Lenovo Service Bridge (через задачу, см. ниже)
    'gupdate',             # Google Update
    'gupdatem',            # Google Update (монитор)
    'Steam Client Service',
    'Bonjour Service'
)

# --- Задачи: отключить ---
$tasks = @(
    '\CCleanerSkipUAC',
    '\Driver Booster Scheduler',
    '\Driver Booster SkipUAC (justm)',
    '\Driver Booster Update',
    '\QuickCPUx64',
    '\MSIAfterburner',
    '\DockerPullIDF',
    '\Обновление Браузера Яндекс',
    '\Lenovo MigrationAssistant start event task',
    '\LenovoSystemUpdateAddin_WeeklyTask',
    '\Lenovo.Vantage.SmartPerformance.MonthlyReport',
    '\LenovoVantageService',
    '\LenovoLegionToolkit_Autorun_6efcc882-924c-4cbc-8fec-f45c25696f98'
)

$report = @()
$report += "Отчёт disable_unneeded.ps1 — $ts"
$report += "Режим: только отключение (Manual/Disabled), удаление запрещено."

# Проверка прав админа
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    $report += "ОШИБКА: нет прав администратора. Запусти от админа."
    $report | Out-File $reportPath -Encoding utf8
    Write-Host $report[-1]
    exit 1
}

foreach ($svc in $services) {
    $s = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if (-not $s) { $report += "СЛУЖБА НЕТ: $svc"; continue }
    if ($s.StartType -eq 'Manual' -or $s.StartType -eq 'Disabled') {
        $report += "СЛУЖБА УЖЕ ОТКЛ: $svc ($($s.StartType))"
        continue
    }
    try {
        Stop-Service -Name $svc -Force -ErrorAction SilentlyContinue
        Set-Service -Name $svc -StartupType Manual
        $report += "СЛУЖБА ОТКЛ: $svc (было $($s.StartType) -> Manual)"
    } catch {
        $report += "СЛУЖБА ОШИБКА: $svc — $($_.Exception.Message)"
    }
}

foreach ($t in $tasks) {
    $task = Get-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue
    if (-not $task) {
        #尝试 по displayName (для задач с кириллицей/Spaces путь может отличаться)
        $task = Get-ScheduledTask | Where-Object { $_.TaskName -eq $t -or $_.DisplayName -eq $t } | Select-Object -First 1
    }
    if (-not $task) { $report += "ЗАДАЧА НЕТ: $t"; continue }
    if ($task.State -eq 'Disabled') { $report += "ЗАДАЧА УЖЕ ОТКЛ: $t"; continue }
    try {
        Disable-ScheduledTask -TaskName $task.TaskName -TaskPath $task.TaskPath | Out-Null
        $report += "ЗАДАЧА ОТКЛ: $($task.TaskPath)$($task.TaskName)"
    } catch {
        $report += "ЗАДАЧА ОШИБКА: $t — $($_.Exception.Message)"
    }
}

$report += ""
$report += "Итого: служб обработано $($services.Count), задач $($tasks.Count)."
$report += "Откат: для службы — Set-Service -Name <имя> -StartupType Automatic; для задачи — Enable-ScheduledTask."
$report += "Перезагрузка не обязательна, но рекомендована после чистки."

$report | Out-File $reportPath -Encoding utf8
$report | ForEach-Object { Write-Host $_ }
Write-Host ""
Write-Host "Отчёт: $reportPath"