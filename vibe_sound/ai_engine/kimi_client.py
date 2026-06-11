"""
AI Engine Module
Интеграция с Kimi K2.6 для анализа и генерации предустановок
"""

import os
import json
import requests
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class PresetRequest:
    """Запрос на создание предустановки"""
    instrument_type: str  # guitar, bass, drums, vocals, synth
    reference_artist: str
    reference_song: Optional[str] = None
    genre: Optional[str] = None
    available_plugins: List[str] = None
    additional_notes: Optional[str] = None


class KimiClient:
    """Клиент для работы с API Kimi K2.6"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.moonshot.cn/v1", model: str = "kimi-k2-6"):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def analyze_reference(self, artist: str, song: Optional[str] = None, genre: Optional[str] = None) -> Dict:
        """Анализирует звуковой характер референса"""
        prompt = self._build_reference_prompt(artist, song, genre)
        return self._send_request(prompt)
    
    def generate_preset(self, request: PresetRequest) -> Dict:
        """Генерирует настройки плагинов на основе запроса"""
        prompt = self._build_preset_prompt(request)
        return self._send_request(prompt, timeout_s=120)
    
    def suggest_chain(self, instrument: str, style: str, available_plugins: List[str]) -> Dict:
        """Предлагает цепочку обработки"""
        prompt = self._build_chain_prompt(instrument, style, available_plugins)
        return self._send_request(prompt)
    
    def _build_reference_prompt(self, artist: str, song: Optional[str], genre: Optional[str]) -> str:
        """Создает промпт для анализа референса"""
        context = f"песни \"{song}\"" if song else f"стиля {artist}"
        genre_hint = f" в жанре {genre}" if genre else ""
        
        return f"""Ты — профессиональный звукорежиссёр с 20-летним опытом. 
Проанализируй звуковой характер {context}{genre_hint}.

Опиши подробно:
1. Частотный баланс (низкие, средние, высокие частоты)
2. Динамическая обработка (компрессия, лимитирование)
3. Пространственная обработка (реверберация, дилэй, панорама)
4. Специфические эффекты и техники
5. Типичные плагины/оборудование для такого звука

Дай конкретные рекомендации по настройкам EQ, компрессора и других эффектов."""
    
    def _build_preset_prompt(self, request: PresetRequest) -> str:
        """Создает промпт для генерации предустановки"""
        plugins_hint = f"\nДоступные плагины: {', '.join(request.available_plugins)}" if request.available_plugins else ""
        song_hint = f", песня \"{request.reference_song}\"" if request.reference_song else ""
        notes = f"\nДополнительные пожелания: {request.additional_notes}" if request.additional_notes else ""
        
        return f"""Ты — профессиональный звукорежиссёр. Создай детальные настройки для {request.instrument_type} 
в стиле {request.reference_artist}{song_hint}.{plugins_hint}{notes}

Для каждого плагина в цепочке укажи:
1. Название плагина
2. Порядок в цепочке
3. Конкретные параметры с числовыми значениями
4. Обоснование выбора

Формат ответа — JSON с полями: chain (список плагинов), settings (настройки), reasoning (обоснование)."""
    
    def _build_chain_prompt(self, instrument: str, style: str, available_plugins: List[str]) -> str:
        """Создает промпт для подбора цепочки обработки"""
        return f"""Подбери оптимальную цепочку обработки для {instrument} в стиле {style}.

Доступные плагины: {', '.join(available_plugins)}

Укажи:
1. Рекомендуемую последовательность плагинов
2. Для каждого — тип обработки (EQ, компрессия, реверб и т.д.)
3. Альтернативные варианты если основных плагинов нет
4. Общую логику построения цепочки

Верни результат в формате JSON."""
    
    def _send_request(self, prompt: str, temperature: float = 0.7, max_tokens: int = 4096, timeout_s: int = 120) -> Dict:
        """Отправляет запрос к API Kimi"""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "Ты — эксперт по звукорежиссуре и музыкальному продакшену. Отвечай на русском языке."},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=timeout_s
            )
            response.raise_for_status()
            
            result = response.json()
            msg = result['choices'][0]['message']
            content = msg.get('content') or msg.get('reasoning_content') or ""
            
            # Пытаемся распарсить JSON из ответа
            try:
                return json.loads(content)
            except (json.JSONDecodeError, TypeError):
                return {"response": content, "raw": True}
                
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "status": "failed"}
    
    def validate_api_key(self) -> bool:
        """Проверяет валидность API ключа"""
        try:
            # Пробуем получить список моделей (стандартный OpenAI endpoint)
            response = requests.get(
                f"{self.base_url}/models",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                return True
            
            # Если /models не работает, пробуем простой POST на chat/completions
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 1
            }
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            return response.status_code in [200, 400]  # 400 = bad request но ключ работает
        except:
            return False
