"""
Preset Builder Module
Создание и управление предустановками звука
"""

import json
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class PluginSetting:
    """Настройка конкретного плагина"""
    plugin_name: str
    parameters: Dict[str, float]
    enabled: bool = True
    mix: float = 100.0


@dataclass
class ProcessingChain:
    """Цепочка обработки"""
    name: str
    instrument: str
    style: str
    plugins: List[PluginSetting]
    description: str = ""
    
    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'instrument': self.instrument,
            'style': self.style,
            'description': self.description,
            'plugins': [
                {
                    'plugin_name': p.plugin_name,
                    'parameters': p.parameters,
                    'enabled': p.enabled,
                    'mix': p.mix
                }
                for p in self.plugins
            ]
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ProcessingChain':
        plugins = [
            PluginSetting(
                plugin_name=p['plugin_name'],
                parameters=p['parameters'],
                enabled=p.get('enabled', True),
                mix=p.get('mix', 100.0)
            )
            for p in data.get('plugins', [])
        ]
        return cls(
            name=data['name'],
            instrument=data['instrument'],
            style=data['style'],
            plugins=plugins,
            description=data.get('description', '')
        )


class PresetBuilder:
    """Построитель предустановок"""
    
    def __init__(self, presets_dir: str = "presets"):
        self.presets_dir = presets_dir
        self.presets: Dict[str, ProcessingChain] = {}
        self._load_existing_presets()
    
    def _load_existing_presets(self):
        """Загружает существующие пресеты"""
        import os
        if not os.path.exists(self.presets_dir):
            os.makedirs(self.presets_dir)
            return
        
        for filename in os.listdir(self.presets_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.presets_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    preset = ProcessingChain.from_dict(data)
                    self.presets[preset.name] = preset
                except Exception as e:
                    print(f"Ошибка загрузки пресета {filename}: {e}")
    
    def create_preset_from_ai_response(self, ai_response: Dict, name: str, instrument: str, style: str) -> ProcessingChain:
        """Создает пресет из ответа AI"""
        chain_data = ai_response.get('chain', [])
        settings_data = ai_response.get('settings', {})
        
        plugins = []
        for plugin_info in chain_data:
            plugin_name = plugin_info.get('name', plugin_info.get('plugin_name', 'Unknown'))
            params = settings_data.get(plugin_name, {})
            
            # Преобразуем параметры в числовые значения
            numeric_params = {}
            for key, value in params.items():
                if isinstance(value, (int, float)):
                    numeric_params[key] = float(value)
                elif isinstance(value, str):
                    # Пытаемся извлечь число из строки
                    try:
                        numeric_params[key] = float(value.replace('dB', '').replace('%', '').strip())
                    except:
                        pass
            
            plugins.append(PluginSetting(
                plugin_name=plugin_name,
                parameters=numeric_params
            ))
        
        preset = ProcessingChain(
            name=name,
            instrument=instrument,
            style=style,
            plugins=plugins,
            description=ai_response.get('reasoning', '')
        )
        
        self.presets[name] = preset
        return preset
    
    def create_preset_from_template(self, template_name: str, instrument: str, style: str, overrides: Optional[Dict] = None) -> Optional[ProcessingChain]:
        """Создает пресет на основе шаблона"""
        templates = {
            'rock_guitar': ProcessingChain(
                name='Rock Guitar Standard',
                instrument='guitar',
                style='rock',
                plugins=[
                    PluginSetting('Pro-Q 3', {'low_gain': -2.0, 'mid_freq': 2500, 'high_gain': 1.5}),
                    PluginSetting('SSL Channel', {'threshold': -18.0, 'ratio': 4.0, 'attack': 3.0}),
                    PluginSetting('Saturn 2', {'drive': 25.0, 'mix': 30.0}),
                    PluginSetting('Pro-R', {'size': 50.0, 'decay': 2.5, 'mix': 20.0})
                ],
                description='Классическая рок-обработка гитары'
            ),
            'clean_vocals': ProcessingChain(
                name='Clean Vocals',
                instrument='vocals',
                style='pop',
                plugins=[
                    PluginSetting('Pro-Q 3', {'low_cut': 80.0, 'mid_freq': 3000, 'high_shelf': 2.0}),
                    PluginSetting('LA-2A', {'gain_reduction': 5.0, 'peak_reduction': 3.0}),
                    PluginSetting('DeEsser', {'threshold': -20.0, 'frequency': 8000}),
                    PluginSetting('Pro-R', {'size': 30.0, 'mix': 15.0})
                ],
                description='Чистая поп-обработка вокала'
            ),
            'hip_hop_drums': ProcessingChain(
                name='Hip-Hop Drums Punchy',
                instrument='drums',
                style='hip-hop',
                plugins=[
                    PluginSetting('SSL G-Channel', {'threshold': -12.0, 'ratio': 6.0, 'attack': 1.0}),
                    PluginSetting('Transient Master', {'attack': 30.0, 'sustain': -20.0}),
                    PluginSetting('Pro-Q 3', {'low_gain': 3.0, 'mid_freq': 200, 'high_gain': -1.0}),
                    PluginSetting('Pro-L 2', {'gain': 4.0, 'ceiling': -0.1})
                ],
                description='Мощные хип-хоп ударные'
            ),
            'bass_foundation': ProcessingChain(
                name='Bass Foundation',
                instrument='bass',
                style='universal',
                plugins=[
                    PluginSetting('Pro-Q 3', {'low_gain': 2.0, 'low_freq': 60, 'mid_cut': -3.0}),
                    PluginSetting('Pro-C 2', {'threshold': -20.0, 'ratio': 3.0, 'attack': 10.0}),
                    PluginSetting('Saturn 2', {'drive': 15.0, 'mix': 25.0})
                ],
                description='Базовая обработка баса'
            )
        }
        
        template = templates.get(template_name)
        if not template:
            return None
        
        # Применяем переопределения
        if overrides:
            for plugin in template.plugins:
                if plugin.plugin_name in overrides:
                    plugin.parameters.update(overrides[plugin.plugin_name])
        
        new_preset = ProcessingChain(
            name=f"{template.name} ({style})",
            instrument=instrument,
            style=style,
            plugins=template.plugins,
            description=template.description
        )
        
        self.presets[new_preset.name] = new_preset
        return new_preset
    
    def save_preset(self, name: str, filepath: Optional[str] = None):
        """Сохраняет пресет в файл JSON"""
        preset = self.presets.get(name)
        if not preset:
            print(f"Пресет {name} не найден")
            return
        
        if not filepath:
            import os
            safe_name = name.replace(' ', '_').replace('/', '_')
            filepath = os.path.join(self.presets_dir, f"{safe_name}.json")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(preset.to_dict(), f, indent=2, ensure_ascii=False)
        
        print(f"✅ Пресет сохранен: {filepath}")
    
    def save_as_fst(self, name: str, filepath: str) -> bool:
        """
        Сохраняет пресет в формате .fst (FL Studio Preset) — экспериментально.
        Формат основан на реверс-инжиниринге ILST.
        """
        import struct
        preset = self.presets.get(name)
        if not preset:
            return False
        
        try:
            data = bytearray()
            
            # Magic header "ILST" (Image-Line STate)
            data.extend(b'ILST')
            
            # Version
            data.extend(struct.pack('<I', 1))
            
            # Plugin chain name (64 bytes, null-padded)
            chain_name = preset.name.encode('utf-8')[:63]
            data.extend(chain_name)
            data.extend(b'\x00' * (64 - len(chain_name)))
            
            # Number of plugins
            data.extend(struct.pack('<I', len(preset.plugins)))
            
            # Each plugin
            for plugin in preset.plugins:
                # Plugin name (64 bytes)
                pname = plugin.plugin_name.encode('utf-8')[:63]
                data.extend(pname)
                data.extend(b'\x00' * (64 - len(pname)))
                
                # Number of parameters
                params = plugin.parameters or {}
                data.extend(struct.pack('<I', len(params)))
                
                # Parameters (name + value)
                for param_name, value in params.items():
                    # Param name (32 bytes)
                    pkey = str(param_name).encode('utf-8')[:31]
                    data.extend(pkey)
                    data.extend(b'\x00' * (32 - len(pkey)))
                    
                    # Param value (float)
                    try:
                        fval = float(value)
                    except (ValueError, TypeError):
                        fval = 0.0
                    data.extend(struct.pack('<f', fval))
            
            with open(filepath, 'wb') as f:
                f.write(bytes(data))
            
            return True
        except Exception as e:
            print(f"Ошибка создания .fst: {e}")
            return False
    
    def load_preset(self, filepath: str) -> Optional[ProcessingChain]:
        """Загружает пресет из файла"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            preset = ProcessingChain.from_dict(data)
            self.presets[preset.name] = preset
            return preset
        except Exception as e:
            print(f"Ошибка загрузки пресета: {e}")
            return None
    
    def list_presets(self) -> List[str]:
        """Возвращает список доступных пресетов"""
        return list(self.presets.keys())
    
    def get_preset(self, name: str) -> Optional[ProcessingChain]:
        """Возвращает пресет по имени"""
        return self.presets.get(name)
    
    def delete_preset(self, name: str):
        """Удаляет пресет"""
        if name in self.presets:
            del self.presets[name]
            print(f"🗑️ Пресет {name} удален")
        else:
            print(f"❌ Пресет {name} не найден")
    
    def compare_presets(self, name1: str, name2: str) -> Dict:
        """Сравнивает два пресета"""
        p1 = self.presets.get(name1)
        p2 = self.presets.get(name2)
        
        if not p1 or not p2:
            return {'error': 'Один или оба пресета не найдены'}
        
        comparison = {
            'preset1': name1,
            'preset2': name2,
            'same_instrument': p1.instrument == p2.instrument,
            'same_style': p1.style == p2.style,
            'plugins_count_diff': len(p1.plugins) - len(p2.plugins),
            'common_plugins': [],
            'unique_to_1': [],
            'unique_to_2': []
        }
        
        plugins1 = {p.plugin_name for p in p1.plugins}
        plugins2 = {p.plugin_name for p in p2.plugins}
        
        comparison['common_plugins'] = list(plugins1 & plugins2)
        comparison['unique_to_1'] = list(plugins1 - plugins2)
        comparison['unique_to_2'] = list(plugins2 - plugins1)
        
        return comparison
