"""End-to-end тест AI-генерации пресета"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vibe_sound.preset_builder.builder import PresetBuilder
from vibe_sound.ai_engine.ai_response_parser import parse_ai_response

# Симулируем AI-ответ (raw text, как в реальности)
raw = {
    'response': 'Для звука гитары Nirvana используй: Pro-Q 3 (EQ), Saturn 2 (сатурация), SSL Channel (компрессия), Pro-R (реверб)',
    'raw': True
}

parsed = parse_ai_response(raw, instrument='guitar', style='Nirvana')
print('Parsed source:', parsed['source'])
print('Chain:', [p['name'] for p in parsed['chain']])

builder = PresetBuilder(presets_dir='test_presets_temp')
preset = builder.create_preset_from_ai_response(
    parsed,
    name='guitar_Nirvana_test',
    instrument='guitar',
    style='Nirvana'
)

print()
print('Preset created:', preset.name)
print('Plugins:', [p.plugin_name for p in preset.plugins])
print('Test PASSED')
