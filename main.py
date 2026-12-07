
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
    "⛽ Бензин: наличие и цены": "status",
    "🚗 Автоуслуги": "autoservices",
    "⚙️ Управление": "management",
    "📍 Список АЗС": "gasstations",
    "⚙️ Настройки": "settings",
    "🚿 Мойки самообслуживания": "self_washes",
    "🧽 Ручные автомойки": "hand_washes",
    "🤖 Автоматические мойки": "automatic_washes",
    "✨ Детейлинг и уход": "detailing",
    "🚗 Автомагазины": "autoshops",
    "🔔 Включить уведомления": "start",
    "🔕 Отключить уведомления": "stop",
    "📊 Статистика": "stats",
    "↩️ Назад": "main_menu",
}

SELF_WASHES_TEXT = """🚿 МОЙКИ САМООБСЛУЖИВАНИЯ — ОРДЖОНИКИДЗЕВСКИЙ РАЙОН

1. Мой Сам!
📍 ул. Бабушкина, 2А — парковка бывшего О'КЕЙ (сейчас Лента)
🕒 Ежедневно, 08:00–00:00
💰 По справочнику: 59 ₽/мин
☎️ +7 900 658-38-67

2. AVM
📍 ул. Фронтовых Бригад, 2Б
🕒 Круглосуточно
💰 От 100 ₽ (справочная цена)
☎️ +7 999 497-77-33

3. 100cars
📍 пр. Космонавтов, 21А
🕒 Круглосуточно
💰 Актуальный тариф не опубликован
☎️ +7 919 536-41-61

4. Мойка самообслуживания
📍 ул. Культуры, 44
🕒 Круглосуточно
💰 Уточнять на месте
☎️ +7 343 268-28-06

5. Точка самообслуживания / Star Wash (название требует уточнения)
📍 ул. Старых Большевиков, 1А, корп. 4
🕒 График не подтверждён
💰 Цена не опубликована

6. 150bar (адрес и текущий статус требуют повторной проверки)
📍 пр. Орджоникидзе, 12
🕒 График и цена требуют подтверждения

Данные собраны по открытым справочникам. Перед поездкой уточняйте работу и тарифы."""

