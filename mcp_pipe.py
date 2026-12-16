# Copyright (c) 2026 Курчицикий М.С (fseven89). All rights reserved.
# mcp_pipe.py v2
# v2 (2026-12-03): ИСПРАВЛЕНО ЗАВИСАНИЕ.
#   Было: asyncio.gather(pipe_stdin_to_ws, pipe_ws_to_stdout) - gather ждёт ОБЕ задачи.
#   При обрыве WebSocket задача чтения облака возвращалась, а задача чтения stdout
#   дочернего pc_agent висела вечно на readline -> gather не завершался,
#   труба замирала навсегда, finally не срабатывал, pc_agent оставался сиротой.
#   Стало: asyncio.wait(return_when=FIRST_COMPLETED) + отмена второй задачи ->
#   любое завершение любой стороны ведёт к остановке дочернего процесса и
#   переподключению через RECONNECT_DELAY секунд.
#   Плюс: логи в logs\mcp_pipe.log (ротация), heartbeat для bridge_watchdog.py,
#   stderr дочернего процесса в logs\pc_agent.err.log (раньше уходил в никуда).

import asyncio
import logging
import logging.handlers
import os
import sys
import time

import websockets
from dotenv import load_dotenv

BASE_DIR = r"C:\XiaoZhi-PC"
LOGS_DIR = os.path.join(BASE_DIR, "logs")
HEARTBEAT_PATH = os.path.join(LOGS_DIR, "mcp_pipe.heartbeat")
CHILD_ERR_LOG = os.path.join(LOGS_DIR, "pc_agent.err.log")
RECONNECT_DELAY = 5

os.makedirs(LOGS_DIR, exist_ok=True)

_fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
_h_file = logging.handlers.RotatingFileHandler(
    os.path.join(LOGS_DIR, "mcp_pipe.log"),
    maxBytes=1000000, backupCount=3, encoding="utf-8"
)
_h_file.setFormatter(_fmt)
_h_console = logging.StreamHandler()
_h_console.setFormatter(_fmt)
logging.basicConfig(level=logging.INFO, handlers=[_h_file, _h_console])
logger = logging.getLogger("XiaoZhi-MCP-Pipe")

def _rotate_child_err_log(max_bytes=5 * 1024 * 1024, keep=3):
    """Правило 18: ротация pc_agent.err.log (5 МБ, 3 архива)."""
    try:
        if os.path.exists(CHILD_ERR_LOG) and os.path.getsize(CHILD_ERR_LOG) >= max_bytes:
            for i in range(keep - 1, 0, -1):
                src = f"{CHILD_ERR_LOG}.{i}"
                if os.path.exists(src):
                    os.replace(src, f"{CHILD_ERR_LOG}.{i + 1}")
            oldest = f"{CHILD_ERR_LOG}.{keep}"
            if os.path.exists(oldest):
                os.remove(oldest)
            os.replace(CHILD_ERR_LOG, f"{CHILD_ERR_LOG}.1")
    except Exception as e:
        logger.debug("_rotate_child_err_log: подавлено: %s", e)



load_dotenv(os.path.join(BASE_DIR, ".env"))


def _touch_heartbeat():
    """Отметка живости для внешнего сторожа bridge_watchdog.py."""
    try:
        with open(HEARTBEAT_PATH, "w", encoding="utf-8") as f:
            f.write(str(int(time.time())))
    except Exception as e:
        logger.debug("_touch_heartbeat: подавлено: %s", e)


async def pipe_stdin_to_ws(proc, ws):
    """Ответы локального MCP-сервера (pc_agent.py) -> в облако XiaoZhi."""
    while True:
        line = await proc.stdout.readline()
        if not line:
            logger.warning("Дочерний MCP-сервер закрыл stdout (процесс завершился).")
            return
        message = line.decode("utf-8", errors="replace").strip()
        if message:
            try:
                await asyncio.wait_for(ws.send(message), timeout=20)
            except TimeoutError:
                logger.warning("Отправка в облако не проходит 20 секунд - соединение мертво, переподключаюсь.")
                return
            _touch_heartbeat()


async def pipe_ws_to_stdout(proc, ws):
    """Команды из облака XiaoZhi -> в stdin локального MCP-сервера."""
    try:
        async for message in ws:
            if isinstance(message, bytes):
                message = message.decode("utf-8", errors="replace")
            proc.stdin.write((message + "\n").encode("utf-8"))
            await proc.stdin.drain()
            _touch_heartbeat()
    except websockets.exceptions.ConnectionClosed:
        logger.warning("Соединение с сервером XiaoZhi закрыто.")


