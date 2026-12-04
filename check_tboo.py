import json
import urllib.request

URL = "https://tboo.ru/gpn/data.json"

req = urllib.request.Request(
    URL,
    headers={"User-Agent": "Mozilla/5.0"}
)

try:
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
        print("HTTP:", response.status)
        print("Content-Type:", response.headers.get("Content-Type"))
        print("Размер:", len(raw), "байт")

    data = json.loads(raw.decode("utf-8-sig"))
    print("JSON type:", type(data).__name__)

    if isinstance(data, dict):
        print("Ключи:", list(data.keys())[:30])
        for key, value in data.items():
            if isinstance(value, list):
                print("Список:", key, "элементов:", len(value))
                if value:
                    print("Первый элемент:", str(value[0])[:1500])
                    break
    elif isinstance(data, list):
        print("Элементов:", len(data))
        if data:
            print("Первый элемент:", str(data[0])[:1500])

except Exception as e:
    print("ОШИБКА:", repr(e))
    raise