HAND_WASHES_TEXT = """🧽 РУЧНЫЕ АВТОМОЙКИ — ОРДЖОНИКИДЗЕВСКИЙ РАЙОН

1. AQUAservice
📍 ул. Бакинских Комиссаров, 2Б
🕒 Ежедневно, 08:00–22:00
💰 Примеры: от 530 ₽; экспресс-кузов от 600 ₽
☎️ +7 343 226-13-13

2. G-studio
📍 ул. Ильича, 47
💰 В справочнике — от 500 ₽
🕒 Уточнять
☎️ Номер не подтверждён

3. DV Wash
📍 ул. Ильича, 31А
💰 В справочнике — от 500 ₽
🕒 Уточнять

4. Формула X
📍 ул. Восстания, 32Б
🕒 Ежедневно, 09:00–22:00
💰 Актуальный прайс уточнять
☎️ +7 904 167-41-82

5. DeLorean
📍 пр. Космонавтов, 64
🕒 Ежедневно, 09:00–21:00
💰 Мойка кузова — около 1 000 ₽ по опубликованному прайсу
☎️ +7 929 212-24-24

6. R66
📍 пр. Космонавтов, 64
🕒 Ежедневно, 08:00–22:00
💰 Мойка от 850 ₽
☎️ +7 343 219-05-92

7. Oasis
📍 ул. Старых Большевиков, 2АИ
🕒 Ежедневно, 09:00–21:00
💰 Уточнять
☎️ +7 992 000-16-13

8. Автобан
📍 ул. Бабушкина, 9
💰 В справочнике — от 500 ₽
🕒 Уточнять

9. Sea Car Wash
📍 пр. Космонавтов, 108Д
🕒 Ежедневно, 09:00–22:00
💰 Уточнять
☎️ +7 965 830-10-73

10. Канистра
📍 ул. Донбасская, 43
🕒 Пн–Пт 08:00–22:00; Сб–Вс 08:00–21:00
💰 Уточнять
☎️ +7 343 380-27-03

11. Феникс
📍 ул. Фронтовых Бригад, 33Б
🕒 Ежедневно, 09:00–21:00
💰 Уточнять
☎️ +7 343 253-24-44

12. Белая башня
📍 ул. Донбасская, 1
🕒 Ежедневно, 09:00–21:00
💰 Уточнять
☎️ +7 343 287-66-66

13. E2
📍 ул. Старых Большевиков, 2АИ
🕒 Ежедневно, 09:00–21:00
💰 Уточнять
☎️ +7 343 272-46-06

14. На Районе
📍 ул. Стахановская, 66
🕒 Ежедневно, 09:00–22:00
💰 Уточнять
☎️ +7 922 030-12-99

15. ZaCar
📍 ул. Восстания, 48
🕒 Ежедневно, 08:00–22:00
💰 Актуальный прайс уточнять
☎️ +7 343 290-94-84

16. Автомойка на Победы
📍 ул. Победы, 115
🕒 Ежедневно, 09:00–21:00
💰 Уточнять
☎️ +7 922 188-43-13

17. Океан
📍 ул. Шефская, 122
🕒 Круглосуточно
💰 Мойка от 650 ₽
☎️ +7 343 253-20-50

18. Автомойка
📍 пр. Космонавтов, 107Б
🕒 Ежедневно, 09:00–20:00
💰 Уточнять
☎️ +7 902 583-58-45

19. Автомойка
📍 ул. Учителей, 38АД
🕒 Ежедневно, 10:00–20:00
💰 Уточнять
☎️ +7 982 632-73-63

20. Автомойка
📍 ул. Фронтовых Бригад, 18, корп. 2
🕒 Ежедневно, 08:00–19:00
💰 Уточнять

21. Автомойка
📍 ул. Старых Большевиков, 2А, корп. 6
🕒 Пн–Сб 10:00–20:00
💰 Уточнять
☎️ +7 992 000-16-13

Примечание: некоторые карточки справочников могут относиться к одному комплексу по одному адресу. Цены зависят от автомобиля и программы."""

AUTOMATIC_WASHES_TEXT = """🤖 АВТОМАТИЧЕСКИЕ И БЕСКОНТАКТНЫЕ МОЙКИ — ОРДЖОНИКИДЗЕВСКИЙ РАЙОН

1. Aquagizer
📍 ул. Таганская, 66
🕒 Круглосуточно
☎️ +7 922 182-88-66
💰 Прайс уточнять

2. Гейзер
📍 ул. Восстания, 114А
☎️ 8 800 600-54-37
💰 Прайс и часы работы уточнять

3. Автомойка
📍 пр. Космонавтов, 107Б
🕒 Ежедневно, 09:00–20:00
☎️ +7 902 583-58-45
💰 Прайс уточнять

4. Автомойка
📍 ул. Учителей, 38АД
🕒 Ежедневно, 10:00–20:00
☎️ +7 982 632-73-63
💰 Прайс уточнять

5. Автомойка
📍 ул. Старых Большевиков, 2А, корп. 6
🕒 Пн–Сб 10:00–20:00
☎️ +7 992 000-16-13
💰 Прайс уточнять

6. Автомойка
📍 ул. Фронтовых Бригад, 18, корп. 2
🕒 Ежедневно, 08:00–19:00
💰 Прайс уточнять

7. Автомойка «Победа»
📍 ул. 40-летия Октября, 57А
☎️ +7 904 545-31-03
💰 График и прайс уточнять

8. Нептун
📍 ул. Коммунистическая, 141
💰 Тип мойки, часы и прайс требуют подтверждения

Важно: в открытых каталогах часть этих объектов обозначена как автоматическая или бесконтактная. Тип оборудования перед поездкой лучше уточнить."""

