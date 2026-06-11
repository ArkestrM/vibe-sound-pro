"""
Vibe Sound Production — Windows UI Automation Module
Адаптация подходов windows-qa-engineer (UFO/UIA) для проекта.

Подходы из skill:
- UIA/Win32 backend через accessibility tree
- Discovery → Select → Screenshot → Collect → Interact → Assert → Report
- Control tree inspection (поиск по id/name/type, а не координатам)
- Polling assertions вместо arbitrary sleeps
- QA helper tools (wait_for_text, refresh_controls)
"""

from .windows_automation import ControlInspector, ActionExecutor, WindowSelector
from .fl_studio_automation import FLStudioAutomation
from .qa_helpers import wait_for_text_contains, wait_for_window, poll_assertion

__all__ = [
    'ControlInspector',
    'ActionExecutor',
    'WindowSelector',
    'FLStudioAutomation',
    'wait_for_text_contains',
    'wait_for_window',
    'poll_assertion',
]
