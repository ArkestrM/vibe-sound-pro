"""
Vibe Sound Production - Main Entry Point
Интеллектуальный Python-ассистент для музыкантов и звукорежиссёров
"""

import sys
import os

# Добавляем директорию проекта в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from vibe_sound.utils.config import Config
from vibe_sound.utils.helpers import (
    setup_logging, print_banner, print_success, 
    print_error, print_info, print_warning, confirm_action
)
from vibe_sound.vst_scanner.scanner import VSTScanner
from vibe_sound.ai_engine.kimi_client import KimiClient, PresetRequest
from vibe_sound.fl_controller.fl_studio_api import FLStudioController, FLStudioAPIMock
from vibe_sound.reference_analyzer.analyzer import ReferenceAnalyzer
from vibe_sound.manuals.manual_fetcher import ManualFetcher
from vibe_sound.preset_builder.builder import PresetBuilder

console = Console()


class VibeSoundApp:
    """Главный класс приложения"""
    
    def __init__(self):
        self.config = Config()
        self.logger = setup_logging(
            self.config.get('logging.file', 'logs/vibe_sound.log'),
            self.config.get('logging.level', 'INFO')
        )
        
        # Инициализация компонентов
        self.vst_scanner = None
        self.ai_client = None
        self.fl_controller = None
        self.reference_analyzer = ReferenceAnalyzer()
        self.manual_fetcher = None
        self.preset_builder = PresetBuilder()
        
        self._initialized = False
    
    def initialize(self):
        """Инициализирует все компоненты"""
        print_info("Инициализация компонентов...")
        
        # VST Scanner
        vst_config = self.config.get_vst_config()
        if vst_config:
            self.vst_scanner = VSTScanner(vst_config)
            print_success("VST Scanner инициализирован")
        
        # AI Client
        ai_config = self.config.get_ai_config()
        if ai_config and self.config.is_api_key_set():
            self.ai_client = KimiClient(
                api_key=ai_config.get('api_key'),
                base_url=ai_config.get('base_url', 'https://api.moonshot.cn/v1'),
                model=ai_config.get('model', 'kimi-k2-6')
            )
            print_success("AI Engine (Kimi) инициализирован")
        else:
            print_warning("AI Engine не настроен. Добавьте API ключ в config/settings.yaml")
        
        # Manual Fetcher
        manuals_config = self.config.get('manuals', {})
        self.manual_fetcher = ManualFetcher(
            cache_dir=manuals_config.get('cache_dir', 'cache/manuals'),
            max_cache_age_days=manuals_config.get('max_cache_age_days', 30)
        )
        print_success("Manual Fetcher инициализирован")
        
        # FL Studio Controller
        fl_config = self.config.get_fl_config()
        if fl_config and fl_config.get('executable_path'):
            if os.path.exists(fl_config['executable_path']):
                self.fl_controller = FLStudioController(
                    executable_path=fl_config['executable_path'],
                    midi_port=fl_config.get('midi_port', 0)
                )
                print_success("FL Studio Controller инициализирован")
            else:
                print_warning(f"FL Studio не найден по пути: {fl_config['executable_path']}")
        else:
            print_info("FL Studio Controller не настроен (можно добавить позже)")
        
        self._initialized = True
        print_success("Инициализация завершена!")
    
    def scan_plugins(self):
        """Сканирует VST-плагины"""
        if not self.vst_scanner:
            print_error("VST Scanner не инициализирован")
            return
        
        print_info("Сканирование VST-плагинов...")
        plugins = self.vst_scanner.scan()
        
        console.print(f"\n[bold green]Найдено {len(plugins)} плагинов:[/bold green]\n")
        
        # Группируем по производителям
        by_manufacturer = {}
        for plugin in plugins:
            mfr = plugin.manufacturer
            if mfr not in by_manufacturer:
                by_manufacturer[mfr] = []
            by_manufacturer[mfr].append(plugin)
        
        for manufacturer, mfr_plugins in sorted(by_manufacturer.items()):
            console.print(f"[bold cyan]{manufacturer}[/bold cyan] ({len(mfr_plugins)}):")
            for p in sorted(mfr_plugins, key=lambda x: x.name):
                icon = "🎹" if p.is_instrument else "🔧"
                console.print(f"  {icon} {p.name} [{p.format}]")
        
        # Сохраняем результаты
        if confirm_action("Сохранить результаты сканирования?"):
            self.vst_scanner.export_to_json("data/plugins.json")
            print_success("Результаты сохранены в data/plugins.json")
    
    def create_preset(self, request_text: str = None):
        """Создает предустановку на основе запроса"""
        if not request_text:
            request_text = console.input("[cyan]Опишите желаемый звук:[/cyan] ")
        
        print_info(f"Анализ запроса: {request_text}")
        
        # Анализируем запрос
        analysis = self.reference_analyzer.analyze_request(request_text)
        console.print(f"\n[bold]Распознано:[/bold]")
        console.print(f"  Инструмент: {analysis['instrument']}")
        console.print(f"  Артист: {analysis['artist'] or 'Не указан'}")
        console.print(f"  Жанр: {analysis['genre'] or 'Не определен'}")
        
        # Получаем профиль артиста если есть
        artist_profile = None
        if analysis['artist']:
            artist_profile = self.reference_analyzer.get_artist_profile(analysis['artist'])
            if artist_profile:
                console.print(f"\n[bold]Профиль {artist_profile.name}:[/bold]")
                console.print(f"  Характеристики: {', '.join(artist_profile.key_characteristics[:3])}")
        
        # Если есть AI клиент — генерируем через AI
        if self.ai_client and self.config.is_api_key_set():
            print_info("Генерация предустановки через AI...")
            
            available_plugins = [p.name for p in self.vst_scanner.plugins] if self.vst_scanner else []
            
            preset_request = PresetRequest(
                instrument_type=analysis['instrument'],
                reference_artist=analysis['artist'] or 'generic',
                reference_song=None,
                genre=analysis['genre'],
                available_plugins=available_plugins[:20],  # Ограничиваем для контекста
                additional_notes=request_text
            )
            
            raw_response = self.ai_client.generate_preset(preset_request)
            
            # Нормализуем ответ AI (JSON или raw text)
            from vibe_sound.ai_engine.ai_response_parser import parse_ai_response
            response = parse_ai_response(raw_response, instrument=analysis['instrument'], style=analysis['genre'] or 'custom')
            
            if 'error' not in response:
                preset = self.preset_builder.create_preset_from_ai_response(
                    response,
                    name=f"{analysis['instrument']}_{analysis['artist'] or 'custom'}",
                    instrument=analysis['instrument'],
                    style=analysis['genre'] or 'custom'
                )
                
                console.print(f"\n[bold green]✓ Предустановка создана:[/bold green] {preset.name}")
                console.print(f"  Источник: {'AI-анализ (raw text)' if response.get('source') == 'ai_text' else 'AI (JSON)'}")
                console.print(f"  Плагинов в цепочке: {len(preset.plugins)}")
                for p in preset.plugins:
                    console.print(f"    • {p.plugin_name}")
                
                # Показываем AI-совет если есть
                ai_text = response.get('ai_text', '')
                if ai_text:
                    console.print(f"\n[bold cyan]💡 AI-совет:[/bold cyan]")
                    console.print(ai_text[:600] + ("..." if len(ai_text) > 600 else ""))
                
                # Сохраняем
                if confirm_action("Сохранить предустановку?"):
                    self.preset_builder.save_preset(preset.name)
                
                # Применяем к FL Studio если возможно
                if self.fl_controller and confirm_action("Применить к FL Studio?"):
                    track = int(console.input("Номер трека: ") or "0")
                    self.fl_controller.apply_preset(track, response)
            else:
                print_error(f"Ошибка AI: {response.get('error')}")
        else:
            # Используем шаблоны
            print_info("Использование шаблонов...")
            template_map = {
                'guitar': 'rock_guitar',
                'vocals': 'clean_vocals',
                'drums': 'hip_hop_drums',
                'bass': 'bass_foundation'
            }
            
            template = template_map.get(analysis['instrument'])
            if template:
                preset = self.preset_builder.create_preset_from_template(
                    template,
                    analysis['instrument'],
                    analysis['genre'] or 'custom'
                )
                if preset:
                    console.print(f"\n[bold green]✓ Создана предустановка из шаблона:[/bold green] {preset.name}")
                    if confirm_action("Сохранить?"):
                        self.preset_builder.save_preset(preset.name)
            else:
                print_warning("Шаблон для данного инструмента не найден")
    
    def browse_manuals(self):
        """Просмотр мануалов плагинов"""
        if not self.vst_scanner or not self.vst_scanner.plugins:
            print_info("Сначала выполните сканирование плагинов")
            return
        
        plugins = sorted([p.name for p in self.vst_scanner.plugins])
        
        console.print("\n[bold]Доступные плагины:[/bold]")
        for i, name in enumerate(plugins[:20], 1):
            console.print(f"  {i}. {name}")
        
        if len(plugins) > 20:
            console.print(f"  ... и еще {len(plugins) - 20}")
        
        choice = console.input("\nВведите номер плагина (или название): ")
        
        try:
            idx = int(choice) - 1
            plugin_name = plugins[idx]
        except (ValueError, IndexError):
            plugin_name = choice
        
        print_info(f"Поиск мануала для {plugin_name}...")
        doc = self.manual_fetcher.get_plugin_documentation(plugin_name)
        console.print(f"\n{doc}")
    
    def list_presets(self):
        """Выводит список сохраненных пресетов"""
        presets = self.preset_builder.list_presets()
        if not presets:
            print_info("Сохраненных пресетов пока нет")
            return
        
        console.print(f"\n[bold green]Сохраненные пресеты ({len(presets)}):[/bold green]")
        for i, name in enumerate(presets, 1):
            preset = self.preset_builder.get_preset(name)
            icon = "🎸" if preset.instrument == 'guitar' else "🎤" if preset.instrument == 'vocals' else "🎹" if preset.instrument == 'synth' else "🥁"
            console.print(f"  {i}. {icon} [bold]{name}[/bold] ({preset.instrument}, {preset.style})")
    
    def settings_menu(self):
        """Меню настроек"""
        while True:
            console.print("\n[bold cyan]⚙ Настройки[/bold cyan]")
            console.print("  1. API ключ Kimi")
            console.print("  2. Пути к VST-плагинам")
            console.print("  3. Путь к FL Studio")
            console.print("  4. Назад")
            
            choice = console.input("\nВыберите опцию: ")
            
            if choice == '1':
                key = console.input("Введите API ключ Kimi: ")
                self.config.set('ai.api_key', key)
                self.config.save()
                print_success("API ключ сохранен")
            elif choice == '2':
                paths = console.input("Введите пути к VST через запятую: ").split(',')
                self.config.set('vst.scan_paths', [p.strip() for p in paths])
                self.config.save()
                print_success("Пути обновлены")
            elif choice == '3':
                path = console.input("Путь к FL Studio.exe: ")
                self.config.set('fl_studio.executable_path', path)
                self.config.save()
                print_success("Путь сохранен")
            elif choice == '4':
                break


