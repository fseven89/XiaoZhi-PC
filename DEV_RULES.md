# ИНЖЕНЕРНЫЙ РЕГЛАМЕНТ XIAOZHI-PC — v5 (2026-12-03)

## I. ОБЯЗАТЕЛЬНОЕ

1. **QEMU-First.** Любая правка прошивки → сборка → `simulate_esp32_qemu.ps1` →
   только потом OTA. Условие допуска: нет паник ядра И свободная SRAM > 100 КБ.

2. **Один источник конфигурации сборки.** Прошивка собирается ТОЛЬКО так:
   `docker compose --profile firmware run --rm xiaozhi-idf-builder idf.py -D SDKCONFIG=/project/sdkconfig.docker build`
   Файл `sdkconfig` руками не редактировать и не подменять. Никаких `build` без `-D SDKCONFIG`.

3. **Кодировка.** `.py/.md/.json/.h/.cc/.txt` — UTF-8 БЕЗ BOM. `.ps1` с кириллицей — UTF-8 С BOM.
   `.gitattributes` = `* text=auto eol=lf`, `git config core.autocrlf false`.
   После любой автоправки — проверка на порчу:
   `Select-String -Path <файлы> -Pattern "РІР‚|Р РЋ|Р В Р"` → должно быть пусто.

4. **Верификация правки.** Патч считается применённым только после подтверждения диффом:
   `git diff -w -- <файл>` (или `git show HEAD:<файл>` как эталон).
   Без вывода diff — правка НЕ подтверждена, независимо от того, что «скрипт сказал OK».

5. **Бэкапы с ротацией.** Перед правкой — ZIP в `backups/pre_<reason>_<ts>.zip`.
   Хранить не более 5 автобэкапов. В архив НЕ включать: `build*`, `managed_components`,
   `venv`, `xiaozhi-esp32`, `ha-config`, `backups`. Автобэкап > 50 МБ = дефект, а не норма.
   Контроль размера: `Get-ChildItem backups | Measure-Object Length -Sum`.

6. **Секреты не покидают ПК.** `.env`, `ha-config/secrets.yaml`, `ha-config/.storage/`,
   `vault.dpapi`, `vpn-config/`, `firmware-backup/` — НИКОГДА не в git и не в бэкап-архив
   без шифрования. Перед push: `git ls-files | Select-String "\.env|secrets|ha-config"` → пусто.

7. **Синглтон.** Один фоновый процесс одного типа. После запуска проверять:
   `Get-Process python | Group-Object ProcessName`. Дубли — дефект tasklist-guard.

8. **Завершение этапа.** `pytest` (норма 12/12) → `sync_johnny.ps1` → обновить `CHANGELOG`.
   Только после этого этап закрыт.

## II. ГРАНИЦЫ ДОВЕРИЯ (введено после аудита 03.12.2026)

9. **Отчёты ИИ не являются доказательством.** Выводы инструментов
   `full_system_audit`, `system_diagnosis`, `ai_comparison`, `crash_report`
   (подпись «Johnny Silverhand AI») содержат выдуманные числа и путают единицы (МБ ↔ ГБ).
   Их допустимо использовать только как ЧЕРНОВИК-ГИПОТЕЗУ.
   Источник фактов — только прямые измерения: `docker ps -a`, `Get-Process`,
   `Select-String` по логам, `git diff -w`.

10. **Единицы измерения проверять.** Любое «ГБ» в отчёте ИИ делить на 1024, пока не доказано обратное.

11. **Не произносить URL/IP/латиницу голосом.** ESP-SR MultiNet искажает
    (`xiaozhi`→`hinji`, `:`→`.`). URL — хардкод в C++ (`self.upgrade_firmware_local`).

## III. ЖЕЛЕЗО

12. **Занятые пины (не трогать):** `38` (датчик АКБ), `21` (hold), `19/20` (USB/COM6),
    `26..37` (Octal PSRAM/Flash). **Свободные:** `1,2,3` (ADC1), `11,12` (UART), `17,41,42,47,48`.
13. Автоматический Deep Sleep отключён (`PowerSaveTimer(-1, 600, -1)`).

## IV. ПОРТЫ

| Порт | Сервис |
|---|---|
| 8090 | OTA-сервер (внутри `bridge_watchdog.py`, 24/7) |
| 8010 | Silero TTS (Docker) |
| 8123 | Home Assistant (Docker) |
| 8787 | Wi-Fi upload / Vision inbox |
| 8765 | cloud_sentinel (не развёрнут) |
| 11434 | Ollama `johnny-local` |

## V. ЖЕЛЕЗНЫЙ ФАКТ ЭТОГО ПРОЕКТА

Файлы правит несколько разных агентов/скриптов, история репозитория — shallow-клон.
Поэтому **единственная защита от «тихой» поломки — дифф**. Не «я поправил», а «вот diff».
 
 14. **Не вызывать `nimble_port_deinit()`** — отсутствует `ble_sm_deinit` в ESP-IDF 6.0.3
    (см. AUDIT D-01). Для остановки BLE достаточно
    `ble_gap_disc_cancel()` + `nimble_port_stop()` + `nimble_port_freertos_deinit()`.
15. **Бэкапы — только вне репозитория** (`$env:TEMP`), иначе `git add -A` втянет
    `*.bak` в коммит (реальный случай: 6342 мусорные строки в `5e8ab4c`). `*.bak*` в `.gitignore`.
