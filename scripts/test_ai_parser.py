"""Тест парсера AI-ответов"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vibe_sound.ai_engine.ai_response_parser import parse_ai_response

# Симулируем raw-ответ (что вернула модель)
raw_response = {
    "response": """Вот детальные настройки для обработки гитары в стиле Nirvana с использованием доступных плагинов: Pro-Q 3, Saturn 2, Pro-R, SSL Channel.

Для начала используем Pro-Q 3 как эквалайзер, затем Saturn 2 для сатурации, SSL Channel для компрессии и Pro-R для реверберации.""",
    "raw": True
}

print("Testing AI response parser...")
result = parse_ai_response(raw_response, instrument="guitar", style="rock")

print(f"Source: {result['source']}")
print(f"Reasoning: {result['reasoning'][:100]}...")
print(f"Chain ({len(result['chain'])} plugins):")
for p in result['chain']:
    print(f"  {p['order']}. {p['name']}")
print(f"Settings keys: {list(result['settings'].keys())}")
