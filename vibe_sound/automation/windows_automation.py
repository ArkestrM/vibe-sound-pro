"""
windows_automation.py

Адаптация паттернов windows-qa-engineer для Vibe Sound Production.
Реализует:
  - ControlInspector — обнаружение окон и сбора дерева контролов (UIA backend)
  - ActionExecutor — взаимодействие с контролами по id/name/type
  - WindowSelector — выбор целевого окна SUT
  - Photographer — скриншоты для отчетов

Вместо UFO используем pywinauto (стандартная библиотека Windows UI automation),
что дает тот же функционал UIA/Win32 без тяжелых зависимостей.
"""

from __future__ import annotations

import time
import base64
from io import BytesIO
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass

from pywinauto import Desktop, ElementNotFoundError
from pywinauto.timings import TimeoutError as PWATimeoutError
from pywinauto.controls.uiawrapper import UIAWrapper


@dataclass
class ControlInfo:
    """Информация о UI-контроле (аналог field_list из UFO skill)"""
    control_id: str
    name: str
    control_type: str
    automation_id: str
    rect: Dict[str, int]
    label: Optional[str] = None
    control_text: Optional[str] = None
    enabled: bool = True


class ControlInspector:
    """
    Инспектор контролов — аналог UFO UICollector.
    Обнаруживает окна и собирает accessibility tree.
    """

    def __init__(self, backend: str = "uia"):
        self.backend = backend
        self.desktop = Desktop(backend=backend)
        self._selected_window: Optional[UIAWrapper] = None
        self._controls_cache: List[Dict[str, Any]] = []

    def refresh_and_list_windows(self, remove_empty: bool = True) -> List[Dict[str, Any]]:
        """
        QA step 1: Discover windows.
        Аналог qa_refresh_and_list_windows() из skill.
        """
        windows = []
        for win in self.desktop.windows():
            try:
                title = win.window_text()
                rect = win.rectangle()
                if remove_empty and not title:
                    continue
                windows.append({
                    "title": title,
                    "class_name": win.class_name(),
                    "pid": win.process_id(),
                    "rect": {
                        "left": rect.left,
                        "top": rect.top,
                        "right": rect.right,
                        "bottom": rect.bottom,
                    },
                    "handle": win.handle,
                })
            except Exception:
                continue
        return windows

    def select_application_window(self, title: Optional[str] = None,
                                   class_name: Optional[str] = None,
                                   pid: Optional[int] = None) -> bool:
        """
        QA step 2: Select SUT.
        Аналог select_application_window(id, name) из skill.
        """
        try:
            if title:
                self._selected_window = self.desktop.window(title=title, found_index=0)
            elif class_name:
                self._selected_window = self.desktop.window(class_name=class_name, found_index=0)
            elif pid:
                self._selected_window = self.desktop.window(process=pid, found_index=0)
            else:
                return False

            # Дожидаемся, что окно доступно
            self._selected_window.wait('visible', timeout=5)
            return True
        except (ElementNotFoundError, PWATimeoutError) as e:
            print(f"[ControlInspector] Окно не найдено: {e}")
            return False

    def get_app_window_controls_info(self,
                                       field_list: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        QA step 4: Collect controls.
        Аналог get_app_window_controls_info(field_list=[...]) из skill.
        """
        if not self._selected_window:
            return []

        if field_list is None:
            field_list = ["label", "control_text", "control_type", "automation_id", "control_rect"]

        controls = []
        try:
            # Собираем все descendants (дочерние контролы)
            all_controls = self._selected_window.descendants()
            for ctrl in all_controls:
                try:
                    info = self._extract_control_info(ctrl, field_list)
                    if info:
                        controls.append(info)
                except Exception:
                    continue
        except Exception as e:
            print(f"[ControlInspector] Ошибка сбора контролов: {e}")

        self._controls_cache = controls
        return controls

    def _extract_control_info(self, ctrl: UIAWrapper,
                               field_list: List[str]) -> Optional[Dict[str, Any]]:
        """Извлекает поля из контрола согласно field_list"""
        info = {}
        try:
            if "label" in field_list:
                info["label"] = getattr(ctrl, "friendly_class_name", "")
            if "control_text" in field_list:
                info["control_text"] = ctrl.window_text()
            if "control_type" in field_list:
                info["control_type"] = getattr(ctrl, "element_info", {}).control_type if hasattr(ctrl, "element_info") else ""
            if "automation_id" in field_list:
                info["automation_id"] = getattr(ctrl.element_info, "automation_id", "") if hasattr(ctrl, "element_info") else ""
            if "control_rect" in field_list:
                rect = ctrl.rectangle()
                info["control_rect"] = {
                    "left": rect.left,
                    "top": rect.top,
                    "right": rect.right,
                    "bottom": rect.bottom,
                }
            if "control_id" in field_list:
                info["control_id"] = getattr(ctrl.element_info, "control_id", "") if hasattr(ctrl, "element_info") else ""
            if "enabled" in field_list:
                info["enabled"] = ctrl.is_enabled()
        except Exception:
            return None
        return info if info else None

    def refresh_controls(self, field_list: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        QA helper: пересобрать дерево контролов.
        Аналог qa_refresh_controls() из skill.
        """
        return self.get_app_window_controls_info(field_list=field_list)

    def capture_window_screenshot(self) -> Optional[str]:
        """
        QA step 3: Screenshot baseline.
        Возвращает base64 PNG скриншота выбранного окна.
        """
        if not self._selected_window:
            return None
        try:
            from PIL import Image
            # pywinauto wrapper имеет метод capture_as_image()
            img = self._selected_window.capture_as_image()
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            return base64.b64encode(buffer.getvalue()).decode('utf-8')
        except Exception as e:
            print(f"[ControlInspector] Ошибка скриншота: {e}")
            return None

    def get_selected_window(self) -> Optional[UIAWrapper]:
        return self._selected_window


class ActionExecutor:
    """
    Исполнитель действий — аналог UFO AppUIExecutor.
    Взаимодействует с контролами по name/automation_id/type.
    Никаких координат — только accessibility tree.
    """

    def __init__(self, inspector: ControlInspector):
        self.inspector = inspector

    def _find_control(self, name: Optional[str] = None,
                      automation_id: Optional[str] = None,
                      control_type: Optional[str] = None,
                      title: Optional[str] = None) -> Optional[UIAWrapper]:
        """Находит контрол в выбранном окне по anchor-ам (name, automation_id, type)"""
        window = self.inspector.get_selected_window()
        if not window:
            return None

        try:
            kwargs = {}
            if title:
                kwargs["title"] = title
            if automation_id:
                kwargs["auto_id"] = automation_id
            if control_type:
                kwargs["control_type"] = control_type
            # pywinauto позволяет искать по нескольким критериям
            ctrl = window.child_window(**kwargs)
            ctrl.wait('visible', timeout=2)
            return ctrl.wrapper_object()
        except Exception:
            # Fallback: ищем по тексту (name) если automation_id не сработал
            if name and not automation_id:
                try:
                    for child in window.descendants():
                        if child.window_text() == name or name in child.window_text():
                            return child
                except Exception:
                    pass
            return None

    def click_input(self, name: Optional[str] = None,
                    automation_id: Optional[str] = None,
                    control_type: Optional[str] = None) -> bool:
        """
        Клик по контролу по id/name/type.
        Аналог click_input(id, name) из skill.
        """
        ctrl = self._find_control(name=name, automation_id=automation_id,
                                   control_type=control_type)
        if not ctrl:
            print(f"[ActionExecutor] Контрол не найден: name={name}, id={automation_id}")
            return False
        try:
            ctrl.click_input()
            return True
        except Exception as e:
            print(f"[ActionExecutor] Ошибка клика: {e}")
            return False

    def set_edit_text(self, text: str,
                      name: Optional[str] = None,
                      automation_id: Optional[str] = None,
                      control_type: Optional[str] = None) -> bool:
        """
        Ввод текста в edit-контрол.
        Аналог set_edit_text(id, name, text) из skill.
        """
        ctrl = self._find_control(name=name, automation_id=automation_id,
                                   control_type=control_type or "Edit")
        if not ctrl:
            return False
        try:
            # Очищаем и вводим
            ctrl.type_keys("^a", with_spaces=True)  # Ctrl+A — select all
            ctrl.type_keys(text, with_spaces=True)
            return True
        except Exception as e:
            print(f"[ActionExecutor] Ошибка ввода текста: {e}")
            return False

    def keyboard_input(self, keys: str,
                       name: Optional[str] = None,
                       automation_id: Optional[str] = None) -> bool:
        """
        Отправка hotkeys / keystrokes.
        Аналог keyboard_input(id, name, keys) из skill.
        """
        window = self.inspector.get_selected_window()
        if not window:
            return False
        try:
            # Если указан конкретный контрол — фокусируемся
            if name or automation_id:
                ctrl = self._find_control(name=name, automation_id=automation_id)
                if ctrl:
                    ctrl.set_focus()
            window.type_keys(keys, with_spaces=True)
            return True
        except Exception as e:
            print(f"[ActionExecutor] Ошибка клавиатурного ввода: {e}")
            return False

    def texts(self, name: Optional[str] = None,
              automation_id: Optional[str] = None,
              control_type: Optional[str] = None) -> str:
        """
        Чтение текста контрола.
        Аналог texts(id, name) из skill.
        """
        ctrl = self._find_control(name=name, automation_id=automation_id,
                                   control_type=control_type)
        if not ctrl:
            return ""
        try:
            return ctrl.window_text() or ""
        except Exception:
            return ""


class WindowSelector:
    """
    Удобный селектор окна с retries.
    Аналог HostUIExecutor из UFO skill.
    """

    def __init__(self, inspector: ControlInspector):
        self.inspector = inspector

    def find_window_by_title(self, title_hint: str,
                               timeout_s: float = 10.0,
                               poll_s: float = 0.5) -> Optional[Dict[str, Any]]:
        """
        Поиск окна по части заголовка с polling.
        """
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            windows = self.inspector.refresh_and_list_windows()
            for win in windows:
                if title_hint.lower() in win.get("title", "").lower():
                    return win
            time.sleep(poll_s)
        return None

    def select_window_by_title(self, title_hint: str,
                                timeout_s: float = 10.0) -> bool:
        """Найти и выбрать окно по части заголовка"""
        win_info = self.find_window_by_title(title_hint, timeout_s)
        if win_info:
            return self.inspector.select_application_window(title=win_info["title"])
        return False


class Photographer:
    """
    Скриншоты для QA-отчетов.
    Аналог PhotographerFacade из UFO.
    """

    def __init__(self, inspector: ControlInspector):
        self.inspector = inspector

    def capture(self) -> Optional[str]:
        return self.inspector.capture_window_screenshot()

    def save_to_file(self, filepath: str) -> bool:
        """Сохраняет скриншот в файл PNG"""
        b64 = self.capture()
        if not b64:
            return False
        try:
            import base64
            with open(filepath, "wb") as f:
                f.write(base64.b64decode(b64))
            return True
        except Exception as e:
            print(f"[Photographer] Ошибка сохранения: {e}")
            return False
