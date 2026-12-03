import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

URL = "https://gpnbonus.ru/api/stations/list"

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

request = Request(
    URL,
    data=b"{}",
    method="POST",
    headers={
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
    },
)

try:
    with urlopen(request, timeout=30) as response:
        body = response.read().decode("utf-8")
        data = json.loads(body)

        print("УСПЕХ: соединение с API установлено.")
        print("HTTP статус:", response.status)

        if not isinstance(data, dict) or not isinstance(data.get("stations"), list):
            raise ValueError("Неожиданный формат ответа API")

        stations = {
            str(item.get("id")): item
            for item in data["stations"]
            if isinstance(item, dict)
        }

        print("Всего АЗС в ответе:", len(data["stations"]))
        print("\\nНаличие на наших АЗС:")

        for station_id, address in STATIONS.items():
            station = stations.get(str(station_id))
            print(f"\\n{address} (ID {station_id})")

            if station is None:
                print("  Станция не найдена в ответе API")
                continue

            oils = station.get("oils")
            for fuel_id, fuel_name in FUELS.items():
                value = oils.get(fuel_id) if isinstance(oils, dict) else None

                if value is True:
                    label = "ЕСТЬ"
                elif value is False:
                    label = "НЕТ"
                else:
                    label = "НЕТ ДАННЫХ"

                print(f"  {fuel_name}: {label}")

except HTTPError as error:
    print("HTTP ошибка:", error.code)
    print(error.read().decode("utf-8", errors="replace")[:1000])

except Exception as error:
    print("ОШИБКА:", repr(error))
