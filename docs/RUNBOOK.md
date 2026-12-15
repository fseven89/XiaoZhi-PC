# RUNBOOK — XiaoZhi-PC (типовые сценарии)

> Статус: 🟡 живой · Обновлено: 2026-12-17
> Назначение: пошаговые инструкции для частых задач (перезапуск контура, откат прошивки, диагностика WHEA). P2.12.

## 1. Перезапуск контура (5 процессов)

**Когда:** контур не отвечает, дубли, зависание.

```powershell
# 1. Убить все процессы проекта
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'XiaoZhi-PC.*(bridge_watchdog|mcp_pipe|pc_agent|esp32_serial_logger|ntfy_inbox_listener)' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

# 2. Подождать 2 секунды
Start-Sleep -Seconds 2

# 3. Запустить сторожа
Start-Process "C:\XiaoZhi-PC\venv\Scripts\python.exe" -ArgumentList "bridge_watchdog.py" -WorkingDirectory "C:\XiaoZhi-PC" -WindowStyle Hidden

# 4. Проверить (5 синглтонов)
Start-Sleep -Seconds 10
(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'XiaoZhi-PC' -and $_.Name -match '^python' }).Count
```

**Или одной командой:**

```powershell
C:\XiaoZhi-PC\sync_johnny.ps1
```

## 2. Откат прошивки (OTA)

**Когда:** новая прошивка не работает (wake word, дисплей, Wi-Fi).

**Вариант A (OTA):**

```powershell
# 1. Сказать колонке голосом: «Джонни, обнови прошивку»
# 2. Колонка скачает build/xiaozhi.bin (2.67 МБ) с :8090
# 3. Перезагрузится на ota_1 (или ota_0)
# 4. Если 3 boot fails — rollback (BootGuard)
```

**Вариант B (USB, полный откат):**

```powershell
# 1. Остановить логгер (освободить COM6)
"pause" | Out-File C:\XiaoZhi-PC\logs\pause_com6.flag -Encoding utf8
Start-Sleep -Seconds 3

# 2. Прошить заводской дамп (16 МБ)
C:\XiaoZhi-PC\venv\Scripts\esptool.exe --chip esp32s3 -p COM6 -b 921600 write-flash 0x0 C:\XiaoZhi-PC\firmware-backup\factory_16mb_backup.bin

# 3. Убрать флаг (логгер продолжит)
Remove-Item C:\XiaoZhi-PC\logs\pause_com6.flag -Force
```

**Важно:** откат затирает NVS (Wi-Fi-конфигурация). После отката — настроить плату заново.

## 3. Диагностика WHEA 47 (память)

**Когда:** краши, жёсткие выключения, WHEA 47.

```powershell
# 1. WHEA 47 за 24 часа
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'; StartTime=(Get-Date).AddHours(-24)} -ErrorAction SilentlyContinue | Where-Object { $_.Id -eq 47 } | Select-Object TimeCreated, Id

# 2. Kernel-Power 41 (жёсткие выключения)
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=41; StartTime=(Get-Date).AddHours(-24)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id

# 3. PhysicalAddress (детали)
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'; Id=47; StartTime=(Get-Date).AddHours(-24)} -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object { $xml = [xml]$_.ToXml(); $xml.Event.EventData.Data | ForEach-Object { Write-Host "$($_.Name): $($_.'#text')" } }
```

**Ожидается:** WHEA 47 — есть (Kingston Fury нестабилен). RMA — продолжать.

## 4. Проверка состояния (preflight)

**Когда:** перед выходом из дома, после перезагрузки.

```powershell
C:\XiaoZhi-PC\tools\preflight_johnny.ps1
# ≈20 с; код выхода 0 = готов, 1 = есть блокеры
```

## 5. Быстрая проверка (5 команд)

```powershell
# 1. Процессы (5 синглтонов)
(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'XiaoZhi-PC' -and $_.Name -match '^python' }).Count

# 2. Порты (8090, 8010, 8123, 8787, 11434)
8090,8010,8123,8787,11434 | ForEach-Object { "{0}: {1}" -f $_, (Get-NetTCPConnection -LocalPort $_ -State Listen -EA SilentlyContinue).LocalPort }

# 3. Docker (3 контейнера)
docker ps

# 4. Плата (COM6)
Get-Content C:\XiaoZhi-PC\logs\esp32_live.log -Tail 20

# 5. Облако (пульс) — ⚠️ Worker `*.workers.dev` заблокирован (15.12), команда вернёт ошибку; тревога — P3.27
$s=(Select-String -Path C:\XiaoZhi-PC\.env -Pattern '^CLOUD_HEARTBEAT_SECRET\s*=\s*(.+)$').Matches.Groups[1].Value.Trim()
(Invoke-WebRequest -Uri 'https://blue-pond-f7d4.justmiker.workers.dev/sbge-status' -Headers @{'X-SBGE-Token'=$s}).Content
```

## 6. Связанные файлы

- `docs/ARCHITECTURE.md` — §7 «Карта журналов: где искать причину».
- `docs/AI_NOTES.md` — раздел 7 (открытые вопросы).
- `tools/preflight_johnny.ps1` — предполётная проверка.
- `sync_johnny.ps1` — единая синхронизация.
