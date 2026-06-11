"""Тест генерации пресета через AI"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vibe_sound.utils.config import Config
from vibe_sound.ai_engine.kimi_client import KimiClient, PresetRequest

config = Config('config/settings.yaml')
client = KimiClient(
    api_key=config.get('ai.api_key'),
    base_url=config.get('ai.base_url'),
    model=config.get('ai.model')
)

req = PresetRequest(
    instrument_type='guitar',
    reference_artist='Nirvana',
    available_plugins=['Pro-Q 3', 'Saturn 2', 'Pro-R', 'SSL Channel'],
    additional_notes='Сделай звук гитары как у Nirvana, жирный, грязный, но контролируемый'
)

model = config.get('ai.model')
base_url = config.get('ai.base_url')

print('Generating preset via AI...')
print('Model:', model)
print('URL:', base_url)
print()

response = client.generate_preset(req)

if 'error' in response:
    print('ERROR:', response['error'])
    sys.exit(1)
else:
    print('SUCCESS! Response keys:', list(response.keys()))
    print()
    if 'reasoning' in response:
        print('Reasoning:', response['reasoning'][:400], '...')
        print()
    if 'chain' in response:
        print('Plugin chain:')
        for i, p in enumerate(response['chain'], 1):
            print(' ', i, p.get('name', p))
    if 'settings' in response:
        print()
        print('Settings (first 3):')
        for name, params in list(response['settings'].items())[:3]:
            print(' ', name, ':', params)
    if 'response' in response:
        print()
        print('Raw response (first 800 chars):')
        print(response['response'][:800])
