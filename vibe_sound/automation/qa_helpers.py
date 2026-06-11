"""
qa_helpers.py

QA helper tools — адаптация подходов windows-qa-engineer skill.
Реализует:
  - qa_wait_for_text_contains() — polling assertion с таймаутом
  - qa_refresh_controls() — пересборка дерева контролов
  - wait_for_window() — ожидание появления окна
  - poll_assertion() — универсальный polling для любого условия

Заменяет arbitrary time.sleep на надежные wait-стратегии.
"""

from __future__ import annotations

import time
from typing import Optional, Callable, Dict, Any, List

from .windows_automation import ControlInspector, ActionExecutor


def wait_for_window(inspector: ControlInspector,
                    title_hint: str,
                    timeout_s: float = 10.0,
                    poll_s: float = 0.5) -> Optional[Dict[str, Any]]:
    """
    Ожидание появления окна с частью заголовка.
    Аналог ожидания в UFO QA workflow.
    """
    deadline = time.time() + max(0.1, timeout_s)
    while time.time() < deadline:
        windows = inspector.refresh_and_list_windows()
        for win in windows:
            if title_hint.lower() in win.get("title", "").lower():
                return win
        time.sleep(max(0.05, poll_s))
    return None


def wait_for_text_contains(executor: ActionExecutor,
                           expected_substring: str,
                           name: Optional[str] = None,
                           automation_id: Optional[str] = None,
                           control_type: Optional[str] = None,
                           timeout_s: float = 10.0,
                           poll_s: float = 0.5) -> Dict[str, Any]:
    """
    Polling assertion: ждем, пока текст контрола содержит expected_substring.
    Прямая адаптация qa_wait_for_text_contains() из windows-qa-engineer skill.

    Returns:
        {"ok": bool, "text": str, "matched": str, "timeout_s": float}
    """
    deadline = time.time() + max(0.1, timeout_s)
    last_text: Optional[str] = None

    while time.time() < deadline:
        last_text = executor.texts(name=name, automation_id=automation_id,
                                      control_type=control_type)
        if expected_substring in (last_text or ""):
            return {
                "ok": True,
                "text": last_text,
                "matched": expected_substring,
            }
        time.sleep(max(0.05, poll_s))

    return {
        "ok": False,
        "text": last_text,
        "matched": expected_substring,
        "timeout_s": timeout_s,
    }


def poll_assertion(condition_fn: Callable[[], bool],
                   timeout_s: float = 10.0,
                   poll_s: float = 0.5,
                   description: str = "assertion") -> Dict[str, Any]:
    """
    Универсальный polling для любого условия.
    Аналог wait-стратегий из UFO QA workflow.

    Args:
        condition_fn: функция без аргументов, возвращающая bool
        timeout_s: максимальное время ожидания
        poll_s: интервал между проверками
        description: описание условия для отчета

    Returns:
        {"ok": bool, "description": str, "duration_s": float}
    """
    start = time.time()
    deadline = start + max(0.1, timeout_s)

    while time.time() < deadline:
        try:
            if condition_fn():
                return {
                    "ok": True,
                    "description": description,
                    "duration_s": round(time.time() - start, 2),
                }
        except Exception:
            pass
        time.sleep(max(0.05, poll_s))

    return {
        "ok": False,
        "description": description,
        "duration_s": round(time.time() - start, 2),
        "timeout_s": timeout_s,
    }


def qa_refresh_controls(inspector: ControlInspector,
                        field_list: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """
    Пересобрать дерево контролов для выбранного окна.
    Аналог qa_refresh_controls() из skill.
    """
    return inspector.refresh_controls(field_list=field_list)


def assert_window_exists(inspector: ControlInspector,
                         title_hint: str,
                         timeout_s: float = 5.0) -> Dict[str, Any]:
    """
    Assert: окно с заголовком должно существовать.
    """
    result = wait_for_window(inspector, title_hint, timeout_s)
    if result:
        return {"ok": True, "window": result}
    return {"ok": False, "error": f"Окно '{title_hint}' не найдено за {timeout_s}s"}


def assert_control_exists(inspector: ControlInspector,
                          executor: ActionExecutor,
                          name: Optional[str] = None,
                          automation_id: Optional[str] = None,
                          control_type: Optional[str] = None,
                          timeout_s: float = 5.0) -> Dict[str, Any]:
    """
    Assert: контрол должен быть найден в дереве.
    """
    start = time.time()
    deadline = start + timeout_s

    while time.time() < deadline:
        # Пересобираем дерево
        controls = inspector.refresh_controls()
        for ctrl in controls:
            match = True
            if name and name not in ctrl.get("control_text", ""):
                match = False
            if automation_id and ctrl.get("automation_id") != automation_id:
                match = False
            if control_type and control_type.lower() not in ctrl.get("control_type", "").lower():
                match = False
            if match:
                return {"ok": True, "control": ctrl, "duration_s": round(time.time() - start, 2)}
        time.sleep(0.5)

    return {"ok": False, "error": f"Контрол не найден за {timeout_s}s"}
