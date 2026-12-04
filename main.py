
import os
import json
import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Настройки
TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID_RAW = os.getenv("OWNER_ID", "").strip()
try:
    OWNER_ID = int(OWNER_ID_RAW) if OWNER_ID_RAW else None
except ValueError:
    OWNER_ID = None

API_URL = "https://tboo.ru/gpn/data.json"

MENU_BUTTONS = {
    "⛽ Наличие и цены": "status",
    "📍 Список АЗС": "gasstations",
    "⚙️ Настройки": "settings",
    "🚿 Мойки самообслуживания": "self_washes",
    "🧽 Обычные автомойки": "hand_washes",
    "🔔 Включить уведомления": "start",
    "🔕 Отключить уведомления": "stop",
    "📊 Статистика": "stats",
}

SELF_WASHES_TEXT = """🚿 МОЙКИ САМООБСЛУЖИВАНИЯ — УРАЛМАШ

1. Мой Сам!
📍 ул. Бабушкина, 2А — парковка бывшего О'КЕЙ (сейчас Лента)
🕒 Ежедневно, 08:00–00:00
💰 По справочнику: 59 ₽/мин
☎️ +7 900 658-38-67

2. 150bar
📍 пр. Орджоникидзе, 12
🕒 Круглосуточно
💰 80–380 ₽
☎️ +7 343 200-11-22

3. 100cars
📍 пр. Космонавтов, 21А
🕒 Круглосуточно
💰 Цена уточняется на месте
☎️ +7 923 000-15-32

4. AVM
📍 ул. Фронтовых Бригад, 2Б
🕒 Круглосуточно
💰 От 100 ₽ (по справочнику)
☎️ +7 999 497-77-33

5. GEIZER
📍 ул. Ильича, 31А
🕒 Круглосуточно
💰 Цена уточняется на месте
☎️ +7 982 600-97-77

Цены и режим работы могут меняться. Перед поездкой лучше уточнить их по телефону или на месте."""

HAND_WASHES_TEXT = """🧽 ОБЫЧНЫЕ АВТОМОЙКИ — УРАЛМАШ

1. AQUAservice
📍 ул. Бакинских Комиссаров, 2Б
🕒 Ежедневно, 08:00–22:00
💰 Примеры цен: от 530 ₽
☎️ +7 343 226-13-13

2. ZaCar
📍 ул. Восстания, 48
🕒 Ежедневно, 08:00–22:00
💰 Актуальный прайс уточняется
☎️ +7 343 290-94-84

3. Автомойка на Победе
📍 ул. Победы, 115
💰 Ориентир — от 450 ₽ (по справочнику)
☎️ +7 922 188-43-13
🕒 Часы работы лучше уточнить

4. GiMavto
📍 ул. Ильича, 47
🕒 Ежедневно, 09:00–21:00
💰 Актуальный прайс уточняется
☎️ +7 922 129-46-78

Цены зависят от класса автомобиля и выбранного комплекса. Перед поездкой уточняйте стоимость и график по телефону."""


MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("⛽ Наличие и цены")],
        [KeyboardButton("📍 Список АЗС"), KeyboardButton("⚙️ Настройки")],
        [KeyboardButton("🚿 Мойки самообслуживания")],
        [KeyboardButton("🧽 Обычные автомойки")],
        [KeyboardButton("🔔 Включить уведомления"), KeyboardButton("🔕 Отключить уведомления")],
        [KeyboardButton("📊 Статистика")],
    ],
    resize_keyboard=True,
)

POLL_SECONDS = 300
CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15

STATIONS = {
    41: "Фронтовых Бригад, 14А",
    6: "Космонавтов, 102",
    16: "Кислородная, 7/1",
    131: "Коммунистическая, 139",
    20: "Двуреченск, Заводская, 2",
}

FUELS = {
    "92": "АИ-92",
    "95": "АИ-95",
}

