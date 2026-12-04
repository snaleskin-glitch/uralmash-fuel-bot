import json
import urllib.request

URL = "https://tboo.ru/gpn/data.json"
TARGETS = ("Фронтовых Бригад", "Космонавтов", "Кислородная", "Коммунистическая")
NUMBERS = ("АЗС №6", "АЗС №16", "АЗС №41", "АЗС №131")

def walk(value, path="$"):
    if isinstance(value, dict):
        yield path, value
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, f"{path}[{i}]")

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})

try:
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
        print("HTTP:", response.status)
        print("Размер:", len(raw), "байт")

    data = json.loads(raw.decode("utf-8-sig"))
    print("Корневой тип:", type(data).__name__)
    if not isinstance(data, dict):
        raise ValueError("Ожидался JSON-объект")

    print("Обновление данных:", data.get("updated"))
    for key, value in data.items():
        if isinstance(value, list):
            print(f"СТРУКТУРА {key}: list, элементов={len(value)}")
            if value:
                print(f"ПРИМЕР {key}[0]:", json.dumps(value[0], ensure_ascii=False)[:1800])
        elif isinstance(value, dict):
            print(f"СТРУКТУРА {key}: dict, ключи={list(value.keys())[:30]}")
        else:
            print(f"СТРУКТУРА {key}: {type(value).__name__}={str(value)[:100]}")

    stations = data.get("stations", [])
    ekb = [
        s for s in stations
        if "екатеринбург" in str(s.get("c", "")).casefold()
        and str(s.get("b", "")).upper() == "GPN"
    ]
    matches = [
        s for s in ekb
        if any(target.casefold() in str(s.get("a", "")).casefold() for target in TARGETS)
    ]
    print("\nАЗС Газпромнефть в Екатеринбурге:", len(ekb))
    print("Совпадения по нужным улицам:", len(matches))

    for s in matches:
        print("\n--- СТАНЦИЯ ---")
        print(json.dumps(s, ensure_ascii=False))

    print("\n--- СВЯЗАННЫЕ ЗАПИСИ ВО ВСЕХ РАЗДЕЛАХ ---")
    needles = ("фронтовых бригад", "космонавтов", "кислородная", "коммунистическая")
    for section in ("pay_enriched", "limq_enriched"):
        found = 0
        for path, obj in walk(data.get(section)):
            serialized = json.dumps(obj, ensure_ascii=False).casefold()
            if any(n in serialized for n in needles) or any(n.casefold() in serialized for n in NUMBERS):
                print(f"{section} {path}: {json.dumps(obj, ensure_ascii=False)[:2500]}")
                found += 1
                if found >= 30:
                    break
        print(f"Найдено записей в {section}:", found)

except Exception as e:
    print("ОШИБКА:", repr(e))
    raise