AUTOSHOPS_TEXT = """🚗 АВТОМАГАЗИНЫ И АВТОЗАПЧАСТИ
Уралмаш и ближайший Эльмаш

━━━━━━━━━━━━━━━━━━

1. Азия
📍 Донбасская, 4
Запчасти, масла, автохимия
☎️ +7 343 243-56-55

2. Сегун
📍 Кировградская, 39
Автозапчасти
☎️ +7 343 366-36-41

3. Запчасти для китайских автомобилей / Автотрон
📍 Победы, 35
Запчасти и автотовары
☎️ +7 343 287-33-87

4. Автодом Илва
📍 Бакинских Комиссаров, 68
Запчасти под заказ
☎️ +7 932 612-12-12

5. Мир автозапчастей
📍 Баумана, 6
Запчасти для иномарок, автохимия
☎️ +7 904 389-41-93

6. Корей Парк
📍 Победы, 45
Запчасти Kia и Hyundai
☎️ +7 343 226-19-99

7. Автомагазин «Экспресс»
📍 пр. Орджоникидзе, 4
Автотовары и запчасти
☎️ +7 343 327-54-18

8. Астра / Ford–Renault
📍 Донбасская, 37
Автозапчасти
☎️ +7 966 701-77-77

9. ФордУрал
📍 Ломоносова, 20Б
Запчасти и сервис Ford, Mazda, Volvo
☎️ +7 343 202-00-46

10. Автодеталь
📍 40-летия Октября, 34
Автотовары, шины и диски
☎️ +7 343 325-61-11

11. Авто Аккумуляторы
📍 пр. Космонавтов, 62
Аккумуляторы
☎️ +7 343 228-55-96

12. Маслёнка
📍 Машиностроителей, 31А
Масла, фильтры, автохимия и замена масла
☎️ +7 343 330-97-87

━━━━━━━━━━━━━━━━━━

ℹ️ Список составлен по открытым каталогам. Включены магазины, пункты выдачи интернет-магазинов и торговые точки при автосервисах. Часть адресов находится на границе Уралмаша и Эльмаша. Перед поездкой уточняйте режим работы, наличие товара и точный вход. Возможны изменения адресов и контактов."""


DETAILING_TEXT = """✨ ДЕТЕЙЛИНГ И КОМПЛЕКСНЫЙ УХОД — ОРДЖОНИКИДЗЕВСКИЙ РАЙОН

1. MSV Detailing&Wash
📍 ул. Фронтовых Бригад, 15, корп. 36
🕒 Ежедневно, ориентировочно 08:00–23:00
💰 В опубликованном прайсе отдельные услуги от 150 ₽; экспресс-мойка от 700 ₽
☎️ +7 343 333-58-38

2. Rox Глазурит
📍 ул. Фронтовых Бригад, 27А
🕒 Ежедневно, 08:30–20:30
☎️ +7 343 344-32-00
💰 Прайс уточнять

3. AutoSpa
📍 ул. Восстания, 25А
🕒 Ежедневно, 10:00–22:00
☎️ +7 965 516-13-11
💰 Прайс уточнять

4. Тон24
📍 пр. Космонавтов, 64
🕒 Ежедневно, 10:00–21:00
☎️ +7 982 661-99-99
💰 Прайс уточнять

5. Detailing House Ekb
📍 ул. Артинская, 16/1
💰 Прайс и график уточнять

6. Автохимчистка
📍 ул. Фронтовых Бригад, 33Б
🕒 Ежедневно, 10:00–22:00
💰 Прайс уточнять

Детейлинг, химчистка и защитные покрытия обычно рассчитываются индивидуально. Уточняйте стоимость до записи."""


MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("⛽ Бензин: наличие и цены")],
        [KeyboardButton("🚗 Автоуслуги")],
        [KeyboardButton("⚙️ Управление")],
    ],
    resize_keyboard=True,
)

AUTO_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("🚿 Мойки самообслуживания")],
        [KeyboardButton("🧽 Ручные автомойки")],
        [KeyboardButton("🤖 Автоматические мойки")],
        [KeyboardButton("✨ Детейлинг и уход")],
        [KeyboardButton("🚗 Автомагазины")],
        [KeyboardButton("↩️ Назад")],
    ],
    resize_keyboard=True,
)

