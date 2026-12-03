## [v4.3] — 2026-12-03 — Восстановление сборки + аудит

### Исправлено
- `main/idf_component.yml` восстановлен из HEAD (урезан с ~176 строк до 3, из-за чего
  пропали `esp_audio_codec`, `esp_audio_effects`, `esp_codec_dev`, `esp_lvgl_port`, `esp_lcd_*`).
  Итог: 74 зависимости, `esp-sr 2.4.7`, `assets.bin` 5149.47K с wake word «ey johnny».
- Прошивка собирается под правильную плату: `CONFIG_BOARD_TYPE_XINGZHI_CUBE_1_54TFT_WIFI`
  (было `BREAD_COMPACT_WIFI` — docker-compose не пробрасывал `SDKCONFIG`).
- `components/esphome__esp-hub75/CMakeLists.txt`: добавлены `esp_driver_dma`, `esp_hal_dma`
  (`fatal error: esp_private/gdma.h` на IDF 6.0).
- `main/CMakeLists.txt`: снята порча UTF-8 (`—` → `РІР‚вЂќ`).
- Git: `core.autocrlf=false` + `.gitattributes` (`* text=auto eol=lf`) — устранён
  «весь репозиторий modified». `.gitignore` восстановлен из HEAD~1 и дополнен.
- Из индекса убраны `sdkconfig.old`, `main/assets/lang_config.h`.

### Добавлено
- `DEV_RULES.md` v5 — 13 правил, впервые введён «Периметр доверия» (п.9–11).
- `docs/PROJECT_STATE.md` — суть и полный состав проекта.
- `docs/AUDIT_2026-12-03.md` — аудит с доказательствами.
- `ROADMAP_V5.md` — план модернизации по 6 этапам.

### Обнаружено (не исправлено)
- Автобэкапы без ротации: ~660 МБ на ZIP, `backups/` = 11.32 ГБ.
- Облако: ProxyAPI 401 (ключ) + 404 (адрес) — обе ступени каскада мертвы.
- Дубли: 8x pc_agent.py, 7x ntfy, 7x mcp_pipe, 6x esp32_serial_logger.
- 4 BSOD (0x50, 0x1E x2, 0x135), падение Defender и OpenSSH; MemTest86 не выполнен.
- MCP timeout 30 с рвёт тяжёлые инструменты.
