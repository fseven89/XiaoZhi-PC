# Карта проекта (сгенерировано)

> Статус: 🟢 генерируется автоматически · Обновлено: 2026-12-16 13:41
> Источник: `tools/gen_project_map.ps1` от 2026-12-16 13:41. Руками не править — править инструмент.
> Файлов в области видимости: **261** (`.py`: 52). Точки входа: 6, модули: 15, одноразовые: 16.

## точка входа (6)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `tools\ai_benchmark.py` | 133 | 0 | 4 | ✓ |
| `tools\build_review_bundle.py` | 158 | 0 | 4 | ✓ |
| `tools\diag_gibberish.py` | 140 | 0 | 3 | ✓ |
| `tools\export_review_txt.py` | 119 | 0 | 2 | ✓ |
| `tools\fix_encoding.py` | 170 | 0 | 4 | ✓ |
| `tools\move_to_core.py` | 98 | 0 | 1 | — |

## модуль (импортируется) (15)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `bridge_watchdog.py` | 521 | 15 | 24 | ✓ |
| `core\__init__.py` | 5 | 7 | 1 | — |
| `core\cloud_sentinel.py` | 66 | 3 | 14 | ✓ |
| `core\dpapi_vault.py` | 63 | 6 | 13 | ✓ |
| `core\esp32_serial_logger.py` | 151 | 6 | 21 | ✓ |
| `core\failover_power_grid.py` | 192 | 10 | 19 | ✓ |
| `core\local_voice_server.py` | 119 | 2 | 6 | ✓ |
| `core\redline_guard.py` | 102 | 7 | 16 | ✓ |
| `core\self_learning_engine.py` | 184 | 5 | 12 | ✓ |
| `core\system_analytics.py` | 93 | 4 | 11 | ✓ |
| `core\vision_inbox.py` | 80 | 4 | 8 | ✓ |
| `mcp_pipe.py` | 202 | 10 | 21 | ✓ |
| `ntfy_inbox_listener.py` | 306 | 6 | 22 | ✓ |
| `pc_agent.py` | 1409 | 22 | 27 | ✓ |
| `services\silero_tts\server.py` | 31 | 7 | 13 | ✓ |

## инструмент (запускается вручную) (4)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `tools\analyze_minidumps.py` | 44 | 0 | 4 | ✓ |
| `tools\cf_models_check.py` | 65 | 0 | 2 | ✓ |
| `tools\make_cp2077_bg.py` | 70 | 0 | 2 | ✓ |
| `tools\scan_secrets_in_logs.py` | 95 | 0 | 1 | ✓ |

## одноразовый (16)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `tools\archive\patch_2026-12-04_hygiene.py` | 163 | 0 | 0 | ✓ |
| `tools\archive\patch_ainotes_2026-12-04.py` | 112 | 0 | 0 | ✓ |
| `tools\archive\patch_deepseek_direct.py` | 66 | 0 | 0 | ✓ |
| `tools\archive\patch_fallback_8091.py` | 131 | 0 | 2 | ✓ |
| `tools\archive\patch_johnny_tuned.py` | 50 | 0 | 1 | ✓ |
| `tools\archive\patch_llm_cascade.py` | 132 | 0 | 0 | ✓ |
| `tools\archive\patch_llm_cost_2026-12-06.py` | 306 | 0 | 1 | ✓ |
| `tools\archive\patch_stage1_host_2026-12-04.py` | 191 | 0 | 0 | ✓ |
| `tools\archive\patch_stage1c_git_sync.py` | 100 | 0 | 0 | ✓ |
| `tools\archive\patch_stage1e_serial_reset.py` | 82 | 0 | 0 | ✓ |
| `tools\archive\patch_stage1f_heartbeat_log.py` | 67 | 0 | 0 | ✓ |
| `tools\archive\patch_stage1g_env_priority.py` | 89 | 0 | 0 | ✓ |
| `tools\archive\patch_stage2_firmware.py` | 129 | 0 | 6 | ✓ |
| `tools\archive\patch_watchdog_docker_2026-12-06.py` | 164 | 0 | 0 | ✓ |
| `tools\patch_ruff_plw1510.py` | 111 | 0 | 3 | ✓ |
| `tools\patch_s110_logging.py` | 165 | 0 | 3 | ✓ |