MANAGEMENT_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("📍 Список АЗС")],
        [KeyboardButton("⚙️ Настройки")],
        [KeyboardButton("🔔 Включить уведомления")],
        [KeyboardButton("🔕 Отключить уведомления")],
        [KeyboardButton("📊 Статистика")],
        [KeyboardButton("↩️ Назад")],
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
    132: "Дублёр Сибирского тракта, 3-й км",
    136: "Дублёр Сибирского тракта, 5-й км",
    143: "Высоцкого, 1А",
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
    132: "Бензин: до 60 л за одну заправку",
    136: "Бензин: до 60 л за одну заправку",
    143: "Бензин: до 60 л за одну заправку",
}

# По умолчанию сохраняем прежний путь; Railway Volume можно подключить через STATE_DIR.
STATE_FILE = Path(os.getenv("STATE_DIR", "data")) / "state.json"
LEGACY_STATE_FILE = Path("data/state.json")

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

    # При первом подключении Railway Volume переносим прежнюю статистику
    # из ./data/state.json в постоянную папку, не затирая уже сохранённые данные.
    if not STATE_FILE.exists() and LEGACY_STATE_FILE != STATE_FILE and LEGACY_STATE_FILE.exists():
        try:
            legacy_content = LEGACY_STATE_FILE.read_text(encoding="utf-8")
            json.loads(legacy_content)  # Проверяем JSON до копирования.
            STATE_FILE.write_text(legacy_content, encoding="utf-8")
            logger.info("Перенесено старое состояние из %s в %s", LEGACY_STATE_FILE, STATE_FILE)
        except Exception:
            logger.exception("Не удалось перенести старое состояние в постоянное хранилище")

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
state.setdefault("stats", {"users": {}, "starts": 0, "commands": {}, "days": {}, "notifications": {}})
state["stats"].setdefault("users", {})
state["stats"].setdefault("starts", 0)
state["stats"].setdefault("commands", {})
state["stats"].setdefault("days", {})
state["stats"].setdefault("notifications", {})


def save_state():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp = STATE_FILE.with_suffix(".tmp")

    temp.write_text(
        json.dumps(state, ensure_ascii=False),
        encoding="utf-8",
    )

    temp.replace(STATE_FILE)


def record_activity(update: Update, command: str):
    """Записывает пользователя, активность по дням и использование разделов."""
    user = update.effective_user
    if user is None:
        return
    stats = state["stats"]
    stats.setdefault("days", {})
    user_key = str(user.id)
    now_dt = datetime.now(timezone.utc)
    now = now_dt.isoformat()
    local_day = now_dt.astimezone(timezone(timedelta(hours=5))).date().isoformat()
    record = stats["users"].setdefault(user_key, {"first_seen": now, "last_seen": now})
    record["last_seen"] = now
    record["first_name"] = user.first_name or ""
    record["last_name"] = user.last_name or ""
    record["username"] = user.username or ""
    commands = stats["commands"]
    commands[command] = commands.get(command, 0) + 1
    if command == "start":
        stats["starts"] += 1
    day = stats["days"].setdefault(local_day, {"users": [], "events": {}})
    if user_key not in day["users"]:
        day["users"].append(user_key)
    day.setdefault("events", {})
    day["events"][command] = day["events"].get(command, 0) + 1
    # Храним ежедневную детализацию за последние 90 дней, общие счётчики не удаляем.
    cutoff = (now_dt.astimezone(timezone(timedelta(hours=5))).date() - timedelta(days=90)).isoformat()
    for day_key in list(stats["days"]):
        if day_key < cutoff:
            del stats["days"][day_key]
    save_state()