# Лимиты отпуска бензина по подтверждённой информации горячей линии.
# Для Екатеринбурга подтверждено до 60 л; для Двуреченска данных нет.
LIMITS = {
    41: "Бензин: до 60 л за одну заправку",
    6: "Бензин: до 60 л за одну заправку",
    16: "Бензин: до 60 л за одну заправку",
    131: "Бензин: до 60 л за одну заправку",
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
state.setdefault("chats", [])
state.setdefault("snapshot", None)
state.setdefault("stats", {"users": {}, "starts": 0, "commands": {}})
state["stats"].setdefault("users", {})
state["stats"].setdefault("starts", 0)
state["stats"].setdefault("commands", {})


def save_state():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp = STATE_FILE.with_suffix(".tmp")

    temp.write_text(
        json.dumps(state, ensure_ascii=False),
        encoding="utf-8",
    )

    temp.replace(STATE_FILE)


def record_activity(update: Update, command: str):
    """Сохраняет статистику использования по Telegram user ID."""
    user = update.effective_user
    if user is None:
        return
    stats = state["stats"]
    user_key = str(user.id)
    now = datetime.now(timezone.utc).isoformat()
    record = stats["users"].setdefault(user_key, {"first_seen": now, "last_seen": now})
    record["last_seen"] = now
    record["first_name"] = user.first_name or ""
    record["last_name"] = user.last_name or ""
    record["username"] = user.username or ""
    commands = stats["commands"]
    commands[command] = commands.get(command, 0) + 1
    if command == "start":
        stats["starts"] += 1
    save_state()


def format_stats():
    stats = state["stats"]
    now = datetime.now(timezone.utc)
    active_7d = 0
    for record in stats["users"].values():
        try:
            if datetime.fromisoformat(record["last_seen"]) >= now - timedelta(days=7):
                active_7d += 1
        except (KeyError, TypeError, ValueError):
            continue
    commands = stats["commands"]
    return (
        "📊 Статистика бота «Бензин Уралмаш»\n\n"
        f"👥 Всего пользователей: {len(stats['users'])}\n"
        f"🔔 Активных подписок: {len(state['chats'])}\n"
        f"📅 Пользовались за 7 дней: {active_7d}\n"
        f"🚀 Всего запусков /start: {stats['starts']}\n\n"
        "Использование команд:\n"
        f"/status: {commands.get('status', 0)}\n"
        f"/start: {commands.get('start', 0)}\n"
        f"/stop: {commands.get('stop', 0)}\n"
        f"/gasstations: {commands.get('gasstations', 0)}\n"
        f"/settings: {commands.get('settings', 0)}"
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Твой Telegram ID: {update.effective_user.id}")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if OWNER_ID is None or user is None or user.id != OWNER_ID:
        await update.message.reply_text("Эта команда доступна только владельцу бота.")
        return
    record_activity(update, "stats")
    await update.message.reply_text(format_stats())


async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if OWNER_ID is None or user is None or user.id != OWNER_ID:
        await update.message.reply_text("Эта команда доступна только владельцу бота.")
        return

    record_activity(update, "users")
    users = state["stats"]["users"]
    if not users:
        await update.message.reply_text("Пока пользователей нет.")
        return

    lines = ["👥 Пользователи бота:\n"]
    for user_id, record in sorted(
        users.items(),
        key=lambda item: item[1].get("last_seen", ""),
        reverse=True,
    ):
        name = " ".join(
            part for part in (
                record.get("first_name", ""),
                record.get("last_name", ""),
            ) if part
        ) or "Имя не указано"
        username = f" (@{record['username']})" if record.get("username") else ""
        first_seen = record.get("first_seen", "неизвестно")
        last_seen = record.get("last_seen", "неизвестно")
        lines.append(
            f"• {name}{username}\n"
            f"  ID: {user_id}\n"
            f"  Первый визит: {first_seen[:10]}\n"
            f"  Последний визит: {last_seen[:10]}\n"
        )

    await update.message.reply_text("\n".join(lines))


def fetch_snapshot():
    """Получает наличие топлива из публичного JSON карты «Топливо рядом».
    В поле f третий элемент: 1 — есть, 0 — нет.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://tboo.ru/gpn/",
    }
    expected_ids = set(STATIONS)
    address_hints = {
        41: "Фронтовых Бригад",
        6: "Космонавтов",
        16: "Кислородная",
        131: "Коммунистическая",
        20: "Заводская",
    }
    last_error = None

    for attempt in range(1, 4):
        try:
            logger.info("Запрос наличия топлива: GET %s (попытка %s/3)", API_URL, attempt)
            response = requests.get(API_URL, headers=headers, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
            logger.info("Ответ карты топлива: HTTP %s, %s байт", response.status_code, len(response.content))
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("stations"), list):
                raise ValueError("Неожиданный формат JSON: отсутствует массив stations")

            found = {}
            for station in data["stations"]:
                if not isinstance(station, dict):
                    continue
                if str(station.get("b", "")).upper() != "GPN":
                    continue
                station_address = str(station.get("a", ""))
                station_city = str(station.get("c", ""))
                name_match = re.search(r"№\s*0*(\d+)", str(station.get("n", "")))
                station_id = int(name_match.group(1)) if name_match else None

                # Для Двуреченска дополнительно ищем по адресу:
                # в разных выгрузках номер станции может быть записан иначе.
                if station_id != 20 and "двуреченск" in (station_address + " " + station_city).casefold() and "заводская" in station_address.casefold():
                    station_id = 20

                if station_id not in expected_ids:
                    continue
                if address_hints[station_id].casefold() not in (station_address + " " + station_city).casefold():
                    continue

                fuel_flags = {}
                fuel_prices = {}
                for item in station.get("f", []):
                    if not isinstance(item, list) or len(item) < 3:
                        continue
                    code, raw_price, raw_flag = str(item[0]), item[1], item[2]
                    if code not in FUELS:
                        continue
                    if raw_flag in (0, 1, False, True):
                        fuel_flags[code] = bool(raw_flag)
                    elif str(raw_flag).strip() in ("0", "1"):
                        fuel_flags[code] = str(raw_flag).strip() == "1"

                    if raw_price not in (None, ""):
                        fuel_prices[code] = raw_price

                found[str(station_id)] = {
                    **{code: fuel_flags.get(code) for code in FUELS},
                    "_prices": fuel_prices,
                }
                logger.info("Найдена %s: %s", station.get("n"), found[str(station_id)])

            missing = sorted(expected_ids - {int(key) for key in found})
            logger.info("Данные обновлены: %s; найдено наших АЗС: %s из %s", data.get("updated", "неизвестно"), len(found), len(STATIONS))
            if missing:
                logger.warning("Не найдены наши АЗС: %s", ", ".join(map(str, missing)))
            if not found:
                raise ValueError("Не найдена ни одна отслеживаемая АЗС")
            return found
        except (requests.RequestException, ValueError) as error:
            last_error = error
            logger.warning("Ошибка получения данных (попытка %s/3): %s", attempt, error)
            if attempt < 3:
                import time
                time.sleep(attempt * 3)
    raise RuntimeError("Не удалось получить данные карты после 3 попыток: " + str(last_error))

def fuel_text(value):
    if value is True:
        return "ЕСТЬ"

    if value is False:
        return "НЕТ"

    return "НЕТ ДАННЫХ"


def format_price(value):
    """Форматирует цену из API; при отсутствии корректной цены возвращает None."""
    if value in (None, ""):
        return None
    try:
        match = re.search(r"\d+(?:[.,]\d+)?", str(value))
        if not match:
            return None
        price = float(match.group(0).replace(",", "."))
        if price <= 0:
            return None
        return f"{price:.2f}".replace(".", ",") + " ₽"
    except (TypeError, ValueError):
        return None


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    record_activity(update, "start")
    chat_id = update.effective_chat.id

    if chat_id not in state["chats"]:
        state["chats"].append(chat_id)
        save_state()

    await update.message.reply_text(
        "Привет! Я бот «Бензин Уралмаш».\n\n"
        "Подписка на уведомления включена.\n"
        "Отслеживаю 5 АЗС Газпромнефть.\n"
        "Проверка каждые 5 минут.\n\n"
        "Команды:\n"
        "/status — наличие топлива\n"
        "/gasstations — список АЗС\n"
        "/settings — настройки\n"
        "/stop — отключить уведомления",
        reply_markup=MAIN_KEYBOARD,
    )


async def stop(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    record_activity(update, "stop")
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
    record_activity(update, "status")
    await update.message.reply_text(
        "Проверяю данные карты..."
    )

    try:
        snapshot = await asyncio.to_thread(fetch_snapshot)

        lines = ["Текущая ситуация на АЗС:\n"]

        for station_id, address in STATIONS.items():
            values = snapshot.get(str(station_id), {})

            lines.append(f"📍 {address}")
            limit_text = LIMITS.get(station_id)
            lines.append(f"⛽ Лимит: {limit_text}" if limit_text else "⛽ Лимит: нет подтверждённых данных")

            for fuel_id, fuel_name in FUELS.items():
                value = values.get(fuel_id)
                price = format_price(values.get("_prices", {}).get(fuel_id))
                line = f"{fuel_name}: {fuel_text(value)}"
                if price:
                    line += f" — {price}"
                lines.append(line)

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
    record_activity(update, "gasstations")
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
    record_activity(update, "settings")
    await update.message.reply_text(
        "Настройки мониторинга:\n\n"
        "Период проверки: 5 минут\n"
        "Топливо: АИ-92 и АИ-95\n"
        "АЗС: 5\n"
        "Лимиты: Екатеринбург — до 60 л бензина за заправку; Двуреченск — нет подтверждённых данных\n"
        "Уведомления: появление и исчезновение топлива\n"
    )


async def menu_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия постоянной клавиатуры, сохраняя старые команды."""
    if update.message is None or update.message.text is None:
        return
    action = MENU_BUTTONS.get(update.message.text)
    if action == "status":
        await status(update, context)
    elif action == "gasstations":
        await gasstations(update, context)
    elif action == "settings":
        await settings(update, context)
    elif action == "start":
        await start(update, context)
    elif action == "stop":
        await stop(update, context)
    elif action == "stats":
        await stats_command(update, context)
    elif action == "self_washes":
        record_activity(update, "self_washes")
        await update.message.reply_text(SELF_WASHES_TEXT, reply_markup=MAIN_KEYBOARD)
    elif action == "hand_washes":
        record_activity(update, "hand_washes")
        await update.message.reply_text(HAND_WASHES_TEXT, reply_markup=MAIN_KEYBOARD)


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
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_button))

    logger.info("Бот запускается")

    app.run_polling()


if __name__ == "__main__":
    main()