async def health_loop(ws):
    """Проверка живости СОЕДИНЕНИЯ каждые 30 секунд.

    Посылаем ping и ждём pong, таймаут на каждом шаге. Это ловит то, что не
    видят ни poll(), ни отметка от цикла событий: полуоткрытый сокет, когда
    сервер ушёл без FIN, а процесс жив и ждёт вечно. Библиотечный ping здесь
    не помогает: если транспорт заблокирован, служебный пинг не выйдет наружу
    и его таймаут даже не запустится.

    Отметка живости пишется ТОЛЬКО после успешного pong - значит сторож видит
    не "крутится ли цикл событий", а "живо ли соединение с облаком".
    """
    while True:
        await asyncio.sleep(30)
        try:
            pong = await asyncio.wait_for(ws.ping(), timeout=15)
            await asyncio.wait_for(pong, timeout=15)
        except Exception as e:
            logger.warning("Проверка соединения с облаком не прошла (%r) - переподключаюсь.", e)
            try:
                await ws.close()
            except Exception as e:
                logger.debug("health_loop: подавлено: %s", e)
            return
        _touch_heartbeat()

async def run_bridge(target_script: str):
    """Постоянный туннель с облаком + дочерний MCP-сервер, с автопереподключением."""
    endpoint = os.getenv("XIAOZHI_MCP_ENDPOINT", "").strip()
    if not endpoint.startswith("wss://"):
        logger.error("Неверный формат XIAOZHI_MCP_ENDPOINT в .env: должен начинаться с wss://")
        return

    script_path = target_script
    if not os.path.isabs(script_path):
        script_path = os.path.join(BASE_DIR, script_path)

    while True:
        proc = None
        try:
            logger.info("Подключение к облаку XiaoZhi...")
            async with websockets.connect(endpoint, ping_interval=20, ping_timeout=20) as ws:
                logger.info("[OK] Подключено к XiaoZhi. Запускаю дочерний MCP-сервер.")
                _touch_heartbeat()
                _rotate_child_err_log()
                with open(CHILD_ERR_LOG, "a", encoding="utf-8") as child_err:  # noqa: ASYNC230 — короткое открытие журнала дочернего процесса
                    proc = await asyncio.create_subprocess_exec(
                        sys.executable, script_path,
                        stdin=asyncio.subprocess.PIPE,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=child_err,
                        cwd=BASE_DIR
                    )
                    logger.info("Дочерний процесс запущен: pid=%s", proc.pid)

                    done = []
                    tasks = [
                        asyncio.ensure_future(pipe_stdin_to_ws(proc, ws)),
                        asyncio.ensure_future(pipe_ws_to_stdout(proc, ws)),
                        asyncio.ensure_future(health_loop(ws)),
                    ]
                    try:
                        done, _pending = await asyncio.wait(
                            tasks, return_when=asyncio.FIRST_COMPLETED
                        )
                    finally:
                        for t in tasks:
                            if not t.done():
                                t.cancel()
                        await asyncio.gather(*tasks, return_exceptions=True)

                for t in done:
                    if t.cancelled():
                        continue
                    exc = t.exception()
                    if exc is not None:
                        logger.error("Задача туннеля завершилась с ошибкой: %r", exc)
                logger.warning("Туннель завершён: одна из сторон закрылась. Переподключение.")
        except Exception as e:
            logger.error("Сбой соединения: %r. Повтор через %s с.", e, RECONNECT_DELAY)
        finally:
            if proc is not None and proc.returncode is None:
                try:
                    proc.terminate()
                    await asyncio.wait_for(proc.wait(), timeout=5)
                except Exception:
                    try:
                        proc.kill()
                    except Exception as e:
                        logger.debug("run_bridge: подавлено: %s", e)
                logger.info("Дочерний процесс остановлен, сирот не осталось.")

        await asyncio.sleep(RECONNECT_DELAY)


if __name__ == "__main__":
    script = sys.argv[1] if len(sys.argv) > 1 else "pc_agent.py"
    try:
        asyncio.run(run_bridge(script))
    except KeyboardInterrupt:
        logger.info("Мост остановлен пользователем.")