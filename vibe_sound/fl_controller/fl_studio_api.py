"""
FL Studio Controller Module
Управление интерфейсом FL Studio через автоматизацию

Адаптация подходов windows-qa-engineer (UFO skill):
  - Добавлен UIA backend (accessibility tree) как основной
  - Legacy pyautogui/win32 оставлен как fallback
  - Polling assertions вместо time.sleep
  - Control tree inspection вместо координат
  - QA report generation
"""

from __future__ import annotations

import time
import subprocess
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class PluginParameter:
    """Параметр плагина"""
    name: str
    value: float  # 0.0 - 1.0
    plugin_name: str
    slot_index: int


class FLStudioController:
    """
    Контроллер для управления FL Studio.

    Поддерживает два backend-а:
      1. "uia" (default) — Windows UI Automation через accessibility tree.
         Надежный, не зависит от координат. Адаптация паттернов UFO skill.
      2. "legacy" — pyautogui + win32 (fallback для старых версий FL).
    """

    def __init__(self, executable_path: str, midi_port: int = 0, backend: str = "uia"):
        self.executable_path = executable_path
        self.midi_port = midi_port
        self.backend = backend
        self.is_running = False

        # UIA automation engine (lazy init)
        self._uia_automation = None

    def _get_uia(self):
        """Lazy-инициализация UIA automation"""
        if self._uia_automation is None:
            try:
                from vibe_sound.automation.fl_studio_automation import FLStudioAutomation
                self._uia_automation = FLStudioAutomation(self.executable_path)
            except ImportError as e:
                print(f"[FLStudioController] UIA недоступен ({e}), fallback на legacy")
                self.backend = "legacy"
        return self._uia_automation

    def launch(self) -> bool:
        """Запускает FL Studio"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia:
                success = uia.launch()
                if success:
                    # Ждем появления окна (polling вместо sleep!)
                    connected = uia.connect(timeout_s=15)
                    self.is_running = connected
                    return connected
                return False

        # Legacy fallback
        try:
            subprocess.Popen([self.executable_path])
            time.sleep(5)
            self.is_running = True
            return True
        except Exception as e:
            print(f"Ошибка запуска FL Studio: {e}")
            return False

    def is_fl_running(self) -> bool:
        """Проверяет, запущен ли FL Studio"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia:
                # Discovery через accessibility tree
                from vibe_sound.automation.qa_helpers import assert_window_exists
                from vibe_sound.automation.windows_automation import ControlInspector
                inspector = ControlInspector()
                result = assert_window_exists(inspector, "FL Studio", timeout_s=3)
                return result["ok"]

        # Legacy fallback
        try:
            import psutil
            for proc in psutil.process_iter(['name']):
                if 'FL' in proc.info['name']:
                    return True
            return False
        except ImportError:
            return self._check_window_exists()

    def _check_window_exists(self) -> bool:
        """Проверяет наличие окна FL Studio (legacy win32gui)"""
        try:
            import win32gui
            def callback(hwnd, extra):
                if win32gui.IsWindowVisible(hwnd):
                    text = win32gui.GetWindowText(hwnd)
                    if 'FL Studio' in text:
                        extra.append(hwnd)
            windows = []
            win32gui.EnumWindows(callback, windows)
            return len(windows) > 0
        except:
            return False

    def connect(self) -> bool:
        """Подключается к запущенному FL Studio (UIA preferred)"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia:
                success = uia.connect(timeout_s=10)
                self.is_running = success
                return success
        return self.is_fl_running()

    def apply_preset(self, track_index: int, preset_data: Dict) -> bool:
        """Применяет предустановку к треку"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia and uia.is_connected():
                return self._apply_preset_uia(uia, track_index, preset_data)

        return self._apply_preset_legacy(track_index, preset_data)

    def _apply_preset_uia(self, uia, track_index: int, preset_data: Dict) -> bool:
        """Применение пресета через accessibility tree (координат-фри)"""
        chain = preset_data.get('chain', [])
        settings = preset_data.get('settings', {})

        # Screenshot baseline
        uia.screenshot(label="preset_start")

        # Открываем микшер (если еще не открыт)
        if not uia.open_mixer(timeout_s=5):
            print("[FLStudioController] Не удалось открыть микшер")
            return False

        # Выбираем трек
        if not uia.select_track(str(track_index)):
            print(f"[FLStudioController] Не удалось выбрать трек {track_index}")

        for i, plugin_info in enumerate(chain):
            plugin_name = plugin_info.get('name', plugin_info.get('plugin_name', 'Unknown'))
            loaded = uia.load_plugin_in_slot(plugin_name, slot_index=i)
            if not loaded:
                print(f"[FLStudioController] Не удалось загрузить {plugin_name} в слот {i}")
                continue

            # Настраиваем параметры (если UI позволяет)
            params = settings.get(plugin_name, {})
            for param_name, value in params.items():
                # Пытаемся найти контрол параметра в окне плагина
                # и установить через accessibility (range value / edit)
                self._configure_plugin_uia(uia, plugin_name, param_name, value)

        # Screenshot after
        uia.screenshot(label="preset_applied")
        return True

    def _configure_plugin_uia(self, uia, plugin_name: str, param_name: str, value: float):
        """Настраивает параметр плагина через UIA контрол"""
        try:
            controls = uia.refresh_controls()
            for ctrl in controls:
                text = ctrl.get("control_text", "").lower()
                if param_name.lower() in text:
                    # Кликаем по контролу параметра
                    from vibe_sound.automation.windows_automation import ActionExecutor
                    executor = ActionExecutor(uia.inspector)
                    executor.click_input(
                        name=ctrl.get("control_text"),
                        automation_id=ctrl.get("automation_id")
                    )
                    # Если edit — вводим значение
                    if "edit" in ctrl.get("control_type", "").lower():
                        executor.set_edit_text(
                            text=str(value),
                            automation_id=ctrl.get("automation_id")
                        )
                    break
        except Exception as e:
            print(f"[FLStudioController] Ошибка настройки {param_name}: {e}")

    def _apply_preset_legacy(self, track_index: int, preset_data: Dict) -> bool:
        """Legacy применение пресета (для совместимости)"""
        try:
            chain = preset_data.get('chain', [])
            settings = preset_data.get('settings', {})

            for i, plugin_info in enumerate(chain):
                self._load_plugin(track_index, i, plugin_info['name'])
                time.sleep(0.5)
                self._configure_plugin(track_index, i, settings.get(plugin_info['name'], {}))

            return True
        except Exception as e:
            print(f"Ошибка применения пресета: {e}")
            return False

    def _load_plugin(self, track_index: int, slot_index: int, plugin_name: str):
        """Загружает плагин в слот микшера (legacy stub)"""
        print(f"[FL] Загрузка плагина {plugin_name} в трек {track_index}, слот {slot_index}")

    def _configure_plugin(self, track_index: int, slot_index: int, parameters: Dict):
        """Настраивает параметры плагина (legacy)"""
        for param_name, value in parameters.items():
            self._set_parameter(track_index, slot_index, param_name, value)

    def _set_parameter(self, track_index: int, slot_index: int, param_name: str, value: float):
        """Устанавливает значение параметра (legacy)"""
        print(f"[FL] Трек {track_index}, слот {slot_index}: {param_name} = {value}")

    def set_volume(self, track_index: int, volume_db: float):
        """Устанавливает громкость трека"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia and uia.is_connected():
                return uia.set_track_volume_db(track_index, volume_db)

        # Legacy
        value = self._db_to_linear(volume_db)
        print(f"[FL] Громкость трека {track_index}: {volume_db} dB")

    def set_pan(self, track_index: int, pan: float):
        """Устанавливает панораму трека (-1.0 to 1.0)"""
        print(f"[FL] Панорама трека {track_index}: {pan}")

    def add_automation(self, track_index: int, parameter: str, points: List[Tuple[float, float]]):
        """Добавляет автоматизацию параметра"""
        print(f"[FL] Автоматизация {parameter} для трека {track_index}: {len(points)} точек")

    def _db_to_linear(self, db: float) -> float:
        """Конвертирует децибелы в линейное значение"""
        if db <= -60:
            return 0.0
        return 10 ** (db / 20)

    def export_project(self, filepath: str):
        """Экспортирует проект"""
        print(f"[FL] Экспорт проекта: {filepath}")

    def play(self) -> bool:
        """Play (UIA или legacy)"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia and uia.is_connected():
                return uia.press_play()
        # Legacy через pyautogui можно добавить при необходимости
        print("[FL] Play")
        return True

    def stop(self) -> bool:
        """Stop"""
        if self.backend == "uia":
            uia = self._get_uia()
            if uia and uia.is_connected():
                return uia.press_stop()
        print("[FL] Stop")
        return True

    def get_qa_report(self) -> Dict:
        """Возвращает QA-отчет (адаптация test-case.md)"""
        if self.backend == "uia" and self._uia_automation:
            return self._uia_automation.get_qa_report(
                verdict="PASS" if self.is_running else "FAIL",
                notes=f"Backend: {self.backend}"
            )
        return {
            "app": "FL Studio",
            "verdict": "UNKNOWN",
            "backend": self.backend,
            "connected": self.is_running,
        }


class FLStudioAPIMock:
    """Мок для тестирования без запущенного FL Studio"""

    def __init__(self):
        self.plugins = {}
        self.parameters = {}

    def apply_preset(self, track_index: int, preset_data: Dict) -> bool:
        """Имитирует применение пресета"""
        print(f"[MOCK] Применение пресета к треку {track_index}")
        print(f"[MOCK] Цепочка: {preset_data.get('chain', [])}")
        return True

    def set_volume(self, track_index: int, volume_db: float):
        print(f"[MOCK] Громкость трека {track_index}: {volume_db} dB")

    def set_pan(self, track_index: int, pan: float):
        print(f"[MOCK] Панорама трека {track_index}: {pan}")
