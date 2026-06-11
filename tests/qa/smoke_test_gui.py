"""
smoke_test_gui.py

Smoke-тест GUI Vibe Sound Production через Windows UI Automation.
Адаптация workflow windows-qa-engineer skill:
  1. Discover windows
  2. Select SUT
  3. Screenshot baseline
  4. Collect controls
  5. Interact by id/name
  6. Assert (polling)
  7. Report PASS/FAIL

Запуск:
    python tests/qa/smoke_test_gui.py

Требования:
    - pywinauto установлен (pip install pywinauto)
    - Приложение запущено (python gui.py)
"""

from __future__ import annotations

import sys
import os

# Добавляем корень проекта в путь
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from vibe_sound.automation.windows_automation import ControlInspector, ActionExecutor, WindowSelector, Photographer
from vibe_sound.automation.qa_helpers import (
    wait_for_window,
    wait_for_text_contains,
    assert_control_exists,
    assert_window_exists,
    poll_assertion,
)


def test_discovery():
    """Step 1: Discover windows"""
    inspector = ControlInspector(backend="uia")
    windows = inspector.refresh_and_list_windows(remove_empty=True)
    print(f"[TEST] Найдено окон: {len(windows)}")
    for w in windows[:10]:
        print(f"  - {w['title']} (pid={w['pid']}, class={w['class_name']})")
    return windows


def test_select_sut(windows):
    """Step 2: Select SUT (Vibe Sound Production)"""
    inspector = ControlInspector(backend="uia")
    selector = WindowSelector(inspector)

    win = selector.find_window_by_title("Vibe Sound", timeout_s=5)
    if not win:
        print("[FAIL] Окно Vibe Sound Production не найдено. Запустите gui.py")
        return None, None

    success = inspector.select_application_window(title=win["title"])
    if not success:
        print("[FAIL] Не удалось выбрать окно")
        return None, None

    print(f"[PASS] Выбрано окно: {win['title']}")
    return inspector, ActionExecutor(inspector)


def test_screenshot(inspector):
    """Step 3: Screenshot baseline"""
    photographer = Photographer(inspector)
    b64 = photographer.capture()
    if b64:
        print(f"[PASS] Baseline screenshot: {len(b64)} bytes base64")
        # Сохраняем для отчета
        os.makedirs("tests/qa/artifacts", exist_ok=True)
        photographer.save_to_file("tests/qa/artifacts/baseline.png")
    else:
        print("[WARN] Скриншот недоступен")
    return b64


def test_collect_controls(inspector):
    """Step 4: Collect controls"""
    controls = inspector.get_app_window_controls_info(
        field_list=["label", "control_text", "control_type", "automation_id", "control_rect", "enabled"]
    )
    print(f"[PASS] Собрано контролов: {len(controls)}")
    # Показываем кнопки
    buttons = [c for c in controls if "button" in c.get("control_type", "").lower()]
    print(f"[INFO] Кнопок найдено: {len(buttons)}")
    for b in buttons[:5]:
        print(f"  - text='{b.get('control_text')}' type={b.get('control_type')} id={b.get('automation_id')}")
    return controls


def test_interact_and_assert(inspector, executor):
    """Step 5-6: Interact + Assert"""
    # Пример: проверяем наличие кнопки "Сканировать VST"
    result = assert_control_exists(
        inspector, executor,
        name="Сканировать VST",
        control_type="Button",
        timeout_s=3
    )
    if result["ok"]:
        print(f"[PASS] Контрол 'Сканировать VST' найден за {result.get('duration_s')}s")
    else:
        print(f"[FAIL] Контрол 'Сканировать VST' не найден")
        return False

    # Пример: проверяем наличие статус-бара
    result = wait_for_text_contains(
        executor,
        expected_substring="Готов",
        name=None,  # ищем по всему дереву
        timeout_s=3
    )
    if result["ok"]:
        print(f"[PASS] Статус 'Готов' подтвержден: '{result['text']}'")
    else:
        print(f"[INFO] Текст 'Готов' не найден (возможно, окно еще загружается)")

    return True


def run_smoke_test():
    """Основной QA workflow"""
    print("=" * 60)
    print("SMOKE TEST: Vibe Sound Production GUI")
    print("Workflow: Discover → Select → Screenshot → Collect → Interact → Assert → Report")
    print("=" * 60)

    # 1. Discover
    windows = test_discovery()

    # 2. Select
    inspector, executor = test_select_sut(windows)
    if not inspector:
        print("\n[REPORT] Verdict: FAIL (SUT not found)")
        return 1

    # 3. Screenshot
    test_screenshot(inspector)

    # 4. Collect
    controls = test_collect_controls(inspector)

    # 5-6. Interact + Assert
    passed = test_interact_and_assert(inspector, executor)

    # 7. Report
    print("\n" + "=" * 60)
    verdict = "PASS" if passed else "FAIL"
    print(f"[REPORT] Verdict: {verdict}")
    print(f"[REPORT] Controls collected: {len(controls)}")
    print(f"[REPORT] Window: {inspector.get_selected_window().window_text() if inspector.get_selected_window() else 'N/A'}")
    print("=" * 60)

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(run_smoke_test())