def record_notification(kind: str, success: bool):
    stats = state["stats"]
    stats.setdefault("notifications", {})
    bucket = stats["notifications"].setdefault(kind, {"sent": 0, "failed": 0})
    bucket["sent" if success else "failed"] += 1
    now_dt = datetime.now(timezone.utc)
    local_day = now_dt.astimezone(timezone(timedelta(hours=5))).date().isoformat()
    day = stats.setdefault("days", {}).setdefault(local_day, {"users": [], "events": {}})
    day.setdefault("notifications", {})
    daily_bucket = day["notifications"].setdefault(kind, {"sent": 0, "failed": 0})
    daily_bucket["sent" if success else "failed"] += 1
    save_state()


async def send_tracked_notification(app: Application, chat_id: int, message: str, kind: str):
    try:
        await app.bot.send_message(chat_id=chat_id, text=message)
        record_notification(kind, True)
    except Exception:
        record_notification(kind, False)
        logger.exception("Не удалось отправить уведомление типа %s", kind)


def format_stats():
    stats = state["stats"]
    now = datetime.now(timezone.utc)
    users = list(stats["users"].values())
    active = {7: 0, 30: 0}
    active_today = 0
    new_users = {7: 0, 30: 0}
    for record in users:
        try:
            last_seen = datetime.fromisoformat(record["last_seen"])
            first_seen = datetime.fromisoformat(record["first_seen"])
            if last_seen >= now - timedelta(days=1):
                active_today += 1
            for period in (7, 30):
                if last_seen >= now - timedelta(days=period):
                    active[period] += 1
                if first_seen >= now - timedelta(days=period):
                    new_users[period] += 1
        except (KeyError, TypeError, ValueError):
            continue

    notifications = stats.get("notifications", {})
    def notification_total(kind, field):
        return notifications.get(kind, {}).get(field, 0)

    days = stats.get("days", {})
    today = datetime.now(timezone(timedelta(hours=5))).date()
    daily_lines = []
    for offset in range(6, -1, -1):
        day_key = (today - timedelta(days=offset)).isoformat()
        day = days.get(day_key, {})
        daily_lines.append(
            f"{day_key[5:]}: {len(day.get('users', []))} чел. / "
            f"{sum(day.get('events', {}).values())} действий"
        )

    labels = {
        "status": "Проверка бензина",
        "self_washes": "Мойки самообслуживания",
        "hand_washes": "Ручные автомойки",
        "automatic_washes": "Автоматические мойки",
        "detailing": "Детейлинг",
        "autoshops": "Автомагазины",
        "gasstations": "Список АЗС",
        "settings": "Настройки",
    }
    feature_counts = []
    for key, label in labels.items():
        count = stats["commands"].get(key, 0)
        if count:
            feature_counts.append((count, label))
    feature_counts.sort(reverse=True)
    popular = "\n".join(f"• {label}: {count}" for count, label in feature_counts[:5]) or "Пока нет данных"

    return (
        "📊 АНАЛИТИКА «БЕНЗИН УРАЛМАШ»\n\n"
        "👥 АУДИТОРИЯ\n"
        f"Всего пользователей: {len(users)}\n"
        f"Активны сегодня: {active[1] if 1 in active else sum(1 for r in users if _seen_within(r, now, 1))}\n"
        f"Активны за 7 дней: {active[7]}\n"
        f"Активны за 30 дней: {active[30]}\n"
        f"Новых за 7 дней: {new_users[7]}\n"
        f"Новых за 30 дней: {new_users[30]}\n"
        f"Подписаны на уведомления: {len(state['chats'])}\n\n"
        "🔔 УВЕДОМЛЕНИЯ (за всё время)\n"
        f"Появление/исчезновение топлива: {notification_total('availability', 'sent')} отправлено, {notification_total('availability', 'failed')} ошибок\n"
        f"Снижение цены: {notification_total('price_drop', 'sent')} отправлено, {notification_total('price_drop', 'failed')} ошибок\n\n"
        "🔥 ПОПУЛЯРНЫЕ РАЗДЕЛЫ (за всё время)\n"
        f"{popular}\n\n"
        "📅 АКТИВНОСТЬ ПО ДНЯМ (последние 7 дней)\n"
        + "\n".join(daily_lines)
        + f"\n\n🚀 Всего запусков /start: {stats['starts']}"
    )


