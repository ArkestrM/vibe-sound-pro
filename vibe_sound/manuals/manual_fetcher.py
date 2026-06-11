"""
Manual Fetcher Module
Поиск и изучение официальных мануалов VST-плагинов
"""

import os
import re
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup


class ManualFetcher:
    """Поисковик и загрузчик мануалов"""
    
    def __init__(self, cache_dir: str = "cache/manuals", max_cache_age_days: int = 30):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_cache_age = max_cache_age_days * 86400  # в секундах
        
        # База данных известных мануалов
        self.known_manuals = {
            'fabfilter': {
                'base_url': 'https://www.fabfilter.com/help/',
                'products': {
                    'pro-q': 'pro-q-3',
                    'pro-c': 'pro-c-2',
                    'pro-l': 'pro-l-2',
                    'pro-mb': 'pro-mb',
                    'saturn': 'saturn-2',
                    'twin': 'twin-3',
                    'timeless': 'timeless-3'
                }
            },
            'waves': {
                'base_url': 'https://www.waves.com/plugins/',
                'search_url': 'https://www.waves.com/support/manuals'
            },
            'izotope': {
                'base_url': 'https://www.izotope.com/en/learn/products/',
                'support_url': 'https://support.izotope.com/hc/en-us'
            },
            'valhalla': {
                'base_url': 'https://valhalladsp.com/shop/reverb/',
                'docs_url': 'https://valhalladsp.com/2021/08/19/valhalla-supermassive-version-1-5-0/'
            }
        }
    
    def find_manual(self, plugin_name: str) -> Optional[Dict]:
        """Ищет мануал для плагина"""
        # 1. Проверяем кэш
        cached = self._get_cached_manual(plugin_name)
        if cached:
            return cached
        
        # 2. Ищем в базе известных производителей
        manufacturer = self._detect_manufacturer(plugin_name)
        if manufacturer and manufacturer in self.known_manuals:
            manual = self._fetch_from_manufacturer(plugin_name, manufacturer)
            if manual:
                self._cache_manual(plugin_name, manual)
                return manual
        
        # 3. Ищем через поиск
        manual = self._search_online(plugin_name)
        if manual:
            self._cache_manual(plugin_name, manual)
            return manual
        
        return None
    
    def _detect_manufacturer(self, plugin_name: str) -> Optional[str]:
        """Определяет производителя по имени плагина"""
        plugin_lower = plugin_name.lower()
        
        manufacturers = {
            'fabfilter': ['fabfilter', 'pro-q', 'pro-c', 'pro-l', 'saturn', 'twin'],
            'waves': ['waves', 'ssl', 'api', 'j37', 'cla', 'rvox'],
            'izotope': ['izotope', 'ozone', 'neutron', 'nectar', 'rx'],
            'valhalla': ['valhalla', 'vintage', 'supermassive', 'room'],
            'native_instruments': ['native', 'kontakt', 'massive', 'guitar_rig'],
            'xfer': ['xfer', 'serum'],
            'spectrasonics': ['spectrasonics', 'omnisphere', 'trilian'],
            'uad': ['uad', 'universal audio', 'neve', 'api', 'ssl'],
        }
        
        for manufacturer, keywords in manufacturers.items():
            if any(keyword in plugin_lower for keyword in keywords):
                return manufacturer
        
        return None
    
    def _fetch_from_manufacturer(self, plugin_name: str, manufacturer: str) -> Optional[Dict]:
        """Пытается загрузить мануал с сайта производителя"""
        info = self.known_manuals.get(manufacturer, {})
        
        if 'products' in info:
            # Ищем конкретный продукт
            plugin_lower = plugin_name.lower()
            for key, product_id in info['products'].items():
                if key in plugin_lower:
                    url = f"{info['base_url']}{product_id}"
                    return self._fetch_page(url, plugin_name)
        
        # Пробуем общий поиск
        if 'search_url' in info:
            url = f"{info['search_url']}?q={quote_plus(plugin_name)}"
            return self._fetch_page(url, plugin_name)
        
        return None
    
    def _search_online(self, plugin_name: str) -> Optional[Dict]:
        """Ищет мануал через поисковик"""
        search_query = f"{plugin_name} manual pdf site:manualslib.com OR site:sweetwater.com OR site:gearspace.com"
        
        # Используем Exa или простой поиск
        try:
            url = f"https://duckduckgo.com/html/?q={quote_plus(search_query)}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                links = soup.find_all('a', class_='result__a')
                
                for link in links[:3]:
                    href = link.get('href')
                    if href and ('manual' in href.lower() or 'pdf' in href.lower()):
                        return self._fetch_page(href, plugin_name)
                        
        except Exception as e:
            print(f"Ошибка поиска: {e}")
        
        return None
    
    def _fetch_page(self, url: str, plugin_name: str) -> Optional[Dict]:
        """Загружает и парсит страницу мануала"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Извлекаем текст
                text = soup.get_text(separator='\n', strip=True)
                
                # Извлекаем параметры
                parameters = self._extract_parameters(text)
                
                return {
                    'plugin': plugin_name,
                    'url': url,
                    'title': soup.title.string if soup.title else plugin_name,
                    'content': text[:5000],  # Первые 5000 символов
                    'parameters': parameters,
                    'source': 'web'
                }
                
        except Exception as e:
            print(f"Ошибка загрузки страницы {url}: {e}")
        
        return None
    
    def _extract_parameters(self, text: str) -> List[Dict]:
        """Извлекает описания параметров из текста мануала"""
        parameters = []
        
        # Простые паттерны для поиска параметров
        patterns = [
            r'(\w+\s*(?:Gain|Level|Volume|Mix|Rate|Depth|Freq|Q|Attack|Release|Threshold|Ratio))\s*[:\-]\s*([^\n]+)',
            r'(\w+)\s*–\s*([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                parameters.append({
                    'name': match.group(1).strip(),
                    'description': match.group(2).strip()[:200]
                })
        
        return parameters[:50]  # Ограничиваем количество
    
    def _get_cached_manual(self, plugin_name: str) -> Optional[Dict]:
        """Проверяет наличие мануала в кэше"""
        cache_key = hashlib.md5(plugin_name.encode()).hexdigest()
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if cache_file.exists():
            # Проверяем возраст
            age = time.time() - cache_file.stat().st_mtime
            if age < self.max_cache_age:
                import json
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        
        return None
    
    def _cache_manual(self, plugin_name: str, manual: Dict):
        """Сохраняет мануал в кэш"""
        cache_key = hashlib.md5(plugin_name.encode()).hexdigest()
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        import json
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(manual, f, indent=2, ensure_ascii=False)
    
    def get_plugin_documentation(self, plugin_name: str) -> str:
        """Возвращает краткую документацию по плагину"""
        manual = self.find_manual(plugin_name)
        
        if manual:
            return f"""📖 Документация для {plugin_name}:
Источник: {manual['url']}

{manual['content'][:2000]}...

Доступные параметры: {len(manual.get('parameters', []))}
"""
        else:
            return f"❌ Мануал для {plugin_name} не найден. Попробуйте найти вручную на сайте производителя."
    
    def batch_fetch_manuals(self, plugin_names: List[str]) -> Dict[str, Optional[Dict]]:
        """Массовая загрузка мануалов"""
        results = {}
        for name in plugin_names:
            print(f"🔍 Поиск мануала для {name}...")
            results[name] = self.find_manual(name)
            time.sleep(0.5)  # Небольшая задержка между запросами
        return results
