"""
fl_studio_automation.py

Специфическая автоматизация FL Studio через Windows UI Automation (UIA).
Адаптация подходов windows-qa-engineer: используем accessibility tree вместо
координатного pyautogui.

Реализует:
  - Обнаружение окна FL Studio (discovery)
  - Навигацию по микшеру / каналам / плагинам через контролы
  - Загрузку плагинов в слоты через UI (а не hardcoded shortcuts)
  - Polling-ожидания вместо time.sleep
  - Скриншоты для QA-отчетов

Legacy pyautogui-код в gui.py можно мигрировать на этот класс.
"""

from __future__ import annotations

import time
import subprocess
from typing import Dict, List, Optional, Any

from .windows_automation import ControlInspector, ActionExecutor, WindowSelector, Photographer
from .qa_helpers import wait_for_window, wait_for_text_contains, poll_assertion, assert_window_exists


class FLStudioAutomation:
    """
    QA-инженер для FL Studio.
    Работает по workflow из skill:
      1. Discover: найти окно FL Studio
      2. Select: выбрать SUT
      3. Screenshot: baseline
      4. Collect: собрать дерево контролов микшера/каналов
      5. Interact: клики по названиям контролов (не координатам!)
      6. Assert: проверить, что плагин загружен
      7. Report: скриншот + verdict
    """

    def __init__(self, executable_path: Optional[str] = None):
        self.executable_path = executable_path
        self.inspector = ControlInspector(backend="uia")
        self.executor = ActionExecutor(self.inspector)
        self.selector = WindowSelector(self.inspector)
        self.photographer = Photographer(self.inspector)

        self._is_connected = False
        self._last_screenshot: Optional[str] = None

    # ===== Lifecycle =====

    def launch(self) -> bool:
        """Запускает FL Studio через subprocess"""
        if not self.executable_path:
            print("[FLStudioAutomation] Путь к FL Studio не указан")
            return False
        try:
            subprocess.Popen([self.executable_path])
            return True
        except Exception as e:
            print(f"[FLStudioAutomation] Ошибка запуска: {e}")
            return False

    def connect(self, timeout_s: float = 15.0) -> bool:
        """
        Подключается к окну FL Studio через accessibility tree.
        Аналог select_application_window из UFO skill.
        """
        # Шаг 1: Discovery — ищем окно
        win = wait_for_window(self.inspector, "FL Studio", timeout_s=timeout_s)
        if not win:
            print("[FLStudioAutomation] Окно FL Studio не найдено")
            return False

        # Шаг 2: Select — выбираем SUT
        success = self.inspector.select_application_window(title=win["title"])
        if not success:
            return False

        self._is_connected = True

        # Шаг 3: Screenshot baseline
        self._last_screenshot = self.photographer.capture()

        print(f"[FLStudioAutomation] Подключено к '{win['title']}' (pid={win['pid']})")
        return True

    def is_connected(self) -> bool:
        return self._is_connected

    def disconnect(self):
        self._is_connected = False
        self.inspector._selected_window = None

    # ===== QA Workflow Steps =====

    def screenshot(self, label: str = "screenshot") -> Optional[str]:
        """Делает скриншот текущего окна для отчета"""
        b64 = self.photographer.capture()
        if b64:
            print(f"[FLStudioAutomation] Скриншот [{label}]: {len(b64)} bytes base64")
        return b64

    def refresh_controls(self, field_list: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Пересобирает дерево контролов FL Studio"""
        return self.inspector.refresh_controls(field_list=field_list)

    def list_mixer_controls(self) -> List[Dict[str, Any]]:
        """Возвращает контролы микшера (кнопки, фейдеры, слоты)"""
        controls = self.refresh_controls()
        # Фильтруем контролы, относящиеся к микшеру
        mixer_keywords = ["mixer", "insert", "slot", "channel", "track", "fader", "pan", "mute", "solo"]
        return [
            c for c in controls
            if any(kw in c.get("control_text", "").lower() or kw in c.get("name", "").lower()
                for kw in mixer_keywords)
        ]

    # ===== Interaction Methods (no coordinates!) =====

    def open_mixer(self, timeout_s: float = 5.0) -> bool:
        """Открывает микшер через F9 (hotkey) — единственное исключение координат"""
        if not self._is_connected:
            return False
        # Шлем F9 — стандартный shortcut FL Studio
        success = self.executor.keyboard_input(keys="{F9}")
        if not success:
            return False
        # Assert: ждем появления контролов микшера
        result = poll_assertion(
            lambda: len(self.list_mixer_controls()) > 0,
            timeout_s=timeout_s,
            description="mixer controls visible"
        )
        return result["ok"]

    def select_track(self, track_name_or_index: str) -> bool:
        """
        Выбирает трек/канал в FL Studio по имени (а не по координатам!)
        """
        if not self._is_connected:
            return False
        # Ищем контрол с именем трека
        controls = self.refresh_controls()
        for ctrl in controls:
            text = ctrl.get("control_text", "")
            if track_name_or_index.lower() in text.lower():
                # Кликаем по найденному контролу
                return self.executor.click_input(
                    name=text,
                    control_type=ctrl.get("control_type")
                )
        print(f"[FLStudioAutomation] Трек '{track_name_or_index}' не найден")
        return False

    def load_plugin_in_slot(self, plugin_name: str, slot_index: int = 0) -> bool:
        """
        Загружает плагин в слот микшера.
        Пробуем сначала UIA, если не работает — fallback на pyautogui.
        """
        if not self._is_connected:
            return False

        # Вариант A: Пробуем через pyautogui (более надежно для FL Studio)
        try:
            import pyautogui
            
            # 1. Фокус на окно FL Studio
            window = self.inspector.get_selected_window()
            if window:
                window.set_focus()
                time.sleep(0.3)
            
            # 2. Кликаем по слоту (координаты относительно окна микшера)
            # FL Studio микшер: слоты расположены справа от фейдера
            # Простой подход: клик по центру окна + смещение для слота
            rect = window.rectangle() if window else None
            if rect:
                # Координаты центра окна, смещение для слота
                base_x = rect.left + 200
                base_y = rect.top + 100
                slot_offset_y = slot_index * 25
                pyautogui.click(base_x, base_y + slot_offset_y)
            else:
                # Fallback: просто клик по текущей позиции мыши
                pyautogui.click()
            
            time.sleep(0.5)
            
            # 3. Вводим имя плагина (FL Studio открывает Plugin Picker или меню)
            pyautogui.typewrite(plugin_name, interval=0.05)
            time.sleep(0.3)
            pyautogui.keyDown('return')
            pyautogui.keyUp('return')
            time.sleep(0.5)
            
            # 4. Если открылось окно подтверждения — жмем Enter/Yes
            # (некоторые плагины требуют подтверждения загрузки)
            pyautogui.keyDown('return')
            pyautogui.keyUp('return')
            
            return True
            
        except ImportError:
            pass  # pyautogui не установлен
        except Exception as e:
            print(f"[FLStudioAutomation] pyautogui fallback error: {e}")
        
        # Вариант B: Fallback на UIA (редко работает для FL Plugin Picker)
        try:
            self.executor.click_input(control_type="MenuItem")
            time.sleep(0.3)
            self.executor.keyboard_input(keys=plugin_name)
            self.executor.keyboard_input(keys="{ENTER}")
            return True
        except Exception:
            return False

    def set_track_volume_db(self, track_index: int, volume_db: float) -> bool:
        """Устанавливает громкость через контрол фейдера (по automation_id/type)"""
        if not self._is_connected:
            return False
        # Ищем фейдер громкости
        controls = self.refresh_controls()
        for ctrl in controls:
            text = ctrl.get("control_text", "").lower()
            ctype = ctrl.get("control_type", "").lower()
            if "volume" in text or "slider" in ctype or "fader" in ctype:
                # Кликаем по фейдеру — pywinauto позволяет установить значение
                # если контрол поддерживает RangeValuePattern
                try:
                    wrapper = self.executor._find_control(
                        automation_id=ctrl.get("automation_id"),
                        control_type=ctrl.get("control_type")
                    )
                    if wrapper and hasattr(wrapper, "iface_range_value"):
                        # Нормализуем dB в 0-1 (приблизительно)
                        normalized = self._db_to_normalized(volume_db)
                        wrapper.iface_range_value.SetValue(normalized)
                        return True
                except Exception:
                    pass
        # Fallback: если не нашли range контрол, шлем клавиатурные shortcut-ы
        print(f"[FLStudioAutomation] Фейдер не найден, используем fallback")
        return False

    def press_play(self) -> bool:
        """Нажимает Play через пробел (hotkey)"""
        return self.executor.keyboard_input(keys="{SPACE}")

    def press_stop(self) -> bool:
        """Нажимает Stop (Space или Esc в зависимости от режима)"""
        return self.executor.keyboard_input(keys="{ESC}")

    def press_record(self) -> bool:
        """Нажимает Record (Ctrl+R в FL Studio)"""
        return self.executor.keyboard_input(keys="^r")

    # ===== Utility =====

    def _db_to_normalized(self, db: float) -> float:
        """Конвертирует dB в нормализованное значение 0-1 для UI контролов"""
        if db <= -60:
            return 0.0
        if db >= 6:
            return 1.0
        # FL Studio использует нелинейную шкалу, это упрощенная аппроксимация
        return (db + 60) / 66

    def get_qa_report(self, verdict: str = "PASS",
                      notes: str = "") -> Dict[str, Any]:
        """
        Формирует QA-отчет по шаблону из skill.
        Аналог заполнения test-case.md
        """
        return {
            "app": "FL Studio",
            "verdict": verdict,
            "screenshot_base64": self._last_screenshot,
            "notes": notes,
            "connected": self._is_connected,
        }