## тест (12)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `test_firmware_qemu.ps1` | 30 | 0 | 0 | ✓ |
| `tests\conftest.py` | 29 | 3 | 6 | ✓ |
| `tests\test_failover_power_grid.py` | 133 | 0 | 1 | ✓ |
| `tests\test_inbox_auth.py` | 35 | 0 | 1 | ✓ |
| `tests\test_mcp_pipe.py` | 125 | 1 | 1 | ✓ |
| `tests\test_p15_coverage.py` | 162 | 0 | 1 | ✓ |
| `tests\test_pc_agent.py` | 56 | 0 | 2 | ✓ |
| `tests\test_redaction.py` | 51 | 0 | 1 | ✓ |
| `tests\test_redline_guard.py` | 37 | 0 | 1 | ✓ |
| `tests\test_self_learning.py` | 28 | 0 | 1 | ✓ |
| `tools\test_mutex.py` | 31 | 0 | 2 | ✓ |
| `tools\test_whisper_base.py` | 40 | 0 | 1 | ✓ |

## скрипт (32)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `archive\tools\add_doc_status.ps1` | 83 | 0 | 0 | ✓ |
| `archive\tools\fix_dumps_step1.ps1` | 76 | 0 | 0 | ✓ |
| `archive\tools\read_dmp_header.ps1` | 20 | 0 | 0 | ✓ |
| `build_johnny_fw.ps1` | 94 | 0 | 0 | ✓ |
| `ota_push_johnny.ps1` | 46 | 0 | 0 | ✓ |
| `restore_factory_fw.ps1` | 33 | 0 | 0 | ✓ |
| `simulate_esp32_qemu.ps1` | 67 | 0 | 0 | ✓ |
| `sync_johnny.ps1` | 155 | 0 | 0 | ✓ |
| `tools\audit_project.ps1` | 199 | 0 | 0 | ✓ |
| `tools\backup_ha.ps1` | 33 | 0 | 0 | ✓ |
| `tools\check_docs.ps1` | 28 | 0 | 0 | ✓ |
| `tools\continue\validate.ps1` | 22 | 0 | 0 | ✓ |
| `tools\disable_gaming_services.ps1` | 43 | 0 | 0 | ✓ |
| `tools\disable_unneeded.ps1` | 97 | 0 | 0 | ✓ |
| `tools\docs_check.ps1` | 10 | 0 | 0 | ✓ |
| `tools\enable_boot_autostart.ps1` | 125 | 0 | 0 | ✓ |
| `tools\firewall_scope_ports.ps1` | 69 | 0 | 0 | ✓ |
| `tools\fix_task_timelimit.ps1` | 9 | 0 | 0 | ✓ |
| `tools\gen_facts.ps1` | 45 | 0 | 0 | ✓ |
| `tools\gen_project_map.ps1` | 169 | 0 | 0 | — |
| `tools\install_hooks.ps1` | 10 | 0 | 0 | ✓ |
| `tools\lint_docs.ps1` | 134 | 0 | 0 | ✓ |
| `tools\netlify_set_env.ps1` | 63 | 0 | 0 | ✓ |
| `tools\optimize_more.ps1` | 107 | 0 | 0 | ✓ |
| `tools\preflight_johnny.ps1` | 237 | 0 | 0 | ✓ |
| `tools\rotate_ainotes.ps1` | 43 | 0 | 0 | ✓ |
| `tools\rotate_ha_token.ps1` | 54 | 0 | 0 | ✓ |
| `tools\rotate_telegram_token.ps1` | 80 | 0 | 0 | ✓ |
| `tools\stabilize_host.ps1` | 155 | 0 | 0 | ✓ |
| `tools\tidy_env.ps1` | 139 | 0 | 0 | ✓ |
| `tools\trim_background.ps1` | 76 | 0 | 0 | ✓ |
| `tools\update_project_diary.ps1` | 60 | 0 | 0 | ✓ |

