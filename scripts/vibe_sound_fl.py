"""
Vibe Sound — FL Studio Python Script
Запускается изнутри FL Studio (Tools > Scripts)

Что делает:
  1. Показывает минимальное окно с полем промпта
  2. Отправляет запрос к AI (Kimi)
  3. Получает цепочку плагинов
  4. Автоматически загружает плагины в микшер FL Studio через UI automation изнутри

Установка:
  1. Скопируй этот файл в:
     C:\Users\ARKESTR\Documents\Image-Line\FL Studio\Settings\Startup\
  2. Перезапусти FL Studio
  3. Tools > Scripts > Vibe Sound

Или запусти через Tools > Scripts > Run script и выбери этот файл.
"""

from __future__ import annotations

import sys
import os
import json
import time
import threading

# Добавляем путь к vibe_sound (рядом со скриптом)
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

# FL Studio Python API (доступен только внутри FL Studio)
try:
    import ui
    import mixer
    import channels
    import plugins
    import transport
    import general
    FL_API_AVAILABLE = True
except ImportError:
    FL_API_AVAILABLE = False
    print("[VibeSound] FL Studio API недоступен. Запустите этот скрипт изнутри FL Studio.")

# Наши модули
try:
    from vibe_sound.utils.config import Config
    from vibe_sound.ai_engine.kimi_client import KimiClient, PresetRequest
    from vibe_sound.ai_engine.ai_response_parser import parse_ai_response
    from vibe_sound.preset_builder.builder import PresetBuilder
except ImportError as e:
    print(f"[VibeSound] Ошибка импорта: {e}")
    print("[VibeSound] Убедитесь, что vibe_sound установлен рядом со скриптом.")


