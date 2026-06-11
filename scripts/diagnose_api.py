"""
Диагностика API ключа.
Показывает детальную информацию о том, что именно возвращает сервер.
"""
import requests
import json

# Берём из config/settings.yaml
API_KEY = "syn_71a55d03a81ce82a459d691f00d621d6"
BASE_URL = "https://api.synthetic.new/openai/v1"
MODEL = "hf:moonshotai/Kimi-K2.6"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

print("=" * 50)
print(f"URL: {BASE_URL}")
print(f"Model: {MODEL}")
print(f"Key length: {len(API_KEY)}")
print("=" * 50)

# Test 1: GET /models
print("\n[Test 1] GET /models")
try:
    r = requests.get(f"{BASE_URL}/models", headers=headers, timeout=15)
    print(f"  Status: {r.status_code}")
    print(f"  Response: {r.text[:300]}")
except Exception as e:
    print(f"  ERROR: {e}")

# Test 2: POST /chat/completions (как в validate_api_key)
print("\n[Test 2] POST /chat/completions (validation-style)")
try:
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": "test"}],
        "max_tokens": 1
    }
    r = requests.post(f"{BASE_URL}/chat/completions", headers=headers, json=payload, timeout=15)
    print(f"  Status: {r.status_code}")
    print(f"  Response: {r.text[:500]}")
except Exception as e:
    print(f"  ERROR: {e}")

# Test 3: POST /chat/completions (real request)
print("\n[Test 3] POST /chat/completions (real preset request)")
try:
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "Ты — эксперт по звукорежиссуре."},
            {"role": "user", "content": "Создай настройки EQ для рок-гитары в стиле Nirvana."}
        ],
        "temperature": 0.7,
        "max_tokens": 2000
    }
    r = requests.post(f"{BASE_URL}/chat/completions", headers=headers, json=payload, timeout=60)
    print(f"  Status: {r.status_code}")
    print(f"  Response: {r.text[:800]}")
    if r.status_code == 200:
        data = r.json()
        content = data['choices'][0]['message']['content']
        print(f"\n  Content preview:\n{content[:500]}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n" + "=" * 50)
print("Diagnostics complete.")
