import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

url = url = "https://proxy.cors.dev/https://gpnbonus.ru/api/stations/list"

request = Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://gpnbonus.ru/"
    }
)

try:
    with urlopen(request, timeout=15) as response:
        body = response.read().decode("utf-8")

        print("УСПЕХ! Соединение установлено.")
        print("HTTP статус:", response.status)

        data = json.loads(body)
        print("Тип ответа:", type(data).__name__)

        if isinstance(data, dict):
            print("Ключи ответа:", list(data.keys()))

        elif isinstance(data, list):
            print("Количество элементов:", len(data))

        print("Начало ответа:")
        print(body[:1500])

except HTTPError as error:
    print("HTTP ошибка:", error.code)
    print(error.read().decode("utf-8")[:1000])

except Exception as error:
    print("ОШИБКА СОЕДИНЕНИЯ:", repr(error))