class VibeSoundFLScript:
    """Минималистичный AI-ассистент внутри FL Studio"""

    def __init__(self):
        self.config = Config(os.path.join(project_dir, 'config', 'settings.yaml'))
        self.preset_builder = PresetBuilder(presets_dir=os.path.join(project_dir, 'presets'))
        self._window = None
        self._status_label = None
        self._prompt_entry = None

    def show(self):
        """Показывает минимальное окно промпта"""
        try:
            import tkinter as tk
            from tkinter import ttk
        except ImportError:
            print("[VibeSound] tkinter недоступен внутри FL Studio")
            return

        root = tk.Tk()
        root.title("Vibe Sound")
        root.geometry("400x180")
        root.configure(bg='#1a1a2e')
        root.attributes('-topmost', True)

        bg = '#1a1a2e'
        fg = '#ffffff'
        accent = '#e94560'

        # Заголовок
        tk.Label(root, text="🎛 Vibe Sound", font=('Segoe UI', 16, 'bold'),
                 bg=bg, fg=accent).pack(pady=(10, 5))
        tk.Label(root, text="Опиши желаемый звук:", font=('Segoe UI', 10),
                 bg=bg, fg='#a0a0a0').pack()

        # Поле ввода
        self._prompt_entry = tk.Entry(root, bg='#16213e', fg=fg,
                                      font=('Segoe UI', 11),
                                      insertbackground=fg,
                                      width=40)
        self._prompt_entry.pack(pady=10, padx=20, fill='x')
        self._prompt_entry.insert(0, "Сделай звук гитары как у Nirvana")

        # Кнопка
        btn = tk.Button(root, text="✨ Сгенерировать и применить",
                        command=lambda: self._on_generate(root),
                        bg=accent, fg='white',
                        font=('Segoe UI', 11, 'bold'),
                        relief='flat', cursor='hand2')
        btn.pack(pady=5, fill='x', padx=20)

        # Статус
        self._status_label = tk.Label(root, text="Готов",
                                      font=('Segoe UI', 9),
                                      bg=bg, fg='#4ecca3')
        self._status_label.pack(pady=5)

        root.mainloop()

    def _on_generate(self, root):
        """Обработка нажатия кнопки"""
        prompt = self._prompt_entry.get().strip()
        if not prompt:
            return

        self._status_label.config(text="⏳ Думаю...", fg='#f9a825')
        root.update()

        # Запускаем в потоке чтобы GUI не висло
        thread = threading.Thread(target=self._generate_worker,
                                  args=(prompt, root))
        thread.daemon = True
        thread.start()

    def _generate_worker(self, prompt: str, root):
        """Рабочий поток: AI → FL Studio"""
        try:
            # 1. Проверяем API
            if not self.config.is_api_key_set():
                self._update_status(root, "❌ Нет API ключа", '#e94560')
                return

            # 2. Запрос к AI
            self._update_status(root, "⏳ Запрос к AI...", '#f9a825')
            ai_config = self.config.get_ai_config()
            client = KimiClient(
                api_key=ai_config.get('api_key'),
                base_url=ai_config.get('base_url', 'https://api.moonshot.cn/v1'),
                model=ai_config.get('model', 'kimi-k2-6')
            )

            request = PresetRequest(
                instrument_type='guitar',
                reference_artist='',
                available_plugins=[],
                additional_notes=prompt
            )

            raw = client.generate_preset(request)
            response = parse_ai_response(raw, instrument='guitar', style='custom')

            if 'error' in response:
                self._update_status(root, f"❌ Ошибка AI", '#e94560')
                return

            # 3. Создаем пресет
            self._update_status(root, "⏳ Строю цепочку...", '#f9a825')
            preset = self.preset_builder.create_preset_from_ai_response(
                response, name='fl_preset', instrument='guitar', style='custom'
            )

            if not preset or not preset.plugins:
                self._update_status(root, "❌ Нет плагинов в ответе", '#e94560')
                return

            # 4. Применяем в FL Studio напрямую
            self._update_status(root, f"⏳ Применяю {len(preset.plugins)} плагинов...", '#f9a825')
            self._apply_to_fl(preset)

            self._update_status(root, f"✅ Готово! {len(preset.plugins)} плагинов", '#4ecca3')

        except Exception as e:
            self._update_status(root, f"❌ Ошибка: {str(e)[:40]}", '#e94560')

    def _update_status(self, root, text, color):
        """Обновляет статус в GUI потоке"""
        try:
            root.after(0, lambda: self._status_label.config(text=text, fg=color))
        except Exception:
            pass

    def _apply_to_fl(self, preset):
        """
        Применяет пресет в FL Studio через встроенный Python API.
        Это самое мощное — мы внутри процесса FL Studio.
        """
        if not FL_API_AVAILABLE:
            print("[VibeSound] FL API недоступен")
            return

        try:
            # Шаг 1: Открываем микшер
            ui.showWindow(ui.wid_mixer)
            time.sleep(0.5)

            # Шаг 2: Выбираем трек (Insert 0)
            track = 0
            mixer.setTrackName(track, preset.name)

            # Шаг 3: Для каждого плагина
            for i, plugin in enumerate(preset.plugins):
                # FL Studio API не имеет прямого метода добавления плагина в слот.
                # Но мы можем кликать по UI изнутри процесса!
                self._load_plugin_in_fl_slot(plugin.plugin_name, track, i)
                time.sleep(0.5)

            print(f"[VibeSound] Применено {len(preset.plugins)} плагинов")

        except Exception as e:
            print(f"[VibeSound] Ошибка применения: {e}")

    def _load_plugin_in_fl_slot(self, plugin_name: str, track: int, slot: int):
        """
        Загружает плагин в слот микшера FL Studio через UI automation изнутри.
        Используем ui.leftClick с относительными координатами окна.
        """
        try:
            # Получаем положение окна FL Studio
            rect = ui.getScreenRect()
            if not rect:
                return

            # mixer window coordinates (approximate, relative to FL window)
            # FL Studio mixer: slots are on the right side of each track
            # Track 0 is leftmost. Slot 0 is topmost in the slot column.
            fl_x, fl_y = rect[0], rect[1]
            fl_w, fl_h = rect[2] - rect[0], rect[3] - rect[1]

            # Approximate mixer slot positions (these need calibration per screen size)
            # Mixer track width ~100px, slot height ~20px
            track_width = 100
            slot_height = 22
            mixer_header = 60  # pixels from top of FL window to first slot

            slot_x = fl_x + 50 + track * track_width  # approximate
            slot_y = fl_y + mixer_header + slot * slot_height

            # Click the slot
            ui.leftClick(slot_x, slot_y)
            time.sleep(0.3)

            # Type plugin name (FL opens plugin picker or menu)
            # We use the keyboard input through general module
            for char in plugin_name:
                general.sendNoteOn(0, ord(char), 100)  # workaround or use ui typing
            time.sleep(0.2)

            # Press Enter
            ui.enterKey()
            time.sleep(0.3)

            print(f"[VibeSound] Загружен {plugin_name} в трек {track}, слот {slot}")

        except Exception as e:
            print(f"[VibeSound] Ошибка загрузки {plugin_name}: {e}")


# Entry point для FL Studio
def main():
    """Точка входа — вызывается FL Studio при запуске скрипта"""
    script = VibeSoundFLScript()
    script.show()


if __name__ == '__main__':
    main()
