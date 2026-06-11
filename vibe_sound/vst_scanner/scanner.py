"""
VST Scanner Module
Сканирует систему на наличие установленных VST-плагинов
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class VSTPlugin:
    """Класс для хранения информации о VST-плагине"""
    name: str
    path: str
    format: str  # vst2, vst3, au
    manufacturer: str = "Unknown"
    version: str = "Unknown"
    category: str = "Unknown"
    is_instrument: bool = False
    is_effect: bool = True
    
    def to_dict(self) -> Dict:
        return asdict(self)


class VSTScanner:
    """Сканер VST-плагинов"""
    
    def __init__(self, config: Dict):
        self.scan_paths = config.get('scan_paths', [])
        self.extensions = config.get('file_extensions', ['.dll', '.vst3', '.vst'])
        self.ignore_patterns = config.get('ignore_patterns', [])
        self.plugins: List[VSTPlugin] = []
        
    def scan(self) -> List[VSTPlugin]:
        """Запускает сканирование всех путей"""
        self.plugins = []
        
        for path in self.scan_paths:
            if os.path.exists(path):
                self._scan_directory(Path(path))
                
        return self.plugins
    
    def _scan_directory(self, directory: Path):
        """Рекурсивное сканирование директории"""
        try:
            for item in directory.iterdir():
                if item.is_file() and self._is_valid_plugin(item):
                    plugin = self._create_plugin_info(item)
                    self.plugins.append(plugin)
                elif item.is_dir():
                    self._scan_directory(item)
        except PermissionError:
            pass
    
    def _is_valid_plugin(self, file_path: Path) -> bool:
        """Проверяет, является ли файл VST-плагином"""
        if file_path.suffix.lower() not in self.extensions:
            return False
            
        # Проверка игнорируемых паттернов
        name = file_path.name.lower()
        for pattern in self.ignore_patterns:
            if pattern.replace('*', '') in name:
                return False
                
        return True
    
    def _create_plugin_info(self, file_path: Path) -> VSTPlugin:
        """Создает объект VSTPlugin из пути к файлу"""
        name = file_path.stem
        ext = file_path.suffix.lower()
        
        # Определяем формат
        format_map = {
            '.dll': 'vst2',
            '.vst3': 'vst3',
            '.vst': 'vst2_mac'
        }
        
        return VSTPlugin(
            name=name,
            path=str(file_path),
            format=format_map.get(ext, 'unknown'),
            manufacturer=self._detect_manufacturer(name),
            is_instrument=self._is_instrument(name),
            is_effect=not self._is_instrument(name)
        )
    
    def _detect_manufacturer(self, name: str) -> str:
        """Определяет производителя по имени плагина"""
        manufacturers = {
            'fabfilter': 'FabFilter',
            'waves': 'Waves',
            'izotope': 'iZotope',
            'serum': 'Xfer Records',
            'sylenth': 'LennarDigital',
            'massive': 'Native Instruments',
            'kontakt': 'Native Instruments',
            'ozone': 'iZotope',
            'neutron': 'iZotope',
            'pro-q': 'FabFilter',
            'pro-c': 'FabFilter',
            'valhalla': 'Valhalla DSP',
        }
        
        name_lower = name.lower()
        for key, manufacturer in manufacturers.items():
            if key in name_lower:
                return manufacturer
        return "Unknown"
    
    def _is_instrument(self, name: str) -> bool:
        """Определяет, является ли плагин инструментом"""
        instruments = ['serum', 'sylenth', 'massive', 'kontakt', 'omnisphere', 
                      'diva', 'spire', 'pigments', 'analog', 'sampler']
        return any(inst in name.lower() for inst in instruments)
    
    def get_plugins_by_category(self, category: str) -> List[VSTPlugin]:
        """Возвращает плагины по категории"""
        return [p for p in self.plugins if p.category.lower() == category.lower()]
    
    def get_plugins_by_manufacturer(self, manufacturer: str) -> List[VSTPlugin]:
        """Возвращает плагины по производителю"""
        return [p for p in self.plugins if manufacturer.lower() in p.manufacturer.lower()]
    
    def export_to_json(self, filepath: str):
        """Экспортирует список плагинов в JSON"""
        data = [p.to_dict() for p in self.plugins]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def load_from_json(self, filepath: str):
        """Загружает список плагинов из JSON"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.plugins = [VSTPlugin(**item) for item in data]
