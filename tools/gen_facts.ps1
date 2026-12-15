# tools/gen_facts.ps1 — генерирует docs/FACTS_GENERATED.md из ЗАМЕРОВ (итог не редактировать вручную).
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$now  = Get-Date
$date = $now.ToString('yyyy-MM-dd')
$ts   = $now.ToString('yyyy-MM-dd HH:mm')

$tools = (Select-String -Path 'pc_agent.py' -Pattern '@mcp\.tool\(\)' -EA SilentlyContinue).Count
$branch = (git rev-parse --abbrev-ref HEAD 2>$null)
$commit = (git rev-parse --short HEAD 2>$null)
try { $venv = ((& 'venv\Scripts\python.exe' --version 2>&1) | Out-String).Trim() } catch { $venv = 'н/д' }
try { $containers = ((docker ps --format '{{.Names}}' 2>$null) -join ', ') } catch { $containers = 'н/д' }
try { $svc = ((docker compose config --services 2>$null) -join ', ') } catch { $svc = 'н/д' }
try { $models = ((ollama list 2>$null | Select-Object -Skip 1 | ForEach-Object { ($_ -split '\s+')[0] } | Where-Object { $_ }) -join ', ') } catch { $models = 'н/д' }
$modelsCount = if ($models -and $models -ne 'н/д') { ($models -split ', ').Count } else { 'н/д' }
$haVer = if (Test-Path 'ha-config\.HA_VERSION') { (Get-Content 'ha-config\.HA_VERSION' -Raw).Trim() } else { 'н/д' }
try { $whea = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'; Id=47; StartTime=(Get-Date).AddHours(-48)} -EA SilentlyContinue).Count } catch { $whea = 'н/д' }

$tpl = @'
# FACTS_GENERATED.md — живые факты проекта (из замеров, авто)

> Статус: ✅ канон (генерируется) · Обновлено: __DATE__

## Назначение
Сгенерировано `tools/gen_facts.ps1`. **Не редактировать вручную** — перезаписывается. Другие доки ссылаются на этот файл вместо дублирования цифр.

## Ключевые факты (замер __TS__)
| Факт | Значение |
|---|---|
| MCP-тулов в `pc_agent.py` | __TOOLS__ |
| Git: ветка / коммит | __BRANCH__ / __COMMIT__ |
| Python (venv) | __VENV__ |
| Docker: сервисы compose | __SVC__ |
| Docker: запущены | __CONT__ |
| Ollama: моделей | __MCOUNT__ |
| Ollama: модели | __MODELS__ |
| Home Assistant | __HA__ |
| WHEA 47 за 48ч | __WHEA__ |

## Связанные файлы
- Ссылаются на этот файл вместо дублирования цифр: `README.md`, `docs/ROADMAP.md`. Снимки замеров — `docs/archive/FACT_BASE_2026-12-04.md`, `docs/archive/MASTER_FACTS.md`.
'@
$md = $tpl.Replace('__DATE__',$date).Replace('__TS__',$ts).Replace('__TOOLS__',"$tools").Replace('__BRANCH__',"$branch").Replace('__COMMIT__',"$commit").Replace('__VENV__',"$venv").Replace('__SVC__',"$svc").Replace('__CONT__',"$containers").Replace('__MCOUNT__',"$modelsCount").Replace('__MODELS__',"$models").Replace('__HA__',"$haVer").Replace('__WHEA__',"$whea")
[IO.File]::WriteAllText((Join-Path $root 'docs\FACTS_GENERATED.md'), $md, (New-Object Text.UTF8Encoding($false)))
Write-Host "[gen_facts] docs\FACTS_GENERATED.md обновлён ($ts). тулов=$tools, HA=$haVer, WHEA48h=$whea, моделей=$modelsCount"
