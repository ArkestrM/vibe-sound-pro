"""
Reference Analyzer Module
Анализ музыкальных референсов и стилей
"""

import json
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class ArtistProfile:
    """Профиль артиста/стиля"""
    name: str
    genre: str
    era: str
    key_characteristics: List[str]
    typical_plugins: List[str]
    typical_chain: List[str]
    frequency_profile: Dict
    dynamics_profile: Dict


class ReferenceAnalyzer:
    """Анализатор музыкальных референсов"""
    
    def __init__(self, database_path: Optional[str] = None):
        self.database: Dict[str, ArtistProfile] = {}
        self.genre_profiles: Dict[str, Dict] = {}
        
        if database_path:
            self.load_database(database_path)
        else:
            self._init_default_profiles()
    
    def _init_default_profiles(self):
        """Инициализирует базовые профили популярных артистов"""
        self.database = {
            "nirvana": ArtistProfile(
                name="Nirvana",
                genre="Grunge/Rock",
                era="1990s",
                key_characteristics=[
                    "Тяжелые гитарные рифы",
                    "Сырые, неотполированные треки",
                    "Мощный вокал Курта Кобейна",
                    "Минимальная постобработка",
                    "Аналоговое звучание"
                ],
                typical_plugins=[
                    "SSL Channel",
                    "LA-2A",
                    "1176",
                    "Plate Reverb",
                    "Pultec EQ"
                ],
                typical_chain=[
                    "EQ -> Compressor -> Saturation -> Reverb"
                ],
                frequency_profile={
                    "low": "Мощный, но не мутный бас",
                    "mid": "Агрессивные средние на гитарах",
                    "high": "Приглушенные верха для винтажного звука"
                },
                dynamics_profile={
                    "compression": "Умеренная, для сохранения динамики",
                    "saturation": "Легкое для теплоты",
                    "limiting": "Минимальное"
                }
            ),
            "dr_dre": ArtistProfile(
                name="Dr. Dre",
                genre="Hip-Hop/G-Funk",
                era="1990s-2000s",
                key_characteristics=[
                    "Чистый, punchy бас",
                    "Кристально чистые высокие частоты",
                    "Мощный kick",
                    "Легкий фанковый грув"
                ],
                typical_plugins=[
                    "SSL G-Channel",
                    "Neve 1073",
                    "DBX 160",
                    "Lexicon Reverb"
                ],
                typical_chain=[
                    "EQ -> Compressor -> EQ -> Limiter"
                ],
                frequency_profile={
                    "low": "Очень плотный и punchy",
                    "mid": "Чистые, без мутности",
                    "high": "Яркие, но не режущие"
                },
                dynamics_profile={
                    "compression": "Сильная на басе и ударных",
                    "saturation": "Легкая для характера",
                    "limiting": "Умеренное для громкости"
                }
            ),
            "daft_punk": ArtistProfile(
                name="Daft Punk",
                genre="Electronic/French House",
                era="2000s-2010s",
                key_characteristics=[
                    "Жирный сайдчейн компрессии",
                    "Винтажные синтезаторы",
                    "Чистое, диско-звучание",
                    "Точная ритмическая работа"
                ],
                typical_plugins=[
                    "Pultec EQ",
                    "SSL Bus Compressor",
                    "Moog Filter",
                    "Eventide Reverb"
                ],
                typical_chain=[
                    "Filter -> EQ -> Compressor -> Saturator -> Delay/Reverb"
                ],
                frequency_profile={
                    "low": "Tight, punchy bass",
                    "mid": "Warm, analog character",
                    "high": "Smooth, never harsh"
                },
                dynamics_profile={
                    "compression": "Heavy sidechain on bass",
                    "saturation": "Analog warmth",
                    "limiting": "Moderate for club play"
                }
            )
        }
    
    def get_artist_profile(self, artist_name: str) -> Optional[ArtistProfile]:
        """Возвращает профиль артиста"""
        return self.database.get(artist_name.lower().replace(' ', '_'))
    
    def analyze_request(self, request: str) -> Dict:
        """Анализирует текстовый запрос пользователя"""
        request_lower = request.lower()
        
        # Определяем инструмент
        instruments = {
            'гитар': 'guitar',
            'бас': 'bass',
            'ударн': 'drums',
            'вокал': 'vocals',
            'синтезатор': 'synth',
            'клавиш': 'keys',
            'барабан': 'drums'
        }
        
        detected_instrument = 'guitar'  # по умолчанию
        for key, value in instruments.items():
            if key in request_lower:
                detected_instrument = value
                break
        
        # Определяем артиста
        detected_artist = None
        for artist_key in self.database.keys():
            artist_name = artist_key.replace('_', ' ')
            if artist_name in request_lower or any(part in request_lower for part in artist_name.split()):
                detected_artist = artist_key
                break
        
        return {
            'instrument': detected_instrument,
            'artist': detected_artist,
            'genre': self.database.get(detected_artist, {}).genre if detected_artist else None,
            'style_description': request
        }
    
    def add_artist_profile(self, profile: ArtistProfile):
        """Добавляет новый профиль артиста"""
        key = profile.name.lower().replace(' ', '_')
        self.database[key] = profile
    
    def save_database(self, filepath: str):
        """Сохраняет базу данных в JSON"""
        data = {}
        for key, profile in self.database.items():
            data[key] = {
                'name': profile.name,
                'genre': profile.genre,
                'era': profile.era,
                'key_characteristics': profile.key_characteristics,
                'typical_plugins': profile.typical_plugins,
                'typical_chain': profile.typical_chain,
                'frequency_profile': profile.frequency_profile,
                'dynamics_profile': profile.dynamics_profile
            }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def load_database(self, filepath: str):
        """Загружает базу данных из JSON"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for key, item in data.items():
            self.database[key] = ArtistProfile(**item)
    
    def list_available_artists(self) -> List[str]:
        """Возвращает список доступных артистов"""
        return [profile.name for profile in self.database.values()]
    
    def list_genres(self) -> List[str]:
        """Возвращает список доступных жанров"""
        genres = set()
        for profile in self.database.values():
            genres.add(profile.genre)
        return list(genres)