def _seen_within(record, now, days):
    try:
        return datetime.fromisoformat(record["last_seen"]) >= now - timedelta(days=days)
    except (KeyError, TypeError, ValueError):
        return False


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
        132: "Дублер Сибирского тракта",
        136: "Дублер Сибирского тракта",
        143: "Высоцкого",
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
        return "🟢 ЕСТЬ"

    if value is False:
        return "🔴 НЕТ"

    return "⚪ НЕТ ДАННЫХ"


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

def parse_price_number(value):
    """Возвращает цену числом для сравнения двух снимков."""
    if value in (None, ""):
        return None
    try:
        match = re.search(r"\d+(?:[.,]\d+)?", str(value))
        if not match:
            return None
        price = round(float(match.group(0).replace(",", ".")), 2)
        return price if price > 0 else None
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
        f"Отслеживаю {len(STATIONS)} АЗС Газпромнефть.\n"
        "Проверка каждые 5 минут.\n"
        "Уведомляю о появлении/исчезновении топлива и снижении цены.\n\n"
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
        f"АЗС: {len(STATIONS)}\n"
        "Лимиты: Екатеринбург — до 60 л бензина за заправку; Двуреченск — нет подтверждённых данных\n"
        "Уведомления: появление/исчезновение топлива и снижение цены\n"
    )


async def menu_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия постоянной клавиатуры, сохраняя старые команды."""
    if update.message is None or update.message.text is None:
        return
    action = MENU_BUTTONS.get(update.message.text)
    if action == "autoservices":
        record_activity(update, "autoservices")
        await update.message.reply_text(
            "🚗 Раздел автоуслуг. Выбери нужный пункт:",
            reply_markup=AUTO_KEYBOARD,
        )
    elif action == "management":
        record_activity(update, "management")
        await update.message.reply_text(
            "⚙️ Управление ботом. Выбери нужный пункт:",
            reply_markup=MANAGEMENT_KEYBOARD,
        )
    elif action == "main_menu":
        record_activity(update, "main_menu")
        await update.message.reply_text(
            "Главное меню:",
            reply_markup=MAIN_KEYBOARD,
        )
    elif action == "status":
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
    elif action == "automatic_washes":
        record_activity(update, "automatic_washes")
        await update.message.reply_text(AUTOMATIC_WASHES_TEXT, reply_markup=MAIN_KEYBOARD)
    elif action == "detailing":
        record_activity(update, "detailing")
        await update.message.reply_text(DETAILING_TEXT, reply_markup=MAIN_KEYBOARD)
    elif action == "autoshops":
        record_activity(update, "autoshops")
        await update.message.reply_text(AUTOSHOPS_TEXT, reply_markup=MAIN_KEYBOARD)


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
                        old_price = parse_price_number(
                            old_values.get("_prices", {}).get(fuel_id)
                        )
                        new_price = parse_price_number(
                            new_values.get("_prices", {}).get(fuel_id)
                        )

                        # Уведомляем только о подтверждённом снижении цены:
                        # обе цены должны присутствовать в двух последовательных снимках.
                        if (
                            old_price is not None
                            and new_price is not None
                            and new_price < old_price
                        ):
                            decrease = round(old_price - new_price, 2)
                            price_message = (
                                "📉 БЕНЗИН ПОДЕШЕВЕЛ!\n\n"
                                f"АЗС: {address}\n"
                                f"Топливо: {fuel_name}\n"
                                f"Было: {old_price:.2f} ₽\n"
                                f"Стало: {new_price:.2f} ₽\n"
                                f"Снижение: −{decrease:.2f} ₽ за литр"
                            )
                            for chat_id in list(state["chats"]):
                                await send_tracked_notification(
                                    app, chat_id, price_message, "price_drop"
                                )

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
                            await send_tracked_notification(
                                app, chat_id, message, "availability"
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
