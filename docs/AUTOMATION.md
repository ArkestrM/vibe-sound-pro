# Windows UI Automation для Vibe Sound Production

Адаптация подходов **windows-qa-engineer** (CodeAlive-AI/ai-driven-development) для проекта.

## Что добавлено

### Модули автоматизации (`vibe_sound/automation/`)

| Модуль | Назначение | Аналог из skill |
|--------|-----------|-----------------|
| `windows_automation.py` | ControlInspector, ActionExecutor, WindowSelector, Photographer | UFO UICollector + HostUIExecutor + AppUIExecutor |
| `fl_studio_automation.py` | Специфическая автоматизация FL Studio | SUT-specific automation |
| `qa_helpers.py` | Polling assertions, wait strategies | `qa_wait_for_text_contains`, `qa_refresh_controls` |

### Подходы, перенесённые из skill

1. **UIA Backend** — используем `pywinauto` с UIA backend вместо координатного `pyautogui`
2. **QA Workflow** — Discovery → Select → Screenshot → Collect → Interact → Assert → Report
3. **Control Tree Inspection** — поиск контролов по `name` / `automation_id` / `control_type`
4. **Polling Assertions** — `wait_for_text_contains()`, `poll_assertion()` вместо `time.sleep`
5. **Helper Tools** — `qa_refresh_controls()`, `assert_window_exists()`, `assert_control_exists()`
6. **Report Generation** — base64 скриншоты + структурированный вердикт PASS/FAIL

## Использование

### Базовая автоматизация Windows

```python
from vibe_sound.automation.windows_automation import ControlInspector, ActionExecutor

inspector = ControlInspector(backend="uia")

# 1. Discover
windows = inspector.refresh_and_list_windows()

# 2. Select
inspector.select_application_window(title="FL Studio")

# 3. Screenshot
b64 = inspector.capture_window_screenshot()

# 4. Collect controls
controls = inspector.get_app_window_controls_info(
    field_list=["label", "control_text", "control_type", "automation_id"]
)

# 5. Interact
executor = ActionExecutor(inspector)
executor.click_input(name="Play", control_type="Button")
executor.set_edit_text(text="Pro-Q 3", automation_id="PluginSearch")
```

### FL Studio Automation

```python
from vibe_sound.automation.fl_studio_automation import FLStudioAutomation

fl = FLStudioAutomation(executable_path=r"C:\...\FL64.exe")
fl.launch()
fl.connect(timeout_s=15)

# Открыть микшер (через accessibility tree, не координаты!)
fl.open_mixer(timeout_s=5)

# Загрузить плагин в слот
fl.load_plugin_in_slot("Pro-Q 3", slot_index=0)

# Screenshot для отчета
fl.screenshot(label="after_preset")
```

### QA Helpers

```python
from vibe_sound.automation.qa_helpers import wait_for_text_contains, poll_assertion

# Ждем появления текста (polling, не sleep!)
result = wait_for_text_contains(
    executor, expected_substring="Найдено",
    name="scan_status", timeout_s=60
)
assert result["ok"]

# Универсальный polling
result = poll_assertion(
    lambda: len(fl.list_mixer_controls()) > 0,
    timeout_s=10, description="mixer visible"
)
```

## Тестирование

### Smoke Test GUI

```bash
# 1. Запустите GUI
python gui.py

# 2. В другом терминале
python tests/qa/smoke_test_gui.py
```

Тест выполняет полный QA workflow:
- Обнаружение окна Vibe Sound Production
- Выбор SUT
- Скриншот baseline
- Сбор дерева контролов
- Assert наличия кнопок
- Report PASS/FAIL

## Архитектура

```
Claude Code / CLI
      │
      ▼
vibe_sound/automation/
      ├── windows_automation.py  (pywinauto UIA)
      │      ├── ControlInspector  (discovery, screenshot, control tree)
      │      ├── ActionExecutor    (click, type, keyboard)
      │      ├── WindowSelector    (find by title with polling)
      │      └── Photographer      (base64 screenshots)
      ├── fl_studio_automation.py  (SUT-specific)
      │      └── FLStudioAutomation
      └── qa_helpers.py           (assertions, wait strategies)
                    ├── wait_for_text_contains()
                    ├── poll_assertion()
                    └── assert_control_exists()
```

## Зависимости

- `pywinauto>=0.6.9` — Windows UI Automation
- `comtypes>=1.1.0` — COM интерфейсы
- `Pillow>=10.0.0` — скриншоты

Установка:
```bash
pip install pywinauto comtypes Pillow
```

## Конфигурация

В `config/settings.yaml`:

```yaml
fl_studio:
  executable_path: "C:\\Program Files\\Image-Line\\FL Studio 21\\FL64.exe"
  backend: uia  # 'uia' или 'legacy'
```

## Сравнение с windows-qa-engineer skill

| Подход | Оригинал (UFO) | Наша адаптация (pywinauto) |
|--------|----------------|---------------------------|
| Backend | Microsoft UFO | pywinauto |
| Protocol | MCP over stdio | Прямой Python import |
| Скриншоты | `capture_window_screenshot()` | `inspector.capture_window_screenshot()` |
| Контролы | `get_app_window_controls_info()` | `inspector.get_app_window_controls_info()` |
| Клики | `click_input(id, name)` | `executor.click_input(name=..., automation_id=...)` |
| Ожидания | `qa_wait_for_text_contains()` | `wait_for_text_contains()` |
| Тест-шаблон | `assets/test-case.md` | `tests/qa/test_case_template.md` |

## Лицензия

MIT (как и оригинальный skill)
