# fix_task_timelimit.ps1 — убирает лимит выполнения задачи (72 ч -> без ограничения)
# Запускать ОТ АДМИНИСТРАТОРА. Бэкап не требуется: параметры восстанавливаются этим же скриптом.
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
     -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 3 `
     -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero)
Set-ScheduledTask -TaskName 'XiaoZhi-MCP-Bridge' -Settings $s | Out-Null
$lim = (Get-ScheduledTask -TaskName 'XiaoZhi-MCP-Bridge').Settings.ExecutionTimeLimit
if ($lim -eq 'PT0S') { Write-Host '[ OK ] лимит времени: без ограничения (PT0S)' -ForegroundColor Green }
else { Write-Host ("[FAIL] лимит всё ещё " + $lim) -ForegroundColor Red }