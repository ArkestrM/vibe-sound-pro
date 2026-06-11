"""
Парсер ответов AI.
Обрабатывает два формата:
  1. JSON (chain, settings, reasoning) — структурированный ответ
  2. Raw text — извлекаем плагины и советы из текста
"""

import re
from typing import Dict, List, Optional


def extract_plugins_from_text(text: str, available_plugins: List[str]) -> List[str]:
    """Извлекает упомянутые плагины из текстового ответа AI"""
    found = []
    text_lower = text.lower()
    for plugin in available_plugins:
        if plugin.lower() in text_lower:
            found.append(plugin)
    return found


def parse_ai_response(response: Dict, instrument: str, style: str) -> Dict:
    """
    Универсальный парсер ответа AI.
    Возвращает стандартизированную структуру для PresetBuilder.
    """
    if 'error' in response:
        return {'error': response['error']}

    result = {
        'ai_text': '',
        'chain': [],
        'settings': {},
        'reasoning': '',
        'source': 'ai',
    }

    # Формат 1: структурированный JSON
    if 'chain' in response and isinstance(response['chain'], list):
        result['chain'] = response['chain']
        result['settings'] = response.get('settings', {})
        result['reasoning'] = response.get('reasoning', '')
        return result

    # Формат 2: raw текст (reasoning_content)
    text = response.get('response', '') or response.get('reasoning', '') or str(response)
    result['ai_text'] = text
    result['reasoning'] = text[:500]
    result['source'] = 'ai_text'

    # Пытаемся извлечь плагины из текста (эвристика)
    common_plugins = [
        'Pro-Q 3', 'Pro-C 2', 'Pro-L 2', 'Pro-R', 'Saturn 2',
        'SSL Channel', 'SSL G-Channel', 'LA-2A', '1176',
        'FabFilter', 'Waves', 'iZotope', 'Valhalla',
        'Serum', 'Sylenth1', 'Massive', 'Kontakt',
        'Neutron', 'Ozone', 'Nectar', 'VocalSynth',
        'EchoBoy', 'Decapitator', 'Devil-Loc',
    ]
    found = extract_plugins_from_text(text, common_plugins)

    # Строим цепочку из найденных плагинов
    for i, name in enumerate(found[:6], 1):
        result['chain'].append({'name': name, 'order': i})
        result['settings'][name] = {'enabled': True}

    return result