## документ (46)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `.pytest_cache\README.md` | 8 | 0 | 0 | — |
| `AGENTS.md` | 31 | 0 | 0 | ✓ |
| `docs\adr\0001-two-ai-cascades.md` | 49 | 0 | 0 | ✓ |
| `docs\adr\0002-telegram-netlify-relay.md` | 38 | 0 | 0 | ✓ |
| `docs\AI_BENCHMARK_2026-12-16.md` | 65 | 0 | 0 | ✓ |
| `docs\AI_NOTES.md` | 352 | 0 | 0 | ✓ |
| `docs\ARCHITECTURE.md` | 173 | 0 | 0 | ✓ |
| `docs\archive\AI_NOTES_ARCHIVE.md` | 739 | 0 | 0 | ✓ |
| `docs\archive\AI_ONBOARDING.md` | 123 | 0 | 0 | ✓ |
| `docs\archive\ARCHITECTURE_FULL.md` | 197 | 0 | 0 | ✓ |
| `docs\archive\ARCHITECTURE_v4.0_root.md` | 100 | 0 | 0 | ✓ |
| `docs\archive\AUDIT_2026-12-03.md` | 69 | 0 | 0 | ✓ |
| `docs\archive\AUDIT_2026-12-04.md` | 169 | 0 | 0 | ✓ |
| `docs\archive\AUDIT_FULL_2026-12-03.md` | 204 | 0 | 0 | ✓ |
| `docs\archive\CHANGELOG_V4_2.md` | 339 | 0 | 0 | ✓ |
| `docs\archive\FACT_BASE_2026-12-04.md` | 486 | 0 | 0 | ✓ |
| `docs\archive\KNOWLEDGE_BASE.md` | 229 | 0 | 0 | ✓ |
| `docs\archive\MASTER_FACTS.md` | 11 | 0 | 0 | ✓ |
| `docs\archive\MODERNIZATION_ROADMAP_V4.md` | 68 | 0 | 0 | ✓ |
| `docs\archive\NEXT_SESSION_PLAN.md` | 34 | 0 | 0 | ✓ |
| `docs\archive\PROJECT_FILES_GUIDE.md` | 122 | 0 | 0 | ✓ |
| `docs\archive\PROJECT_MASTER_ARCHIVE_V4.md` | 1118 | 0 | 0 | ✓ |
| `docs\archive\PROJECT_STATE.md` | 136 | 0 | 0 | ✓ |
| `docs\archive\RMA_EVIDENCE_2026-12-12.md` | 70 | 0 | 0 | ✓ |
| `docs\archive\SESSION_NOTES_v4_2.md` | 188 | 0 | 0 | ✓ |
| `docs\archive\VISION_AI_2026-12-10.md` | 46 | 0 | 0 | ✓ |
| `docs\AUDIT_2026-12-15.md` | 133 | 0 | 0 | ✓ |
| `docs\CHANGELOG.md` | 315 | 0 | 0 | ✓ |
| `docs\CLOUD_DEPLOY.md` | 13 | 0 | 0 | ✓ |
| `docs\DEV_RULES.md` | 182 | 0 | 0 | ✓ |
| `docs\DOC_STANDARD.md` | 89 | 0 | 0 | ✓ |
| `docs\FACTS_GENERATED.md` | 22 | 0 | 0 | ✓ |
| `docs\FILES_INDEX.md` | 189 | 0 | 0 | ✓ |
| `docs\HARDWARE_PASSPORT.md` | 109 | 0 | 0 | ✓ |
| `docs\INSTRUCTION_FOR_DUMMIES.md` | 292 | 0 | 0 | ✓ |
| `docs\NETWORK.md` | 79 | 0 | 0 | ✓ |
| `docs\OTA_SAFETY_NOTES.md` | 68 | 0 | 0 | ✓ |
| `docs\PROJECT_MAP.md` | 316 | 0 | 0 | — |
| `docs\README.md` | 76 | 0 | 0 | ✓ |
| `docs\RMA_EVIDENCE_2026-12-12_v2.md` | 70 | 0 | 0 | ✓ |
| `docs\ROADMAP.md` | 184 | 0 | 0 | ✓ |
| `docs\RUNBOOK.md` | 111 | 0 | 0 | ✓ |
| `docs\VOICE_TEST_SCENARIO.md` | 47 | 0 | 0 | ✓ |
| `netlify\README.md` | 71 | 0 | 0 | ✓ |
| `README.md` | 77 | 0 | 0 | ✓ |
| `tools\cleanup_plan.md` | 171 | 0 | 0 | ✓ |

## конфиг (15)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `.devcontainer\devcontainer.json` | 27 | 0 | 0 | ✓ |
| `.github\workflows\ci.yml` | 62 | 0 | 0 | ✓ |
| `docker-compose.cloud.yml` | 16 | 0 | 0 | ✓ |
| `docker-compose.yml` | 69 | 0 | 0 | ✓ |
| `netlify\netlify.toml` | 9 | 0 | 0 | ✓ |
| `netlify\package-lock.json` | 781 | 0 | 0 | ✓ |
| `netlify\package.json` | 9 | 0 | 0 | ✓ |
| `pytest.ini` | 3 | 0 | 0 | ✓ |
| `ruff.toml` | 55 | 0 | 0 | ✓ |
| `state.json` | 3 | 0 | 0 | — |
| `tools\claims.json` | 15 | 0 | 0 | ✓ |
| `tools\continue\config.yaml` | 166 | 0 | 0 | ✓ |
| `tools\vscode\c_cpp_properties.json` | 25 | 0 | 0 | ✓ |
| `tools\vscode\settings.user.json` | 113 | 0 | 0 | ✓ |
| `tools\vscode\settings.workspace.json` | 46 | 0 | 0 | ✓ |

