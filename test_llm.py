import asyncio, os
from dotenv import load_dotenv
import httpx

load_dotenv()

BASE = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
MODEL = os.getenv("LLM_MODEL", "").strip()
KEY = os.getenv("LLM_API_KEY", "").strip()

print(f"BASE_URL = {BASE!r}")
print(f"MODEL    = {MODEL!r}")
print(f"API_KEY  = {'ПУСТО' if not KEY else KEY[:6] + '...' + KEY[-4:]}")
print("-" * 50)

if not KEY or KEY.startswith("sk-your"):
    print("❌ В .env не вписан настоящий ключ (стоит placeholder или пусто).")
    raise SystemExit

async def main():
    url = f"{BASE}/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"}
    payload = {"model": MODEL, "messages": [{"role": "user", "content": "Ответь одним словом: работает?"}]}
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(url, headers=headers, json=payload)
    except Exception as e:
        print(f"❌ Не соединиться с {url}\n   {e!r}")
        return
    if r.status_code != 200:
        print(f"❌ HTTP {r.status_code}\n   Ответ провайдера: {r.text[:600]}")
        return
    print("✅ УСПЕХ. Ответ модели:", r.json()["choices"][0]["message"]["content"])

asyncio.run(main())