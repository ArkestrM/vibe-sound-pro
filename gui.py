"""
Vibe Sound Production - GUI Application
Графический интерфейс для управления звукорежиссёрским ассистентом
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog, simpledialog
import threading
import json
import os
import sys

# Добавляем путь к модулям проекта
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vibe_sound.utils.config import Config
from vibe_sound.vst_scanner.scanner import VSTScanner
from vibe_sound.reference_analyzer.analyzer import ReferenceAnalyzer
from vibe_sound.preset_builder.builder import PresetBuilder
from vibe_sound.manuals.manual_fetcher import ManualFetcher
from vibe_sound.automation.fl_studio_automation import FLStudioAutomation


class VibeSoundGUI:
    """Главный класс GUI приложения"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("🎛 Vibe Sound Production")
        self.root.geometry("1200x800")
        self.root.configure(bg='#1a1a2e')
        
        # Инициализация
        self.config = Config()
        self.reference_analyzer = ReferenceAnalyzer()
        self.preset_builder = PresetBuilder()
        self.manual_fetcher = ManualFetcher()
        
        self.vst_plugins = []
        self.current_preset = None
        
        # UI Automation для FL Studio (адаптация windows-qa-engineer)
        fl_path = self.config.get('fl_studio.executable_path', '')
        self.fl_automation = FLStudioAutomation(executable_path=fl_path if fl_path else None)
        
        # Стили
        self.setup_styles()
        
        # Создание интерфейса
        self.create_menu()
        self.create_notebook()
        self.create_status_bar()
        self.setup_clipboard_bindings()
        
        # Приветствие
        self.show_welcome()
    
    def setup_styles(self):
        """Настройка стилей"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Цвета
        self.bg_color = '#1a1a2e'
        self.fg_color = '#ffffff'
        self.accent_color = '#e94560'
        self.secondary_bg = '#16213e'
        self.success_color = '#4ecca3'
        self.warning_color = '#f9a825'
        
        # Настройка стилей ttk
        style.configure('TNotebook', background=self.bg_color)
        style.configure('TNotebook.Tab', background=self.secondary_bg, foreground=self.fg_color, padding=(20, 8))
        style.map('TNotebook.Tab', background=[('selected', self.accent_color)])
        
        style.configure('TFrame', background=self.bg_color)
        style.configure('TLabel', background=self.bg_color, foreground=self.fg_color, font=('Segoe UI', 10))
        style.configure('TButton', background=self.accent_color, foreground=self.fg_color, font=('Segoe UI', 10, 'bold'))
        style.map('TButton', background=[('active', '#ff6b6b')])
        
        style.configure('Accent.TButton', background=self.accent_color, foreground='white', font=('Segoe UI', 11, 'bold'))
        style.configure('Success.TButton', background=self.success_color, foreground=self.bg_color, font=('Segoe UI', 10, 'bold'))
    
    def create_menu(self):
        """Создание меню"""
        menubar = tk.Menu(self.root, bg=self.secondary_bg, fg=self.fg_color)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=self.secondary_bg, fg=self.fg_color)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Сохранить пресет", command=self.save_current_preset)
        file_menu.add_command(label="Загрузить пресет", command=self.load_preset)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0, bg=self.secondary_bg, fg=self.fg_color)
        menubar.add_cascade(label="Инструменты", menu=tools_menu)
        tools_menu.add_command(label="Сканировать VST", command=self.scan_vst_tab)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=self.secondary_bg, fg=self.fg_color)
        menubar.add_cascade(label="Справка", menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)
    
    def create_notebook(self):
        """Создание вкладок"""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Вкладка 1: Главная
        self.home_frame = self.create_home_tab()
        self.notebook.add(self.home_frame, text=" 🏠 Главная ")
        
        # Вкладка 2: VST Сканер
        self.scanner_frame = self.create_scanner_tab()
        self.notebook.add(self.scanner_frame, text=" 🔍 VST Сканер ")
        
        # Вкладка 3: AI Генератор
        self.ai_frame = self.create_ai_tab()
        self.notebook.add(self.ai_frame, text=" 🤖 AI Генератор ")
        
        # Вкладка 4: FL Studio
        self.fl_frame = self.create_fl_tab()
        self.notebook.add(self.fl_frame, text=" 🎹 FL Studio ")
        
        # Вкладка 5: Референсы
        self.ref_frame = self.create_reference_tab()
        self.notebook.add(self.ref_frame, text=" 🎵 Референсы ")
        
        # Вкладка 6: Мануалы
        self.manual_frame = self.create_manual_tab()
        self.notebook.add(self.manual_frame, text=" 📖 Мануалы ")
        
        # Вкладка 7: Настройки
        self.settings_frame = self.create_settings_tab()
        self.notebook.add(self.settings_frame, text=" ⚙ Настройки ")
    
    def create_home_tab(self):
        """Главная вкладка"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        # Заголовок
        title = tk.Label(frame, text="🎛 Vibe Sound Production", 
                        font=('Segoe UI', 28, 'bold'),
                        bg=self.bg_color, fg=self.accent_color)
        title.pack(pady=(40, 10))
        
        subtitle = tk.Label(frame, text="AI-ассистент для звукорежиссёров", 
                           font=('Segoe UI', 14),
                           bg=self.bg_color, fg='#a0a0a0')
        subtitle.pack(pady=(0, 30))
        
        # Быстрые действия
        actions_frame = tk.Frame(frame, bg=self.secondary_bg, padx=30, pady=20)
        actions_frame.pack(pady=20)
        
        tk.Label(actions_frame, text="Быстрые действия:", 
                font=('Segoe UI', 14, 'bold'),
                bg=self.secondary_bg, fg=self.fg_color).pack(pady=(0, 15))
        
        btn_frame = tk.Frame(actions_frame, bg=self.secondary_bg)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="🔍 Сканировать VST", 
                 command=self.scan_vst_tab,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 12, 'bold'),
                 width=20, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="🤖 Создать пресет", 
                 command=self.go_to_ai_tab,
                 bg=self.success_color, fg=self.bg_color,
                 font=('Segoe UI', 12, 'bold'),
                 width=20, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=10)
        
        # Инфо-панель
        info_frame = tk.Frame(frame, bg=self.bg_color)
        info_frame.pack(pady=30, fill='x', padx=50)
        
        # Статус API
        self.api_status_label = tk.Label(info_frame, 
            text=self.get_api_status_text(),
            font=('Segoe UI', 11),
            bg=self.bg_color, fg=self.get_api_status_color())
        self.api_status_label.pack(anchor='w', pady=5)
        
        # Статус FL Studio
        self.fl_status_label = tk.Label(info_frame,
            text="FL Studio: Не проверено",
            font=('Segoe UI', 11),
            bg=self.bg_color, fg='#a0a0a0')
        self.fl_status_label.pack(anchor='w', pady=5)
        
        # Последние пресеты
        presets_frame = tk.LabelFrame(frame, text=" Последние пресеты ", 
                                     font=('Segoe UI', 12, 'bold'),
                                     bg=self.secondary_bg, fg=self.fg_color,
                                     padx=10, pady=10)
        presets_frame.pack(pady=20, fill='x', padx=50)
        
        self.recent_presets_list = tk.Listbox(presets_frame, bg=self.bg_color, 
                                              fg=self.fg_color, font=('Segoe UI', 10),
                                              height=5, selectmode=tk.SINGLE)
        self.recent_presets_list.pack(fill='x', expand=True)
        self.update_recent_presets()
        
        return frame
    
    def create_scanner_tab(self):
        """Вкладка сканера VST"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        # Заголовок
        tk.Label(frame, text="🔍 Сканер VST-плагинов", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # Кнопки управления
        ctrl_frame = tk.Frame(frame, bg=self.bg_color)
        ctrl_frame.pack(pady=10)
        
        tk.Button(ctrl_frame, text="🚀 Сканировать", 
                 command=self.start_vst_scan,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 12, 'bold'),
                 width=15, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        tk.Button(ctrl_frame, text="💾 Сохранить", 
                 command=self.save_scan_results,
                 bg=self.secondary_bg, fg=self.fg_color,
                 font=('Segoe UI', 11),
                 width=12, height=2,
                 relief='flat').pack(side=tk.LEFT, padx=5)
        
        tk.Button(ctrl_frame, text="📋 Копировать", 
                 command=self.copy_plugin_list,
                 bg=self.secondary_bg, fg=self.fg_color,
                 font=('Segoe UI', 11),
                 width=12, height=2,
                 relief='flat').pack(side=tk.LEFT, padx=5)
        
        # Статус сканирования
        self.scan_status = tk.Label(frame, text="Готов к сканированию", 
                                   font=('Segoe UI', 11),
                                   bg=self.bg_color, fg=self.success_color)
        self.scan_status.pack(pady=10)
        
        # Прогресс бар
        self.scan_progress = ttk.Progressbar(frame, mode='determinate', length=600)
        self.scan_progress.pack(pady=10)
        
        # Результаты
        results_frame = tk.LabelFrame(frame, text=" Найденные плагины ", 
                                     font=('Segoe UI', 12, 'bold'),
                                     bg=self.secondary_bg, fg=self.fg_color)
        results_frame.pack(pady=10, fill='both', expand=True, padx=20)
        
        # Treeview для плагинов
        columns = ('name', 'manufacturer', 'format', 'type')
        self.plugin_tree = ttk.Treeview(results_frame, columns=columns, 
                                       show='headings', height=20)
        
        self.plugin_tree.heading('name', text='Название')
        self.plugin_tree.heading('manufacturer', text='Производитель')
        self.plugin_tree.heading('format', text='Формат')
        self.plugin_tree.heading('type', text='Тип')
        
        self.plugin_tree.column('name', width=300)
        self.plugin_tree.column('manufacturer', width=150)
        self.plugin_tree.column('format', width=80)
        self.plugin_tree.column('type', width=100)
        
        scrollbar = ttk.Scrollbar(results_frame, orient='vertical', 
                                 command=self.plugin_tree.yview)
        self.plugin_tree.configure(yscrollcommand=scrollbar.set)
        
        self.plugin_tree.pack(side=tk.LEFT, fill='both', expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill='y')
        
        # Статистика
        self.stats_label = tk.Label(frame, text="Всего плагинов: 0", 
                                   font=('Segoe UI', 11, 'bold'),
                                   bg=self.bg_color, fg=self.fg_color)
        self.stats_label.pack(pady=10)
        
        return frame
    
    def create_ai_tab(self):
        """Вкладка AI генератора"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        # Заголовок
        tk.Label(frame, text="🤖 AI Генератор пресетов", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # Форма запроса
        form_frame = tk.LabelFrame(frame, text=" Запрос ", 
                                  font=('Segoe UI', 12, 'bold'),
                                  bg=self.secondary_bg, fg=self.fg_color,
                                  padx=20, pady=15)
        form_frame.pack(pady=15, fill='x', padx=30)
        
        # Инструмент
        tk.Label(form_frame, text="Инструмент:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(anchor='w')
        
        self.instrument_var = tk.StringVar(value='guitar')
        instruments = ['guitar', 'bass', 'drums', 'vocals', 'synth', 'keys']
        instr_combo = ttk.Combobox(form_frame, textvariable=self.instrument_var,
                                  values=instruments, state='readonly',
                                  font=('Segoe UI', 11))
        instr_combo.pack(fill='x', pady=(0, 10))
        
        # Референс
        tk.Label(form_frame, text="Референс (артист/стиль):", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(anchor='w')
        
        self.reference_var = tk.StringVar()
        references = ['Nirvana', 'Dr. Dre', 'Daft Punk', 'Metallica', 
                     'The Beatles', 'Custom']
        ref_combo = ttk.Combobox(form_frame, textvariable=self.reference_var,
                                values=references, font=('Segoe UI', 11))
        ref_combo.pack(fill='x', pady=(0, 10))
        
        # Описание
        tk.Label(form_frame, text="Описание звука:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(anchor='w')
        
        self.description_text = tk.Text(form_frame, height=4, 
                                       bg=self.bg_color, fg=self.fg_color,
                                       font=('Segoe UI', 10),
                                       insertbackground=self.fg_color)
        self.description_text.pack(fill='x', pady=(0, 10))
        self.description_text.insert('1.0', "Сделай звук гитары как у Nirvana")
        
        # Кнопка генерации
        tk.Button(form_frame, text="✨ Сгенерировать пресет", 
                 command=self.generate_preset,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 13, 'bold'),
                 height=2,
                 relief='flat', cursor='hand2').pack(fill='x', pady=(10, 0))
        
        # Результаты
        result_frame = tk.LabelFrame(frame, text=" Результат ", 
                                    font=('Segoe UI', 12, 'bold'),
                                    bg=self.secondary_bg, fg=self.fg_color,
                                    padx=20, pady=15)
        result_frame.pack(pady=15, fill='both', expand=True, padx=30)
        
        self.result_text = scrolledtext.ScrolledText(result_frame, 
                                                     bg=self.bg_color, 
                                                     fg=self.fg_color,
                                                     font=('Consolas', 10),
                                                     height=10,
                                                     wrap=tk.WORD)
        self.result_text.pack(fill='both', expand=True)
        self.result_text.insert('1.0', "Здесь появится результат генерации...")
        
        # Кнопки действий
        action_frame = tk.Frame(frame, bg=self.bg_color)
        action_frame.pack(pady=10)
        
        tk.Button(action_frame, text="💾 Сохранить пресет", 
                 command=self.save_current_preset,
                 bg=self.success_color, fg=self.bg_color,
                 font=('Segoe UI', 11, 'bold'),
                 width=18, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        tk.Button(action_frame, text="📝 Экспорт для FL", 
                 command=self.export_preset_for_fl,
                 bg=self.secondary_bg, fg=self.fg_color,
                 font=('Segoe UI', 11, 'bold'),
                 width=18, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        tk.Button(action_frame, text="🎹 Применить в FL Studio", 
                 command=self.apply_preset_to_fl,
                 bg='#4a90e2', fg='white',
                 font=('Segoe UI', 11, 'bold'),
                 width=22, height=2,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        return frame
    
    def create_fl_tab(self):
        """Вкладка FL Studio"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        # Заголовок
        tk.Label(frame, text="🎹 FL Studio Controller", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # Статус
        self.fl_status_frame = tk.LabelFrame(frame, text=" Статус ", 
                                              font=('Segoe UI', 12, 'bold'),
                                              bg=self.secondary_bg, fg=self.fg_color,
                                              padx=20, pady=15)
        self.fl_status_frame.pack(pady=15, fill='x', padx=30)
        
        self.fl_status_text = tk.Label(self.fl_status_frame,
            text="FL Studio: Не запущено\n\n"
                 "Для управления FL Studio:\n"
                 "1. Запустите FL Studio\n"
                 "2. Нажмите 'Подключиться'",
            font=('Segoe UI', 11),
            bg=self.secondary_bg, fg=self.fg_color,
            justify=tk.LEFT)
        self.fl_status_text.pack(anchor='w')
        
        # Кнопка автоматического применения пресета
        ctrl_frame = tk.Frame(frame, bg=self.bg_color)
        ctrl_frame.pack(pady=15)
        
        tk.Button(ctrl_frame, text="🎹 Авто-применение пресета", 
                 command=self.apply_preset_to_fl,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 13, 'bold'),
                 width=28, height=2,
                 relief='flat', cursor='hand2').pack(padx=10)
        
        # Быстрые действия
        actions_frame = tk.LabelFrame(frame, text=" Быстрые действия ", 
                                       font=('Segoe UI', 12, 'bold'),
                                       bg=self.secondary_bg, fg=self.fg_color,
                                       padx=20, pady=15)
        actions_frame.pack(pady=15, fill='x', padx=30)
        
        quick_btn_frame = tk.Frame(actions_frame, bg=self.secondary_bg)
        quick_btn_frame.pack()
        
        actions = [
            ("🔇 Mute All", self.fl_mute_all),
            ("🔊 Solo Track", self.fl_solo_track),
            ("⏹️ Stop", self.fl_stop),
            ("▶️ Play", self.fl_play),
            ("⏺️ Record", self.fl_record),
        ]
        
        for text, command in actions:
            tk.Button(quick_btn_frame, text=text, 
                     command=command,
                     bg=self.bg_color, fg=self.fg_color,
                     font=('Segoe UI', 10),
                     width=12, height=2,
                     relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5, pady=5)
        
        # Управление треком
        track_frame = tk.LabelFrame(frame, text=" Управление треком ", 
                                   font=('Segoe UI', 12, 'bold'),
                                   bg=self.secondary_bg, fg=self.fg_color,
                                   padx=20, pady=15)
        track_frame.pack(pady=15, fill='x', padx=30)
        
        tk.Label(track_frame, text="Номер трека:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=5)
        
        self.track_number = tk.Spinbox(track_frame, from_=1, to=128, 
                                      width=5, font=('Segoe UI', 11))
        self.track_number.pack(side=tk.LEFT, padx=5)
        
        tk.Label(track_frame, text="Громкость (dB):", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.volume_slider = tk.Scale(track_frame, from_=-60, to=6, 
                                     orient=tk.HORIZONTAL, length=200,
                                     bg=self.secondary_bg, fg=self.fg_color,
                                     highlightthickness=0)
        self.volume_slider.set(-6)
        self.volume_slider.pack(side=tk.LEFT, padx=5)
        
        tk.Button(track_frame, text="Применить", 
                 command=self.set_track_volume,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 10, 'bold'),
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=(20, 5))
        
        return frame
    
    def create_reference_tab(self):
        """Вкладка референсов"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        tk.Label(frame, text="🎵 Библиотека референсов", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # Список артистов
        artists_frame = tk.LabelFrame(frame, text=" Доступные профили ", 
                                     font=('Segoe UI', 12, 'bold'),
                                     bg=self.secondary_bg, fg=self.fg_color,
                                     padx=15, pady=15)
        artists_frame.pack(pady=15, fill='x', padx=30)
        
        artists = self.reference_analyzer.list_available_artists()
        
        self.artist_listbox = tk.Listbox(artists_frame, bg=self.bg_color,
                                         fg=self.fg_color, font=('Segoe UI', 11),
                                         height=10, selectmode=tk.SINGLE)
        for artist in artists:
            self.artist_listbox.insert(tk.END, artist)
        self.artist_listbox.pack(side=tk.LEFT, fill='both', expand=True, padx=5)
        
        scrollbar = ttk.Scrollbar(artists_frame, orient='vertical',
                                 command=self.artist_listbox.yview)
        self.artist_listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill='y')
        
        # Кнопка просмотра
        tk.Button(artists_frame, text="👁 Просмотреть профиль", 
                 command=self.show_artist_profile,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 11, 'bold'),
                 width=20, height=2,
                 relief='flat', cursor='hand2').pack(pady=10)
        
        # Информация о профиле
        self.profile_info = scrolledtext.ScrolledText(frame, 
                                                      bg=self.secondary_bg,
                                                      fg=self.fg_color,
                                                      font=('Segoe UI', 10),
                                                      height=15,
                                                      wrap=tk.WORD)
        self.profile_info.pack(pady=15, fill='both', expand=True, padx=30)
        self.profile_info.insert('1.0', "Выберите артиста и нажмите 'Просмотреть профиль'")
        
        return frame
    
    def create_manual_tab(self):
        """Вкладка мануалов"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        tk.Label(frame, text="📖 Поиск мануалов", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # Поиск
        search_frame = tk.Frame(frame, bg=self.bg_color)
        search_frame.pack(pady=15)
        
        tk.Label(search_frame, text="Название плагина:", 
                bg=self.bg_color, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=5)
        
        self.manual_search_entry = tk.Entry(search_frame, 
                                           bg=self.secondary_bg,
                                           fg=self.fg_color,
                                           font=('Segoe UI', 11),
                                           width=40)
        self.manual_search_entry.pack(side=tk.LEFT, padx=5)
        self.manual_search_entry.insert(0, "Pro-Q 3")
        
        tk.Button(search_frame, text="🔍 Найти", 
                 command=self.search_manual,
                 bg=self.accent_color, fg='white',
                 font=('Segoe UI', 11, 'bold'),
                 width=12, height=1,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        # Результат
        self.manual_result = scrolledtext.ScrolledText(frame, 
                                                       bg=self.secondary_bg,
                                                       fg=self.fg_color,
                                                       font=('Segoe UI', 10),
                                                       height=25,
                                                       wrap=tk.WORD)
        self.manual_result.pack(pady=15, fill='both', expand=True, padx=30)
        self.manual_result.insert('1.0', "Введите название плагина и нажмите 'Найти'")
        
        return frame
    
    def create_settings_tab(self):
        """Вкладка настроек"""
        frame = tk.Frame(self.notebook, bg=self.bg_color)
        
        tk.Label(frame, text="⚙ Настройки", 
                font=('Segoe UI', 20, 'bold'),
                bg=self.bg_color, fg=self.accent_color).pack(pady=(20, 10))
        
        # === API НАСТРОЙКИ ===
        api_frame = tk.LabelFrame(frame, text=" AI Настройки ", 
                                  font=('Segoe UI', 12, 'bold'),
                                  bg=self.secondary_bg, fg=self.fg_color,
                                  padx=20, pady=15)
        api_frame.pack(pady=15, fill='x', padx=30)
        
        # Инструкция
        tk.Label(api_frame, 
                text="Настройте подключение к AI API. Без корректных настроек AI-генерация работать не будет.", 
                bg=self.secondary_bg, fg='#a0a0a0',
                font=('Segoe UI', 9), wraplength=800, justify=tk.LEFT).pack(anchor='w', pady=(0, 10))
        
        # Поле API ключа + кнопки в одном фрейме
        api_input_frame = tk.Frame(api_frame, bg=self.secondary_bg)
        api_input_frame.pack(fill='x', pady=(0, 5))
        
        tk.Label(api_input_frame, text="API ключ:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.api_key_var = tk.StringVar()
        self.api_key_entry = tk.Entry(api_input_frame, 
                                     bg=self.bg_color,
                                     fg=self.fg_color,
                                     font=('Segoe UI', 10),
                                     textvariable=self.api_key_var,
                                     width=50)
        self.api_key_entry.pack(side=tk.LEFT, fill='x', expand=True, padx=(0, 5))
        
        # Поле Base URL
        base_url_frame = tk.Frame(api_frame, bg=self.secondary_bg)
        base_url_frame.pack(fill='x', pady=(5, 0))
        
        tk.Label(base_url_frame, text="API URL:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.base_url_var = tk.StringVar()
        self.base_url_entry = tk.Entry(base_url_frame, 
                                     bg=self.bg_color,
                                     fg=self.fg_color,
                                     font=('Segoe UI', 10),
                                     textvariable=self.base_url_var,
                                     width=55)
        self.base_url_entry.pack(side=tk.LEFT, fill='x', expand=True)
        
        # Поле Model
        model_frame = tk.Frame(api_frame, bg=self.secondary_bg)
        model_frame.pack(fill='x', pady=(5, 0))
        
        tk.Label(model_frame, text="Модель:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.model_var = tk.StringVar()
        self.model_entry = tk.Entry(model_frame, 
                                     bg=self.bg_color,
                                     fg=self.fg_color,
                                     font=('Segoe UI', 10),
                                     textvariable=self.model_var,
                                     width=55)
        self.model_entry.pack(side=tk.LEFT, fill='x', expand=True)
        
        # Кнопки для работы с API ключом
        api_btn_frame = tk.Frame(api_frame, bg=self.secondary_bg)
        api_btn_frame.pack(fill='x', pady=5)
        
        # Кнопка "Вставить из буфера"
        tk.Button(api_btn_frame, text="📋 Вставить", 
                 command=self.paste_api_key,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 width=12, height=1,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=2)
        
        # Кнопка "Загрузить из файла"
        tk.Button(api_btn_frame, text="📁 Из файла", 
                 command=self.load_api_key_from_file,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 width=12, height=1,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=2)
        
        # Кнопка "Очистить"
        tk.Button(api_btn_frame, text="🗑 Очистить", 
                 command=self.clear_api_key,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 width=12, height=1,
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=2)
        
        # Кнопка "Проверить ключ"
        self.api_validate_btn = tk.Button(api_btn_frame, text="✅ Проверить", 
                 command=self.validate_api_key,
                 bg=self.success_color, fg=self.bg_color,
                 font=('Segoe UI', 10, 'bold'),
                 width=12, height=1,
                 relief='flat', cursor='hand2')
        self.api_validate_btn.pack(side=tk.LEFT, padx=2)
        
        # Статус API ключа
        self.api_key_status_label = tk.Label(api_frame,
            text="Статус: Не проверен",
            font=('Segoe UI', 10),
            bg=self.secondary_bg, fg='#a0a0a0')
        self.api_key_status_label.pack(anchor='w', pady=(5, 0))
        
        # Показываем текущие настройки AI если есть
        current_key = self.config.get('ai.api_key', '')
        current_base_url = self.config.get('ai.base_url', 'https://api.moonshot.cn/v1')
        current_model = self.config.get('ai.model', 'kimi-k2-6')
        
        if current_key and current_key != 'YOUR_API_KEY_HERE':
            self.api_key_var.set(current_key)
        if current_base_url:
            self.base_url_var.set(current_base_url)
        if current_model:
            self.model_var.set(current_model)
        
        # Обновляем статус
        if current_key and current_key != 'YOUR_API_KEY_HERE':
            self.api_key_status_label.config(text=f"Статус: Ключ и URL загружены из конфига", fg=self.warning_color)
        else:
            self.api_key_status_label.config(text="Статус: Не настроено", fg='#a0a0a0')
        
        # === VST ПУТИ ===
        vst_frame = tk.LabelFrame(frame, text=" VST Пути ", 
                                  font=('Segoe UI', 12, 'bold'),
                                  bg=self.secondary_bg, fg=self.fg_color,
                                  padx=20, pady=15)
        vst_frame.pack(pady=15, fill='x', padx=30)
        
        self.vst_paths_list = tk.Listbox(vst_frame, bg=self.bg_color,
                                         fg=self.fg_color, font=('Segoe UI', 10),
                                         height=5)
        for path in self.config.get('vst.scan_paths', []):
            self.vst_paths_list.insert(tk.END, path)
        self.vst_paths_list.pack(fill='x', pady=5)
        
        btn_frame = tk.Frame(vst_frame, bg=self.secondary_bg)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="➕ Добавить путь", 
                 command=self.add_vst_path,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="🗑 Удалить путь", 
                 command=self.remove_vst_path,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 relief='flat', cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        # FL Studio путь
        fl_frame = tk.LabelFrame(frame, text=" FL Studio ", 
                                 font=('Segoe UI', 12, 'bold'),
                                 bg=self.secondary_bg, fg=self.fg_color,
                                 padx=20, pady=15)
        fl_frame.pack(pady=15, fill='x', padx=30)
        
        tk.Label(fl_frame, text="Путь к FL Studio.exe:", 
                bg=self.secondary_bg, fg=self.fg_color,
                font=('Segoe UI', 11)).pack(anchor='w')
        
        self.fl_path_entry = tk.Entry(fl_frame, 
                                     bg=self.bg_color,
                                     fg=self.fg_color,
                                     font=('Segoe UI', 10),
                                     width=50)
        self.fl_path_entry.pack(fill='x', pady=(0, 5))
        
        current_fl = self.config.get('fl_studio.executable_path', '')
        if current_fl:
            self.fl_path_entry.insert(0, current_fl)
        
        tk.Button(fl_frame, text="📁 Обзор", 
                 command=self.browse_fl_path,
                 bg=self.bg_color, fg=self.fg_color,
                 font=('Segoe UI', 10),
                 relief='flat', cursor='hand2').pack(anchor='e')
        
        # Кнопка сохранения
        tk.Button(frame, text="💾 Сохранить настройки", 
                 command=self.save_settings,
                 bg=self.success_color, fg=self.bg_color,
                 font=('Segoe UI', 13, 'bold'),
                 width=25, height=2,
                 relief='flat', cursor='hand2').pack(pady=30)
        
        return frame
    
    def create_status_bar(self):
        """Статус бар внизу"""
        self.status_bar = tk.Label(self.root, 
                                  text="✅ Готов к работе",
                                  bd=1, relief=tk.SUNKEN, anchor=tk.W,
                                  bg=self.secondary_bg, fg=self.success_color,
                                  font=('Segoe UI', 9))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def setup_clipboard_bindings(self):
        """Ctrl+C / Ctrl+V / Ctrl+A во ВСЕХ полях ввода, включая русскую раскладку (через keycode)"""
        
        def handle_key(event):
            """Универсальный обработчик: определяет физическую клавишу по keycode"""
            # keycodes на Windows: V=86, C=67, A=65 (физические клавиши, не зависят от раскладки)
            if not (event.state & 0x4):  # Ctrl не нажат
                return
            
            keycode = event.keycode
            
            if keycode in (86, 118):  # V / М (физическая клавиша)
                return paste_text(event)
            elif keycode in (67, 99):  # C / С (физическая клавиша)
                return copy_text(event)
            elif keycode in (65, 97):  # A / Ф (физическая клавиша)
                return select_all(event)
        
        def copy_text(event):
            """Копирует выделенный текст в буфер"""
            try:
                widget = event.widget
                selected = ""
                
                if isinstance(widget, tk.Text):
                    if widget.tag_ranges('sel'):
                        selected = widget.get('sel.first', 'sel.last')
                elif isinstance(widget, tk.Entry):
                    if widget.selection_present():
                        selected = widget.selection_get()
                elif isinstance(widget, tk.Spinbox):
                    if widget.selection_present():
                        selected = widget.selection_get()
                elif isinstance(widget, ttk.Combobox):
                    try:
                        selected = widget.selection_get()
                    except tk.TclError:
                        pass
                
                if selected:
                    self.root.clipboard_clear()
                    self.root.clipboard_append(selected)
                return 'break'
            except Exception:
                return 'break'
        
        def paste_text(event):
            """Вставка для любого виджета ввода"""
            try:
                text = self.root.clipboard_get()
                widget = event.widget
                
                if isinstance(widget, tk.Text):
                    try:
                        if widget.tag_ranges('sel'):
                            widget.delete('sel.first', 'sel.last')
                    except Exception:
                        pass
                    widget.insert('insert', text)
                    return 'break'
                
                elif isinstance(widget, tk.Entry):
                    if widget.selection_present():
                        widget.delete('sel.first', 'sel.last')
                    pos = widget.index('insert')
                    widget.insert(pos, text)
                    return 'break'
                
                elif isinstance(widget, tk.Spinbox):
                    current = widget.get()
                    if widget.selection_present():
                        sel_start = widget.index('sel.first')
                        sel_end = widget.index('sel.last')
                        new_text = current[:sel_start] + text + current[sel_end:]
                    else:
                        cursor = widget.index('insert')
                        new_text = current[:cursor] + text + current[cursor:]
                    widget.delete(0, tk.END)
                    widget.insert(0, new_text)
                    return 'break'
                
                elif isinstance(widget, ttk.Combobox):
                    current = widget.get()
                    try:
                        sel = widget.selection_get()
                        new_text = current.replace(sel, text, 1)
                    except tk.TclError:
                        new_text = current + text
                    widget.set(new_text)
                    return 'break'
                
                return 'break'
            except tk.TclError:
                return 'break'
        
        def select_all(event):
            """Выделяет весь текст"""
            try:
                widget = event.widget
                if isinstance(widget, tk.Text):
                    widget.tag_add('sel', '1.0', 'end')
                elif isinstance(widget, (tk.Entry, tk.Spinbox)):
                    widget.selection_range(0, tk.END)
                elif isinstance(widget, ttk.Combobox):
                    widget.selection_range(0, tk.END)
                return 'break'
            except Exception:
                return 'break'
        
        def bind_all_input_widgets(widget):
            """Рекурсивно привязывает биндинги ко всем полям ввода"""
            for child in widget.winfo_children():
                widget_type = child.winfo_class()
                is_input = (widget_type in ('TEntry', 'TSpinbox', 'TCombobox') or
                           isinstance(child, (tk.Entry, tk.Text, tk.Spinbox)))
                
                if is_input:
                    # Используем keycode вместо символов — работает на любой раскладке
                    child.bind('<Control-KeyPress>', handle_key)
                    # Добавляем стандартные английские для совместимости
                    child.bind('<Control-v>', paste_text)
                    child.bind('<Control-c>', copy_text)
                    child.bind('<Control-a>', select_all)
                
                # Рекурсивно для вложенных фреймов
                if child.winfo_children():
                    bind_all_input_widgets(child)
        
        bind_all_input_widgets(self.root)
    
    # ==== МЕТОДЫ ДЕЙСТВИЙ ====
    
    def show_welcome(self):
        """Показывает приветствие"""
        pass  # Уже отображено в интерфейсе
    
    def get_api_status_text(self):
        """Возвращает текст статуса API"""
        if self.config.is_api_key_set():
            return "✅ API ключ Kimi: Настроен"
        return "❌ API ключ Kimi: Не настроен (перейдите во вкладку 'Настройки')"
    
    def get_api_status_color(self):
        """Возвращает цвет статуса API"""
        if self.config.is_api_key_set():
            return self.success_color
        return self.warning_color
    
    def update_recent_presets(self):
        """Обновляет список последних пресетов"""
        self.recent_presets_list.delete(0, tk.END)
        presets = self.preset_builder.list_presets()[:10]
        for preset in presets:
            self.recent_presets_list.insert(tk.END, preset)
    
    def scan_vst_tab(self):
        """Переключает на вкладку сканера"""
        self.notebook.select(self.scanner_frame)
    
    def go_to_ai_tab(self):
        """Переключает на вкладку AI"""
        self.notebook.select(self.ai_frame)
    
    def start_vst_scan(self):
        """Запускает сканирование VST"""
        vst_config = self.config.get_vst_config()
        if not vst_config or not vst_config.get('scan_paths'):
            messagebox.showwarning("Внимание", "Настройте пути к VST во вкладке 'Настройки'")
            return
        
        self.scan_status.config(text="⏳ Сканирование...")
        self.scan_progress.start()
        
        # Запускаем в отдельном потоке
        thread = threading.Thread(target=self._scan_vst_worker, args=(vst_config,))
        thread.daemon = True
        thread.start()
    
    def _scan_vst_worker(self, vst_config):
        """Рабочий поток сканирования"""
        try:
            scanner = VSTScanner(vst_config)
            plugins = scanner.scan()
            self.vst_plugins = plugins
            
            # Обновляем UI в главном потоке
            self.root.after(0, self._update_scan_results, plugins)
        except Exception as e:
            self.root.after(0, self._scan_error, str(e))
    
    def _update_scan_results(self, plugins):
        """Обновляет результаты сканирования"""
        self.plugin_tree.delete(*self.plugin_tree.get_children())
        
        for plugin in plugins:
            icon = "🎹" if plugin.is_instrument else "🔧"
            self.plugin_tree.insert('', tk.END, values=(
                f"{icon} {plugin.name}",
                plugin.manufacturer,
                plugin.format.upper(),
                "Инструмент" if plugin.is_instrument else "Эффект"
            ))
        
        self.scan_progress.stop()
        self.scan_status.config(text=f"✅ Найдено {len(plugins)} плагинов")
        self.stats_label.config(text=f"Всего плагинов: {len(plugins)}")
        self.status_bar.config(text=f"✅ Сканирование завершено: {len(plugins)} плагинов")
    
    def _scan_error(self, error):
        """Обработка ошибки сканирования"""
        self.scan_progress.stop()
        self.scan_status.config(text=f"❌ Ошибка: {error}")
        messagebox.showerror("Ошибка", f"Не удалось отсканировать плагины:\n{error}")
    
    def save_scan_results(self):
        """Сохраняет результаты сканирования"""
        if not self.vst_plugins:
            messagebox.showwarning("Внимание", "Сначала выполните сканирование")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile="vst_plugins.json"
        )
        
        if filepath:
            try:
                scanner = VSTScanner(self.config.get_vst_config())
                scanner.plugins = self.vst_plugins
                scanner.export_to_json(filepath)
                messagebox.showinfo("Успех", f"Результаты сохранены:\n{filepath}")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))
    
    def copy_plugin_list(self):
        """Копирует список плагинов в буфер обмена"""
        if not self.vst_plugins:
            return
        
        text = "\n".join([p.name for p in self.vst_plugins])
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_bar.config(text="📋 Список плагинов скопирован в буфер обмена")
    
    def generate_preset(self):
        """Генерирует пресет"""
        instrument = self.instrument_var.get()
        reference = self.reference_var.get()
        description = self.description_text.get('1.0', tk.END).strip()
        
        if not description:
            messagebox.showwarning("Внимание", "Введите описание звука")
            return
        
        self.result_text.delete('1.0', tk.END)
        self.result_text.insert('1.0', "⏳ Генерация пресета...\n\n")
        self.status_bar.config(text="⏳ AI генерирует пресет...")
        
        # Запускаем в отдельном потоке
        thread = threading.Thread(target=self._generate_preset_worker, 
                                 args=(instrument, reference, description))
        thread.daemon = True
        thread.start()
    
    def _generate_preset_worker(self, instrument, reference, description):
        """Рабочий поток генерации"""
        try:
            # Если нет API ключа, используем шаблоны
            if not self.config.is_api_key_set():
                self.root.after(0, self._generate_from_template, instrument, reference)
                return
            
            # Иначе используем AI (требуется интернет и API ключ)
            from vibe_sound.ai_engine.kimi_client import KimiClient, PresetRequest
            
            ai_config = self.config.get_ai_config()
            client = KimiClient(
                api_key=ai_config.get('api_key'),
                base_url=ai_config.get('base_url', 'https://api.moonshot.cn/v1'),
                model=ai_config.get('model', 'kimi-k2-6')
            )
            
            available = [p.name for p in self.vst_plugins[:20]] if self.vst_plugins else []
            
            request = PresetRequest(
                instrument_type=instrument,
                reference_artist=reference or 'generic',
                available_plugins=available,
                additional_notes=description
            )
            
            raw_response = client.generate_preset(request)
            
            # Нормализуем ответ AI (JSON или raw text → стандартная структура)
            from vibe_sound.ai_engine.ai_response_parser import parse_ai_response
            response = parse_ai_response(raw_response, instrument=instrument, style=reference or 'custom')
            
            self.root.after(0, self._display_preset_result, response, instrument, reference)
            
        except Exception as e:
            self.root.after(0, self._preset_error, str(e))
    
    def _generate_from_template(self, instrument, reference):
        """Генерирует из шаблона"""
        template_map = {
            'guitar': 'rock_guitar',
            'vocals': 'clean_vocals',
            'drums': 'hip_hop_drums',
            'bass': 'bass_foundation'
        }
        
        template = template_map.get(instrument, 'rock_guitar')
        preset = self.preset_builder.create_preset_from_template(template, instrument, reference or 'custom')
        
        if preset:
            self.current_preset = preset
            result = f"✅ Пресет создан (из шаблона): {preset.name}\n\n"
            result += f"Инструмент: {preset.instrument}\n"
            result += f"Стиль: {preset.style}\n\n"
            result += "Цепочка обработки:\n"
            for i, plugin in enumerate(preset.plugins, 1):
                result += f"  {i}. {plugin.plugin_name}\n"
                if plugin.parameters:
                    for param, value in plugin.parameters.items():
                        result += f"     - {param}: {value}\n"
            
            self.result_text.delete('1.0', tk.END)
            self.result_text.insert('1.0', result)
            self.status_bar.config(text=f"✅ Пресет создан: {preset.name}")
            self.update_recent_presets()
        else:
            self._preset_error("Не удалось создать пресет из шаблона")
    
    def _display_preset_result(self, response, instrument, reference):
        """Отображает результат генерации (структурированный JSON или raw text)"""
        if 'error' in response:
            self._preset_error(response['error'])
            return
        
        try:
            preset = self.preset_builder.create_preset_from_ai_response(
                response,
                name=f"{instrument}_{reference or 'custom'}",
                instrument=instrument,
                style=reference or 'custom'
            )
            self.current_preset = preset
            
            # Заголовок
            result = f"✅ AI создал пресет: {preset.name}\n\n"
            result += f"Инструмент: {preset.instrument}\n"
            result += f"Стиль: {preset.style}\n"
            result += f"Источник: {'AI-анализ (raw text)' if response.get('source') == 'ai_text' else 'AI (JSON)'}\n\n"
            
            # Обоснование AI (если есть)
            ai_text = response.get('ai_text', '')
            reasoning = response.get('reasoning', '')
            if ai_text and len(ai_text) > len(reasoning):
                result += f"💡 AI-совет:\n{ai_text[:800]}\n\n"
            elif reasoning:
                result += f"💡 Обоснование:\n{reasoning}\n\n"
            
            # Цепочка плагинов
            result += "🎛 Цепочка обработки:\n"
            for i, plugin in enumerate(preset.plugins, 1):
                result += f"  {i}. {plugin.plugin_name}\n"
                if plugin.parameters:
                    for param, value in plugin.parameters.items():
                        result += f"     - {param}: {value}\n"
            
            self.result_text.delete('1.0', tk.END)
            self.result_text.insert('1.0', result)
            self.status_bar.config(text=f"✅ AI пресет создан: {preset.name}")
            self.update_recent_presets()
            
        except Exception as e:
            self._preset_error(str(e))
    
    def _preset_error(self, error):
        """Обработка ошибки пресета"""
        self.result_text.delete('1.0', tk.END)
        self.result_text.insert('1.0', f"❌ Ошибка генерации:\n{error}\n\n"
                                        f"Убедитесь, что:\n"
                                        f"1. Установлен API ключ Kimi\n"
                                        f"2. Есть подключение к интернету\n\n"
                                        f"Или используйте шаблоны (без API)")
        self.status_bar.config(text=f"❌ Ошибка: {error}")
    
    def save_current_preset(self):
        """Сохраняет пресет: спрашивает имя, сохраняет в проект"""
        if not self.current_preset:
            messagebox.showwarning("Внимание", "Сначала создайте пресет")
            return
        
        name = simpledialog.askstring(
            "Сохранение пресета",
            "Введите имя пресета:",
            initialvalue=self.current_preset.name
        )
        if not name or not name.strip():
            return
        
        name = name.strip()
        self.preset_builder.save_preset(name)
        messagebox.showinfo("Успех", f"Пресет сохранен:\n{name}")
        self.update_recent_presets()
    
    def export_preset_for_fl(self):
        """Экспортирует пресет для FL Studio: JSON + TXT инструкция"""
        if not self.current_preset:
            messagebox.showwarning("Внимание", "Сначала создайте пресет")
            return
        
        name = simpledialog.askstring(
            "Экспорт для FL Studio",
            "Введите имя:",
            initialvalue=self.current_preset.name
        )
        if not name or not name.strip():
            return
        name = name.strip()
        
        # Папка FL Studio
        fl_dir = r"C:\Users\ARKESTR\Documents\Image-Line\FL Studio\Presets\Mixer presets\VibeSound"
        try:
            os.makedirs(fl_dir, exist_ok=True)
            
            # 1. JSON с данными
            json_path = os.path.join(fl_dir, f"{name}.json")
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(self.current_preset.to_dict(), f, indent=2, ensure_ascii=False)
            
            # 2. TXT с пошаговой инструкцией
            txt_path = os.path.join(fl_dir, f"{name} (инструкция).txt")
            plugins_lines = "\n".join([
                f"  {i}. {p.plugin_name}" + 
                (f"  ({', '.join(f'{k}={v}' for k,v in p.parameters.items())})" if p.parameters else "")
                for i, p in enumerate(self.current_preset.plugins, 1)
            ])
            
            txt = f"""=== Vibe Sound — Пресет: {name} ===
Инструмент: {self.current_preset.instrument}
Стиль: {self.current_preset.style}

=== Цепочка обработки (добавьте вручную в микшере) ===
{plugins_lines}

=== Как применить в FL Studio ===
1. Откройте микшер (клавиша F9)
2. Выберите трек
3. Кликните пустой слот эффекта
4. Выберите плагин из списка выше
5. Настройте параметры согласно значениям
6. Повторите для каждого плагина в цепочке

=== Примечание ===
.fst — это бинарный формат ОДНОГО плагина.
Цепочку из нескольких плагинов нельзя сохранить как один .fst.
Используйте эту инструкцию для ручного применения.
"""
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(txt)
            
            messagebox.showinfo("Экспорт готов", 
                f"Файлы созданы:\n\n"
                f"📄 {json_path}\n"
                f"📝 {txt_path}\n\n"
                f"Откройте .txt для пошаговой инструкции.")
            self.status_bar.config(text="✅ Экспортировано для FL Studio")
            
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def load_preset(self):
        """Загружает пресет из файла"""
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filepath:
            preset = self.preset_builder.load_preset(filepath)
            if preset:
                self.current_preset = preset
                messagebox.showinfo("Успех", f"Пресет загружен:\n{preset.name}")
                self.update_recent_presets()
    
    def apply_preset_to_fl(self):
        """Одна кнопка = полная автоматика: найти FL, запустить, подключить, загрузить"""
        if not self.current_preset:
            messagebox.showwarning("Внимание", "Сначала создайте пресет")
            return
        
        # Запускаем в отдельном потоке чтобы GUI не зависал
        self.status_bar.config(text="⏳ Ищем FL Studio...")
        self.root.update()
        thread = threading.Thread(target=self._apply_preset_auto_worker)
        thread.daemon = True
        thread.start()
    
    def _apply_preset_auto_worker(self):
        """Рабочий поток: автоматическое применение пресета"""
        try:
            # Шаг 1: Найти FL Studio (.exe)
            fl_path = self.config.get('fl_studio.executable_path', '')
            resolved = self._resolve_fl_executable(fl_path)
            if not resolved:
                resolved = self._find_fl_studio()
            if not resolved:
                self.root.after(0, lambda: [
                    self.status_bar.config(text="❌ FL Studio не найден. Укажите путь в Настройках"),
                    messagebox.showerror("Ошибка", "FL Studio не найден.\n\nУкажите путь к папке или .exe во вкладке 'Настройки'")
                ])
                return
            
            fl_path = resolved
            self.fl_automation.executable_path = fl_path
            self.root.after(0, lambda: self.status_bar.config(text="✅ FL Studio найден, проверяем запуск..."))
            
            # Шаг 2: Проверить запущен ли FL
            try:
                import psutil
                fl_running = any('FL' in (p.info.get('name') or '') for p in psutil.process_iter(['name']))
            except:
                fl_running = False
            
            # Шаг 3: Если не запущен — запустить
            if not fl_running:
                self.root.after(0, lambda: self.status_bar.config(text="🚀 Запускаем FL Studio..."))
                import subprocess
                subprocess.Popen([fl_path])
                # Ждём появления окна (до 20 сек)
                for i in range(40):
                    self.root.after(0, lambda i=i: self.status_bar.config(text=f"⏳ Ждём FL Studio... {i*0.5:.0f}s"))
                    import time
                    time.sleep(0.5)
                    try:
                        import psutil
                        if any('FL' in (p.info.get('name') or '') for p in psutil.process_iter(['name'])):
                            break
                    except:
                        pass
            
            # Шаг 4: Подключиться через UIA
            self.root.after(0, lambda: self.status_bar.config(text="🔗 Подключаемся к FL Studio..."))
            connected = self.fl_automation.connect(timeout_s=15)
            if not connected:
                self.root.after(0, lambda: [
                    self.status_bar.config(text="❌ Не удалось подключиться к FL Studio"),
                    messagebox.showwarning("Внимание", "FL Studio запущен, но не удалось подключиться через UIA.\n\nДобавьте плагины вручную в микшере (F9).")
                ])
                return
            
            # Шаг 5: Открыть микшер
            self.root.after(0, lambda: self.status_bar.config(text="🎛 Открываем микшер..."))
            mixer_ok = self.fl_automation.open_mixer(timeout_s=5)
            if not mixer_ok:
                self.root.after(0, lambda: [
                    self.status_bar.config(text="⚠️ Микшер не открылся автоматически"),
                    messagebox.showinfo("Инструкция", "Нажмите F9 в FL Studio для открытия микшера, затем добавьте плагины вручную.")
                ])
                return
            
            # Шаг 6: Загрузить плагины
            plugins = self.current_preset.plugins
            total = len(plugins)
            loaded = 0
            for i, plugin in enumerate(plugins):
                self.root.after(0, lambda p=plugin.plugin_name, i=i, t=total: 
                    self.status_bar.config(text=f"⏳ Загружаем {p}... ({i+1}/{t})")
                )
                ok = self.fl_automation.load_plugin_in_slot(plugin.plugin_name, slot_index=i)
                if ok:
                    loaded += 1
            
            # Шаг 7: Готово
            plugins_text = ", ".join([p.plugin_name for p in plugins])
            
            if loaded == 0:
                # Автозагрузка не сработала — показываем инструкцию
                self.root.after(0, lambda: [
                    self.status_bar.config(text="⚠️ Автозагрузка не сработала — см. инструкцию"),
                    messagebox.showwarning("Внимание", 
                        f"Не удалось автоматически загрузить плагины.\n\n"
                        f"Это нормально — FL Studio требует ручного выбора плагинов.\n\n"
                        f"Список плагинов:\n{plugins_text}\n\n"
                        f"1. В FL Studio нажмите F9 (микшер)\n"
                        f"2. Выберите трек\n"
                        f"3. Кликните пустой слот → More plugins\n"
                        f"4. Введите имя плагина и нажмите Enter")
                ])
            elif loaded < total:
                # Частично загружено
                self.root.after(0, lambda: [
                    self.status_bar.config(text=f"✅ Загружено {loaded}/{total} плагинов"),
                    messagebox.showinfo("Частично", 
                        f"Загружено {loaded} из {total} плагинов.\n\n"
                        f"Оставшиеся добавьте вручную:\n{plugins_text}")
                ])
            else:
                # Всё загружено
                self.root.after(0, lambda: [
                    self.status_bar.config(text=f"✅ Загружено {loaded}/{total} плагинов: {plugins_text}"),
                    messagebox.showinfo("Готово", f"Пресет применен!\n\nЗагружено плагинов: {loaded}/{total}\n\n{plugins_text}")
                ])
            
        except Exception as e:
            self.root.after(0, lambda: [
                self.status_bar.config(text=f"❌ Ошибка: {str(e)[:50]}"),
                messagebox.showerror("Ошибка", f"Не удалось применить пресет:\n{str(e)}")
            ])
    
    def _resolve_fl_executable(self, path):
        """Если путь — папка, ищет .exe внутри. Если файл — проверяет что это .exe"""
        if not path or not os.path.exists(path):
            return None
        if os.path.isfile(path) and path.lower().endswith('.exe'):
            return path
        if os.path.isdir(path):
            # Ищем FL*.exe в папке
            for item in os.listdir(path):
                if item.lower().endswith('.exe') and 'fl' in item.lower():
                    return os.path.join(path, item)
            # Ищем во вложенных папках (64bit, x64 и т.д.)
            for root, dirs, files in os.walk(path):
                for f in files:
                    if f.lower().endswith('.exe') and 'fl' in f.lower():
                        return os.path.join(root, f)
        return None
    
    def _find_fl_studio(self):
        """Ищет FL Studio: сначала по сохранённому пути, потом стандартные"""
        # 1. Проверяем сохранённый путь (папка или .exe)
        saved = self.config.get('fl_studio.executable_path', '')
        resolved = self._resolve_fl_executable(saved)
        if resolved:
            return resolved
        
        # 2. Стандартные пути
        possible = [
            r"C:\Program Files\Image-Line\FL Studio 2024",
            r"C:\Program Files\Image-Line\FL Studio 21",
            r"C:\Program Files\Image-Line\FL Studio 20",
            r"C:\Program Files (x86)\Image-Line\FL Studio 2024",
            r"C:\Program Files (x86)\Image-Line\FL Studio 21",
            r"C:\Program Files (x86)\Image-Line\FL Studio 20",
        ]
        for p in possible:
            resolved = self._resolve_fl_executable(p)
            if resolved:
                # Сохраняем найденный .exe
                self.config.set('fl_studio.executable_path', resolved)
                self.config.save()
                return resolved
        return None
    
    def set_track_volume(self):
        """Устанавливает громкость трека через UIA или fallback"""
        volume = self.volume_slider.get()
        track = int(self.track_number.get())
        
        if self.fl_automation.is_connected():
            success = self.fl_automation.set_track_volume_db(track, volume)
            if success:
                self.status_bar.config(text=f"🎹 Трек {track}: {volume} dB (UIA)")
                return
        
        # Fallback
        messagebox.showinfo("FL Studio", 
            f"Трек {track}: громкость {volume} dB\n\n"
            f"Примените вручную или подключитесь к FL Studio")
    
    def fl_mute_all(self):
        """Mute all"""
        if self.fl_automation.is_connected():
            # Ищем кнопку Mute в accessibility tree
            self.fl_automation.executor.keyboard_input(keys="^m")  # Ctrl+M fallback
            self.status_bar.config(text="🎹 Mute All (UIA)")
        else:
            self._send_fl_command("mute_all")
    
    def fl_solo_track(self):
        """Solo track"""
        track = int(self.track_number.get())
        if self.fl_automation.is_connected():
            self.fl_automation.executor.keyboard_input(keys="^s")
            self.status_bar.config(text=f"🎹 Solo Track {track} (UIA)")
        else:
            self._send_fl_command(f"solo_track_{track}")
    
    def fl_stop(self):
        """Stop"""
        if self.fl_automation.is_connected():
            self.fl_automation.press_stop()
            self.status_bar.config(text="🎹 Stop (UIA)")
        else:
            self._send_fl_key('space')
    
    def fl_play(self):
        """Play"""
        if self.fl_automation.is_connected():
            self.fl_automation.press_play()
            self.status_bar.config(text="🎹 Play (UIA)")
        else:
            self._send_fl_key('space')
    
    def fl_record(self):
        """Record"""
        if self.fl_automation.is_connected():
            self.fl_automation.executor.keyboard_input(keys="^r")
            self.status_bar.config(text="🎹 Record (UIA)")
        else:
            self._send_fl_key('r')
    
    def _send_fl_key(self, key):
        """Отправляет клавишу в FL Studio (legacy fallback)"""
        try:
            import pyautogui
            pyautogui.keyDown(key)
            pyautogui.keyUp(key)
            self.status_bar.config(text=f"🎹 Отправлена команда: {key}")
        except ImportError:
            pass
    
    def _send_fl_command(self, command):
        """Отправляет команду в FL Studio (legacy stub)"""
        self.status_bar.config(text=f"🎹 Команда: {command}")
    
    def show_artist_profile(self):
        """Показывает профиль артиста"""
        selection = self.artist_listbox.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите артиста из списка")
            return
        
        artist_name = self.artist_listbox.get(selection[0])
        artist_key = artist_name.lower().replace(' ', '_')
        profile = self.reference_analyzer.get_artist_profile(artist_key)
        
        if profile:
            info = f"🎵 {profile.name}\n"
            info += f"Жанр: {profile.genre}\n"
            info += f"Эра: {profile.era}\n\n"
            
            info += "Ключевые характеристики:\n"
            for char in profile.key_characteristics:
                info += f"  • {char}\n"
            
            info += f"\nТипичные плагины:\n"
            for plugin in profile.typical_plugins:
                info += f"  • {plugin}\n"
            
            info += f"\nЧастотный профиль:\n"
            for freq, desc in profile.frequency_profile.items():
                info += f"  {freq}: {desc}\n"
            
            info += f"\nДинамика:\n"
            for dyn, desc in profile.dynamics_profile.items():
                info += f"  {dyn}: {desc}\n"
            
            self.profile_info.delete('1.0', tk.END)
            self.profile_info.insert('1.0', info)
    
    def search_manual(self):
        """Ищет мануал"""
        plugin_name = self.manual_search_entry.get().strip()
        if not plugin_name:
            return
        
        self.manual_result.delete('1.0', tk.END)
        self.manual_result.insert('1.0', f"🔍 Поиск мануала для {plugin_name}...\n\n")
        self.status_bar.config(text=f"🔍 Поиск мануала: {plugin_name}")
        
        # Запускаем в отдельном потоке
        thread = threading.Thread(target=self._search_manual_worker, args=(plugin_name,))
        thread.daemon = True
        thread.start()
    
    def _search_manual_worker(self, plugin_name):
        """Рабочий поток поиска мануала"""
        try:
            result = self.manual_fetcher.get_plugin_documentation(plugin_name)
            self.root.after(0, self._display_manual_result, result)
        except Exception as e:
            self.root.after(0, self._display_manual_result, f"Ошибка: {str(e)}")
    
    def _display_manual_result(self, result):
        """Отображает результат поиска мануала"""
        self.manual_result.delete('1.0', tk.END)
        self.manual_result.insert('1.0', result)
        self.status_bar.config(text="✅ Мануал найден")
    
    def add_vst_path(self):
        """Добавляет путь к VST"""
        path = filedialog.askdirectory(title="Выберите папку с VST-плагинами")
        if path:
            self.vst_paths_list.insert(tk.END, path)
    
    def remove_vst_path(self):
        """Удаляет путь к VST"""
        selection = self.vst_paths_list.curselection()
        if selection:
            self.vst_paths_list.delete(selection[0])
    
    def browse_fl_path(self):
        """Выбирает путь к FL Studio"""
        filepath = filedialog.askopenfilename(
            filetypes=[("Executable", "*.exe")],
            title="Выберите FL Studio.exe"
        )
        if filepath:
            self.fl_path_entry.delete(0, tk.END)
            self.fl_path_entry.insert(0, filepath)
    
    def paste_api_key(self):
        """Вставляет API ключ из буфера обмена"""
        try:
            clipboard_text = self.root.clipboard_get().strip()
            if clipboard_text:
                self.api_key_var.set(clipboard_text)
                self.api_key_status_label.config(
                    text=f"Статус: Вставлено из буфера ({len(clipboard_text)} символов)", 
                    fg=self.warning_color)
                self.status_bar.config(text="📋 API ключ вставлен из буфера обмена")
                
                # Автоматически проверяем если ключ похож на настоящий
                if len(clipboard_text) > 20:
                    self.validate_api_key()
            else:
                messagebox.showwarning("Буфер пуст", "В буфере обмена нет текста.\n\n"
                                      "1. Скопируйте API ключ (Ctrl+C)\n"
                                      "2. Нажмите кнопку 'Вставить'")
        except tk.TclError:
            messagebox.showwarning("Буфер пуст", "В буфере обмена нет текста.\n\n"
                                  "Скопируйте API ключ и попробуйте снова.")
    
    def load_api_key_from_file(self):
        """Загружает API ключ из текстового файла"""
        filepath = filedialog.askopenfilename(
            title="Выберите файл с API ключом",
            filetypes=[
                ("Текстовые файлы", "*.txt"),
                ("Все файлы", "*.*")
            ]
        )
        
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    # Берём первую непустую строку
                    lines = [line.strip() for line in content.split('\n') if line.strip()]
                    if lines:
                        api_key = lines[0]
                        self.api_key_var.set(api_key)
                        self.api_key_status_label.config(
                            text=f"Статус: Загружен из файла ({len(api_key)} символов)", 
                            fg=self.warning_color)
                        self.status_bar.config(text=f"📁 API ключ загружен из файла: {os.path.basename(filepath)}")
                        
                        # Автопроверка
                        if len(api_key) > 20:
                            self.validate_api_key()
                    else:
                        messagebox.showerror("Ошибка", "Файл пуст или не содержит ключа")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось прочитать файл:\n{str(e)}")
    
    def clear_api_key(self):
        """Очищает поле API ключа"""
        self.api_key_var.set("")
        self.api_key_status_label.config(text="Статус: Очищено", fg='#a0a0a0')
        self.status_bar.config(text="🗑 API ключ очищен")
    
    def validate_api_key(self):
        """Проверяет валидность API ключа"""
        api_key = self.api_key_var.get().strip()
        base_url = self.base_url_var.get().strip()
        model = self.model_var.get().strip()
        
        if not api_key:
            self.api_key_status_label.config(text="Статус: Ключ не введён", fg=self.warning_color)
            messagebox.showwarning("Внимание", "Введите API ключ перед проверкой")
            return
        
        if api_key == 'YOUR_API_KEY_HERE':
            self.api_key_status_label.config(text="Статус: Нужно заменить placeholder", fg=self.warning_color)
            messagebox.showwarning("Внимание", "Замените YOUR_API_KEY_HERE на реальный ключ")
            return
        
        # Fallback: если base_url или model пустые — берём из конфига
        if not base_url:
            base_url = self.config.get('ai.base_url', 'https://api.moonshot.cn/v1')
            self.base_url_var.set(base_url)
        if not model:
            model = self.config.get('ai.model', 'kimi-k2-6')
            self.model_var.set(model)
        
        # Визуальная обратная связь
        self.api_validate_btn.config(text="⏳ Проверка...", state='disabled')
        self.api_key_status_label.config(text=f"Статус: Проверка {base_url}...", fg=self.warning_color)
        self.status_bar.config(text=f"⏳ Проверка API ключа на {base_url}...")
        self.root.update()
        
        # Запускаем проверку в отдельном потоке
        thread = threading.Thread(target=self._validate_api_worker, args=(api_key, base_url, model))
        thread.daemon = True
        thread.start()
    
    def _validate_api_worker(self, api_key, base_url, model):
        """Рабочий поток проверки API с детальной диагностикой"""
        try:
            import requests
            from vibe_sound.ai_engine.kimi_client import KimiClient
            
            # Быстрая проверка: доступен ли endpoint вообще
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            try:
                r = requests.get(f"{base_url}/models", headers=headers, timeout=10)
                if r.status_code == 200:
                    self.root.after(0, self._api_key_valid, api_key)
                    return
                elif r.status_code in (401, 403):
                    self.root.after(0, self._api_key_invalid, f"Ключ не принят сервером ({r.status_code}). Возможно, неверный base_url или ключ.")
                    return
                else:
                    # Пробуем через KimiClient на всякий случай
                    pass
            except requests.exceptions.ConnectionError:
                self.root.after(0, self._api_key_invalid, f"Не удалось подключиться к {base_url}. Проверьте интернет.")
                return
            except Exception:
                pass
            
            client = KimiClient(api_key=api_key, base_url=base_url, model=model)
            is_valid = client.validate_api_key()
            
            if is_valid:
                self.root.after(0, self._api_key_valid, api_key)
            else:
                self.root.after(0, self._api_key_invalid, "Сервер отклонил запрос. Проверьте base_url, ключ и баланс.")
                
        except Exception as e:
            self.root.after(0, self._api_key_invalid, str(e))
    
    def _api_key_valid(self, api_key):
        """API ключ валиден"""
        base_url = self.base_url_var.get().strip() or self.config.get('ai.base_url', '')
        model = self.model_var.get().strip() or self.config.get('ai.model', '')
        self.api_validate_btn.config(text="✅ Проверить", state='normal')
        self.api_key_status_label.config(
            text=f"Статус: ✅ Ключ рабочий! ({len(api_key)} символов)", 
            fg=self.success_color)
        self.status_bar.config(text=f"✅ API подтверждён: {base_url}")
        messagebox.showinfo("Успех", f"API ключ действителен!\n\n"
                           f"URL: {base_url}\n"
                           f"Модель: {model}\n\n"
                           f"AI-генерация пресетов доступна.")
    
    def _api_key_invalid(self, error):
        """API ключ невалиден"""
        self.api_validate_btn.config(text="✅ Проверить", state='normal')
        self.api_key_status_label.config(
            text=f"Статус: ❌ Ошибка: {error[:50]}", 
            fg=self.accent_color)
        self.status_bar.config(text=f"❌ Ошибка API: {error[:50]}")
        messagebox.showerror("Ошибка", f"API ключ не работает:\n\n{error}\n\n"
                            "Проверьте:\n"
                            "1. Правильность ключа\n"
                            "2. Подключение к интернету\n"
                            "3. Наличие средств на балансе")

    def save_settings(self):
        """Сохраняет настройки"""
        # API ключ
        api_key = self.api_key_var.get().strip()
        if api_key:
            self.config.set('ai.api_key', api_key)
        
        # Base URL (fallback на конфиг если поле пустое)
        base_url = self.base_url_var.get().strip()
        if not base_url:
            base_url = self.config.get('ai.base_url', 'https://api.moonshot.cn/v1')
            self.base_url_var.set(base_url)
        self.config.set('ai.base_url', base_url)
        
        # Model (fallback на конфиг если поле пустое)
        model = self.model_var.get().strip()
        if not model:
            model = self.config.get('ai.model', 'kimi-k2-6')
            self.model_var.set(model)
        self.config.set('ai.model', model)
        
        # VST пути
        paths = list(self.vst_paths_list.get(0, tk.END))
        self.config.set('vst.scan_paths', paths)
        
        # FL Studio путь
        fl_path = self.fl_path_entry.get().strip()
        if fl_path:
            self.config.set('fl_studio.executable_path', fl_path)
        
        self.config.save()
        
        # Обновляем статус
        self.api_status_label.config(
            text=self.get_api_status_text(),
            fg=self.get_api_status_color()
        )
        
        messagebox.showinfo("Успех", "Настройки сохранены!")
        self.status_bar.config(text="✅ Настройки сохранены")
    
    def show_about(self):
        """Показывает информацию о программе"""
        messagebox.showinfo("О программе",
            "🎛 Vibe Sound Production\n"
            "Версия: 1.0.0\n\n"
            "AI-ассистент для звукорежиссёров\n"
            "Автоматизация создания звука под референсы\n\n"
            "Использует: Kimi K2.6, Python, FL Studio API")


def main():
    """Точка входа GUI"""
    root = tk.Tk()
    app = VibeSoundGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