## секрет (2)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `Dockerfile.cloud` | 0 | 0 | 0 | ✓ |
| `vault.dpapi` | 0 | 0 | 0 | — |

## прочее (113)

| Файл | Строк | Используют | В доках | В git |
|---|---:|---:|---:|:--:|
| `.env` | 0 | 0 | 0 | — |
| `.env.example` | 0 | 0 | 0 | ✓ |
| `.gitattributes` | 0 | 0 | 0 | ✓ |
| `.gitignore` | 0 | 0 | 0 | ✓ |
| `.pytest_cache\.gitignore` | 0 | 0 | 0 | — |
| `.pytest_cache\CACHEDIR.TAG` | 0 | 0 | 0 | — |
| `.pytest_cache\v\cache\lastfailed` | 0 | 0 | 0 | — |
| `.pytest_cache\v\cache\nodeids` | 0 | 0 | 0 | — |
| `.ruff_cache\.gitignore` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10214700176890720979` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10351510642569672431` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10517786136938040531` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10529377887482196425` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10590249666539225997` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1067936047274351533` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10866466014030846848` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\10973274796760693235` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\11838921133672968415` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12057648949041236341` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12195406248601702721` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12371761487446245469` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12445398056630414145` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12622550590649638613` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12626999585869745774` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12632027998435508601` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12663269126438045844` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12674366183882821825` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12754851866855344262` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\12947532986869686961` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13017081808021936772` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13078309560907390843` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13495152748983305742` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13703058036615472728` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13759450105564149299` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13778446782991060900` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13826912160534815620` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\13932201787449311226` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\14418267608146604645` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\14539323772791913118` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\14641228300397972821` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\14736415679938955372` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1489024882161680602` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\15255190301303729055` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\15504043582288778693` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\15950750734558544953` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\16286915776299897201` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\16329176904101404897` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1651538947680134852` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\16532136086583919988` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1668145280678083012` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\16947866117549115066` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\17159832369304884459` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1721220840150386045` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\1799588590945271807` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\18215397917255880214` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\2221598672077225146` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\2382140537048695146` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\2442691318909423395` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\2751701601700796551` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3086121270608109694` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3136448163939170674` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\36220522990166479` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3640703364338673327` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3793565708825920406` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3805714424235843251` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\3931195044391864660` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4019369591084299838` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4076369034977691513` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4216712087362690600` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4269837747891150064` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4384218916017839978` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4476515463287214042` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4567494804409348796` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4567585352452638610` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4855786558260244688` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\4996467572244313602` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\5175064700511440470` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\5183008192822743557` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\5450010072459990458` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\5867703734770442216` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\586818930324866185` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\6218181942273954854` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\6360321724002695277` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\6941033047884893940` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\7105770345974716749` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\7909487292247542194` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\7917334552814476717` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\7920695514683638811` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\7969669874641611559` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\8069612824068772369` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\81157111519088953` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\8401085263035320353` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\8627626186304407940` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\8777129372716603923` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\9038701838506837269` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\9077872754246491044` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\9151273708482671872` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\944438082152632906` | 0 | 0 | 0 | — |
| `.ruff_cache\0.17.7\9517291676071776146` | 0 | 0 | 0 | — |
| `.ruff_cache\CACHEDIR.TAG` | 0 | 0 | 0 | — |
| `cloudflare\worker.js` | 0 | 0 | 0 | ✓ |
| `Dockerfile` | 0 | 0 | 0 | ✓ |
| `LICENSE` | 0 | 0 | 0 | ✓ |
| `netlify\.gitignore` | 0 | 0 | 0 | ✓ |
| `netlify\functions\check.mjs` | 100 | 0 | 0 | ✓ |
| `netlify\functions\tg.mjs` | 165 | 0 | 0 | ✓ |
| `netlify\static\index.html` | 0 | 0 | 0 | ✓ |
| `requirements.lock.txt` | 86 | 0 | 0 | ✓ |
| `requirements.txt` | 73 | 0 | 0 | ✓ |
| `services\silero_tts\Dockerfile` | 0 | 0 | 0 | ✓ |
| `tools\continue\.continueignore` | 0 | 0 | 0 | ✓ |
| `tools\githooks\pre-commit` | 0 | 0 | 0 | ✓ |
| `tools\ollama\Modelfile.johnny-tuned` | 0 | 0 | 0 | ✓ |

