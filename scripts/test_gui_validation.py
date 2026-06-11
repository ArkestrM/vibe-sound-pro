"""
Имитация точной логики GUI валидации API ключа.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vibe_sound.ai_engine.kimi_client import KimiClient
from vibe_sound.utils.config import Config

# Загружаем как в GUI
config = Config('config/settings.yaml')
api_key = config.get('ai.api_key', '')
base_url = config.get('ai.base_url', 'https://api.moonshot.cn/v1')
model = config.get('ai.model', 'kimi-k2-6')

print(f"Config loaded:")
print(f"  api_key: {'*' * (len(api_key)-4)}{api_key[-4:]}")
print(f"  base_url: {base_url}")
print(f"  model: {model}")

print("\nCreating KimiClient (exactly as GUI does)...")
client = KimiClient(api_key=api_key, base_url=base_url, model=model)

print("Calling validate_api_key()...")
try:
    result = client.validate_api_key()
    print(f"Result: {result}")
    if result:
        print("SUCCESS: API key is valid!")
    else:
        print("FAILED: validate_api_key() returned False")
except Exception as e:
    print(f"EXCEPTION: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
