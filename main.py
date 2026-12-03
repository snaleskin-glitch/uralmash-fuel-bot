
import os
import json
import asyncio
import logging
from pathlib import Path

import requests
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# Настройки
TOKEN = os.getenv("BOT_TOKEN")
API_URL = "https://gpnbonus.ru/api/stations/list"

POLL_SECONDS = 300
CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15

STATIONS = {
    41: "Фронтовых Бригад, 14А",
    6: "Космонавтов, 102",
    16: "Кислородная, 7/1",
    131: "Коммунистическая, 139",
}

FUELS = {
    "62": "АИ-92",
    "12": "АИ-95",
}

STATE_FILE = Path("data/state.json")

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

logger = logging.getLogger(__name__)

# Не показываем URL Telegram-запросов с токеном в логах
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


def load_state():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    if STATE_FILE.exists():
        try:
            return json.loads(
                STATE_FILE.read_text(encoding="utf-8")
            )
        except Exception:
            logger.exception("Не удалось прочитать состояние")

    return {"chats": [], "snapshot": None}


state = load_state()


def save_state():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp = STATE_FILE.with_suffix(".tmp")

    temp.write_text(
        json.dumps(state, ensure_ascii=False),
        encoding="utf-8",
    )

    temp.replace(STATE_FILE)


