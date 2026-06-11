"""Реальный end-to-end тест AI-генерации пресета через API"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vibe_sound.utils.config import Config
from vibe_sound.ai_engine.kimi_client import KimiClient, PresetRequest
from vibe_sound.ai_engine.ai_response_parser import parse_ai_response
from vibe_sound.preset_builder.builder import PresetBuilder

config = Config('config/settings.yaml')
client = KimiClient(
    api_key=config.get('ai.api_key'),
    base_url=config.get('ai.base_url'),
    model=config.get('ai.model')
)

builder = PresetBuilder(presets_dir='test_presets_temp')

req = PresetRequest(
    instrument_type='guitar',
    reference_artist='Nirvana',
    available_plugins=['Pro-Q 3', 'Saturn 2', 'Pro-R', 'SSL Channel'],
    additional_notes='Жирный, грязный звук гитары'
)

print('Generating via AI...')
raw_response = client.generate_preset(req)

if 'error' in raw_response:
    print('ERROR:', raw_response['error'])
    sys.exit(1)

print('Response received!')
print('   Keys:', list(raw_response.keys()))

# Парсим
parsed = parse_ai_response(raw_response, instrument='guitar', style='Nirvana')
print('   Source:', parsed['source'])
print('   Chain:', [p['name'] for p in parsed['chain']])

# Создаём пресет
preset = builder.create_preset_from_ai_response(
    parsed,
    name='guitar_Nirvana',
    instrument='guitar',
    style='Nirvana'
)

print()
print('PRESET CREATED!')
print('   Name:', preset.name)
print('   Plugins:', [p.plugin_name for p in preset.plugins])

if parsed.get('ai_text'):
    print()
    print('AI advice (first 400 chars):')
    print(parsed['ai_text'][:400])