@click.group()
@click.option('--config', default='config/settings.yaml', help='Путь к конфигурации')
@click.pass_context
def cli(ctx, config):
    """Vibe Sound Production - AI-ассистент для звукорежиссёров"""
    ctx.ensure_object(dict)
    
    app = VibeSoundApp()
    if config:
        app.config = Config(config)
    
    ctx.obj['app'] = app


@cli.command()
@click.pass_context
def init(ctx):
    """Инициализировать приложение"""
    print_banner()
    ctx.obj['app'].initialize()


@cli.command()
@click.pass_context
def scan(ctx):
    """Сканировать VST-плагины"""
    ctx.obj['app'].scan_plugins()


@cli.command()
@click.argument('request', required=False)
@click.pass_context
def preset(ctx, request):
    """Создать предустановку звука"""
    ctx.obj['app'].create_preset(request)


@cli.command()
@click.pass_context
def manuals(ctx):
    """Просмотреть мануалы плагинов"""
    ctx.obj['app'].browse_manuals()


@cli.command()
@click.pass_context
def list(ctx):
    """Список сохраненных пресетов"""
    ctx.obj['app'].list_presets()


@cli.command()
@click.pass_context
def settings(ctx):
    """Настройки приложения"""
    ctx.obj['app'].settings_menu()


