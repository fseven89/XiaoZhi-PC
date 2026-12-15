# tools/continue/validate.ps1
# Проверка ~/.continue/config.yaml по схеме расширения Continue (jsonschema).
# Запуск: powershell -NoProfile -File tools\continue\validate.ps1
$cfg = "$env:USERPROFILE\.continue\config.yaml"
$ext = Get-ChildItem "$env:USERPROFILE\.vscode\extensions" -Directory -ErrorAction SilentlyContinue |
       Where-Object { $_.Name -like 'continue.continue-*' } | Sort-Object Name -Descending | Select-Object -First 1
if (-not $ext) { Write-Host 'Расширение Continue не найдено'; exit 2 }
$sch = Join-Path $ext.FullName 'config-yaml-schema.json'
$tmp = Join-Path $env:TEMP 'continue_cfg.json'

python -c "import yaml,json; json.dump(yaml.safe_load(open(r'$cfg',encoding='utf-8')), open(r'$tmp','w',encoding='utf-8'), ensure_ascii=False)"
if ($LASTEXITCODE -ne 0) { Write-Host 'YAML не парсится'; exit 1 }

python -c @"
import json, jsonschema, itertools
s = json.load(open(r'$sch', encoding='utf-8'))
d = json.load(open(r'$tmp', encoding='utf-8'))
errs = sorted(jsonschema.Draft7Validator(s).iter_errors(d), key=lambda e: list(e.path))
print('OK — схема валидна' if not errs else f'ОШИБОК: {len(errs)}')
for e in itertools.islice(errs, 20):
    print(' -', list(e.path), '=>', e.message)
"@
