"""
Configuration utilities
"""

import os
import yaml
from typing import Dict, Any


class Config:
    """Класс для работы с конфигурацией"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config_path = config_path
        self._data: Dict[str, Any] = {}
        self.load()
    
    def load(self):
        """Загружает конфигурацию из YAML"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._data = yaml.safe_load(f) or {}
        else:
            self._data = self._get_defaults()
    
    def _get_defaults(self) -> Dict:
        """Возвращает конфигурацию по умолчанию"""
        return {
            'app': {
                'name': 'Vibe Sound Production',
                'version': '1.0.0',
                'debug': False
            },
            'ai': {
                'provider': 'kimi',
                'model': 'kimi-k2-6',
                'api_key': '',
                'temperature': 0.7,
                'max_tokens': 4096
            },
            'vst': {
                'scan_paths': [
                    "C:\\Program Files\\Common Files\\VST3",
                    "C:\\Program Files\\VSTPlugins"
                ],
                'file_extensions': ['.dll', '.vst3']
            },
            'fl_studio': {
                'executable_path': '',
                'automation_delay': 0.5,
                'backend': 'uia',  # 'uia' или 'legacy'
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/vibe_sound.log'
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Получает значение по ключу (dot notation supported: 'ai.model')"""
        keys = key.split('.')
        value = self._data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """Устанавливает значение по ключу"""
        keys = key.split('.')
        target = self._data
        
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        
        target[keys[-1]] = value
    
    def save(self):
        """Сохраняет конфигурацию"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self._data, f, default_flow_style=False, allow_unicode=True)
    
    def to_dict(self) -> Dict:
        """Возвращает конфигурацию как словарь"""
        return self._data.copy()
    
    def get_vst_config(self) -> Dict:
        """Возвращает конфигурацию VST"""
        return self.get('vst', {})
    
    def get_ai_config(self) -> Dict:
        """Возвращает конфигурацию AI"""
        return self.get('ai', {})
    
    def get_fl_config(self) -> Dict:
        """Возвращает конфигурацию FL Studio"""
        return self.get('fl_studio', {})
    
    def is_api_key_set(self) -> bool:
        """Проверяет, установлен ли API ключ"""
        key = self.get('ai.api_key', '')
        return bool(key) and key != 'YOUR_API_KEY_HERE'
