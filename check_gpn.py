import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

url = "https://gpnbonus.ru/api/stations/list"

request = Request(
    url,
    data=b"{}",
    method="POST",
    headers={
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "Origin": "https://gpnbonus.ru",
        "Referer": "https://gpnbonus.ru/fuel/refuel-map"
    }
)

try:
    with urlopen(request, timeout=25) as response:
        body = response.read().decode("utf-8")

        print("УСПЕХ! Соединение установлено.")
        print("HTTP статус:", response.status)

        data = json.loads(body)
        print("Тип ответа:", type(data).__name__)

        if isinstance(data, dict):
            print("Ключи:", list(data.keys()))
            stations = data.get("stations", [])
            print("Количество АЗС:", len(stations))

        elif isinstance(data, list):
            print("Количество элементов:", len(data))

        print("Начало ответа:")
        print(body[:1500])

except HTTPError as error:
    print("HTTP ошибка:", error.code)
    print(error.read().decode("utf-8")[:1000])

except Exception as error:
    print("ОШИБКА СОЕДИНЕНИЯ:", repr(error))