def fetch_snapshot():
    """
    Получает актуальное наличие топлива с API карты Газпромнефти.
    API ожидает POST с JSON-телом {}. В ответе все АЗС России,
    поэтому выбираем только наши четыре станции по id.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ru-RU,ru;q=0.9",
        "Content-Type": "application/json",
        "Origin": "https://gpnbonus.ru",
        "Referer": "https://gpnbonus.ru/fuel/refuel-map",
        "X-Requested-With": "XMLHttpRequest",
    }

    station_ids = {str(station_id) for station_id in STATIONS}
    last_error = None

    for attempt in range(1, 4):
        try:
            logger.info(
                "Запрос наличия топлива: POST %s (попытка %s/3)",
                API_URL,
                attempt,
            )

            response = requests.post(
                API_URL,
                json={},
                headers=headers,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )

            logger.info(
                "Ответ API Газпромнефти: HTTP %s, %s байт",
                response.status_code,
                len(response.content),
            )
            response.raise_for_status()

            try:
                data = response.json()
            except ValueError as error:
                preview = response.text[:300].replace("\\n", " ")
                raise ValueError(
                    "API вернул не JSON. Начало ответа: " + preview
                ) from error

            if not isinstance(data, dict):
                raise ValueError(
                    "Неожиданный формат API: ожидался JSON-объект"
                )

            stations_data = data.get("stations")
            if not isinstance(stations_data, list):
                raise ValueError(
                    "В ответе API отсутствует массив stations"
                )

            found = {}

            for station in stations_data:
                if not isinstance(station, dict):
                    continue

                station_id = str(station.get("id"))
                if station_id not in station_ids:
                    continue

                oils = station.get("oils")
                result = {}

                for fuel_id in FUELS:
                    if isinstance(oils, dict) and fuel_id in oils:
                        value = oils[fuel_id]
                        result[fuel_id] = (
                            value if isinstance(value, bool) else None
                        )
                    else:
                        # None означает «нет данных/неизвестно»,
                        # а False — подтверждённое отсутствие топлива.
                        result[fuel_id] = None

                found[station_id] = result

            missing_ids = sorted(station_ids - set(found))
            logger.info(
                "API вернул %s АЗС всего; найдено наших: %s из %s",
                len(stations_data),
                len(found),
                len(STATIONS),
            )

            if missing_ids:
                logger.warning(
                    "В ответе API не найдены ID наших АЗС: %s",
                    ", ".join(missing_ids),
                )

            if not found:
                raise ValueError(
                    "API ответил, но ни одна отслеживаемая АЗС не найдена. "
                    "Проверьте ID станций."
                )

            return found

        except (requests.RequestException, ValueError) as error:
            last_error = error
            logger.warning(
                "Не удалось получить/разобрать данные API (попытка %s/3): %s",
                attempt,
                error,
            )

            if attempt < 3:
                delay = attempt * 3
                logger.info("Повторный запрос через %s сек.", delay)
                import time
                time.sleep(delay)

    raise RuntimeError(
        f"Не удалось получить данные Газпромнефти после 3 попыток: {last_error}"
    )


def fuel_text(value):
    if value is True:
        return "ЕСТЬ"

    if value is False:
        return "НЕТ"

    return "НЕТ ДАННЫХ"


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    chat_id = update.effective_chat.id

    if chat_id not in state["chats"]:
        state["chats"].append(chat_id)
        save_state()

    await update.message.reply_text(
        "Привет! Я бот «Бензин Уралмаш».\n\n"
        "Подписка на уведомления включена.\n"
        "Отслеживаю 4 АЗС Газпромнефть.\n"
        "Проверка каждые 5 минут.\n\n"
        "Команды:\n"
        "/status — наличие топлива\n"
        "/gasstations — список АЗС\n"
        "/settings — настройки\n"
        "/stop — отключить уведомления"
    )


async def stop(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    chat_id = update.effective_chat.id

    if chat_id in state["chats"]:
        state["chats"].remove(chat_id)
        save_state()

    await update.message.reply_text(
        "Уведомления отключены. "
        "Для повторной подписки отправь /start."
    )


async def status(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    await update.message.reply_text(
        "Проверяю данные карты..."
    )

    try:
        snapshot = await asyncio.to_thread(fetch_snapshot)

        lines = ["Текущая ситуация на АЗС:\n"]

        for station_id, address in STATIONS.items():
            values = snapshot.get(str(station_id), {})

            lines.append(f"📍 {address}")

            for fuel_id, fuel_name in FUELS.items():
                value = values.get(fuel_id)
                lines.append(
                    f"{fuel_name}: {fuel_text(value)}"
                )

            lines.append("")

        await update.message.reply_text(
            "\n".join(lines)
        )

    except Exception:
        logger.exception("Ошибка проверки статуса")

        await update.message.reply_text(
            "Не удалось получить данные карты. "
            "Попробуй позже."
        )


async def gasstations(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    lines = ["Отслеживаемые АЗС:\n"]

    for number, address in STATIONS.items():
        lines.append(f"ID {number} — {address}")

    await update.message.reply_text(
        "\n".join(lines)
    )


async def settings(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    await update.message.reply_text(
        "Настройки мониторинга:\n\n"
        "Период проверки: 5 минут\n"
        "Топливо: АИ-92 и АИ-95\n"
        "АЗС: 4\n"
        "Уведомления: появление и исчезновение топлива\n"
    )


async def monitor(app: Application):
    while True:
        try:
            current = await asyncio.to_thread(
                fetch_snapshot
            )

            previous = state.get("snapshot")

            if previous is not None:
                for station_id, address in STATIONS.items():
                    key = str(station_id)

                    old_values = previous.get(key, {})
                    new_values = current.get(key, {})

                    for fuel_id, fuel_name in FUELS.items():
                        old = old_values.get(fuel_id)
                        new = new_values.get(fuel_id)

                        if old is None or new is None:
                            continue

                        if old == new:
                            continue

                        if new is True:
                            message = (
                                "🟢 ПОЯВИЛОСЬ ТОПЛИВО!\n\n"
                                f"АЗС: {address}\n"
                                f"Топливо: {fuel_name}"
                            )
                        else:
                            message = (
                                "🔴 ТОПЛИВО ЗАКОНЧИЛОСЬ!\n\n"
                                f"АЗС: {address}\n"
                                f"Топливо: {fuel_name}"
                            )

                        for chat_id in list(state["chats"]):
                            try:
                                await app.bot.send_message(
                                    chat_id=chat_id,
                                    text=message,
                                )
                            except Exception:
                                logger.exception(
                                    "Не удалось отправить уведомление"
                                )

            state["snapshot"] = current
            save_state()

            logger.info("Проверка топлива завершена")

        except Exception:
            logger.exception("Ошибка мониторинга")

        await asyncio.sleep(POLL_SECONDS)


async def post_init(app: Application):
    app.create_task(monitor(app))


def main():
    if not TOKEN:
        raise RuntimeError(
            "Не задан BOT_TOKEN"
        )

    app = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("gasstations", gasstations))
    app.add_handler(CommandHandler("settings", settings))

    logger.info("Бот запускается")

    app.run_polling()


if __name__ == "__main__":
    main()
