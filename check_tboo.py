import json
import urllib.request

URL = "https://tboo.ru/gpn/data.json"
TARGETS = ("Фронтовых Бригад", "Космонавтов", "Кислородная", "Коммунистическая")

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})

try:
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
        print("HTTP:", response.status)
        print("Размер:", len(raw), "байт")

    data = json.loads(raw.decode("utf-8-sig"))
    stations = data.get("stations", []) if isinstance(data, dict) else data

    print("Обновление данных:", data.get("updated") if isinstance(data, dict) else "нет поля")
    print("Всего станций:", len(stations))

    ekb = [
        s for s in stations
        if "екатеринбург" in str(s.get("c", "")).casefold()
        and str(s.get("b", "")).upper() == "GPN"
    ]
    print("АЗС Газпромнефть в Екатеринбурге:", len(ekb))

    matches = [
        s for s in ekb
        if any(target.casefold() in str(s.get("a", "")).casefold() for target in TARGETS)
    ]
    print("Совпадения по нужным улицам:", len(matches))

    selected = matches if matches else ekb[:100]
    if not matches:
        print("Точных совпадений нет — ниже первые 100 АЗС Газпромнефть Екатеринбурга для проверки адресов.")

    for s in selected:
        print("\n---")
        print("Название:", s.get("n"))
        print("Код:", s.get("r"))
        print("Город:", s.get("c"))
        print("Адрес:", s.get("a"))
        print("Бренд:", s.get("b"))
        print("Топливо:", s.get("f"))
        print("pub:", s.get("pub"), "pt:", s.get("pt"))
        print("since:", s.get("since"))

except Exception as e:
    print("ОШИБКА:", repr(e))
    raise