@cli.command()
@click.pass_context
def interactive(ctx):
    """Интерактивный режим"""
    app = ctx.obj['app']
    print_banner()
    
    if not app._initialized:
        app.initialize()
    
    while True:
        console.print("\n[bold cyan]┌─ Главное меню ─┐[/bold cyan]")
        console.print("│ 1. 🔍 Сканировать плагины        │")
        console.print("│ 2. 🎛  Создать предустановку      │")
        console.print("│ 3. 📖 Мануалы плагинов            │")
        console.print("│ 4. 📋 Список пресетов             │")
        console.print("│ 5. ⚙  Настройки                  │")
        console.print("│ 0. 🚪 Выход                       │")
        console.print("[bold cyan]└────────────────────┘[/bold cyan]")
        
        choice = console.input("\n[bold]Выберите действие:[/bold] ")
        
        if choice == '1':
            app.scan_plugins()
        elif choice == '2':
            app.create_preset()
        elif choice == '3':
            app.browse_manuals()
        elif choice == '4':
            app.list_presets()
        elif choice == '5':
            app.settings_menu()
        elif choice == '0':
            console.print("\n[bold green]До встречи! 🎵[/bold green]")
            break
        else:
            print_warning("Неверный выбор, попробуйте снова")


# Alias для интерактивного режима (по умолчанию)
@cli.command(name='run')
@click.pass_context
def run_command(ctx):
    """Запустить интерактивный режим (по умолчанию)"""
    interactive.invoke(ctx)


def main():
    """Точка входа"""
    print_banner()
    
    # Если аргументы не переданы — запускаем интерактивный режим
    if len(sys.argv) == 1:
        sys.argv.append('run')
    
    cli()


if __name__ == '__main__':
    main()
