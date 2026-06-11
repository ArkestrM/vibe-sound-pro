# Test Case: <title>

## Metadata
- App / Build: Vibe Sound Production
- Windows: Windows 11
- Date:
- Tester: AI-QA Operator
- Type: Smoke / Regression / Exploratory

## Preconditions
- FL Studio запущен (если тестируем интеграцию)
- VST-плагины просканированы
- API ключ настроен (для AI-генерации)

## Steps / Expected / Assertions
1) Action: Открыть GUI, перейти на вкладку "VST Сканер"
   Expected: Вкладка загружена, кнопка "Сканировать" доступна
   Assertion (tool + control): `assert_control_exists(name="Сканировать", control_type="Button")`

2) Action: Нажать "Сканировать"
   Expected: Прогресс-бар отображается, статус "Сканирование..."
   Assertion: `wait_for_text_contains(name="scan_status", expected_substring="Найдено", timeout_s=60)`

3) Action: Перейти на вкладку "AI Генератор", выбрать guitar + Nirvana, нажать "Сгенерировать"
   Expected: Результат появился в текстовом поле
   Assertion: `wait_for_text_contains(name="result_text", expected_substring="Цепочка обработки", timeout_s=30)`

4) Action: Перейти на вкладку "FL Studio", нажать "Подключиться"
   Expected: Статус изменился на "Подключено"
   Assertion: `assert_window_exists(title_hint="FL Studio")`

5) Action: Применить пресет в FL Studio
   Expected: Плагины загружены в слоты микшера
   Assertion: Скриншот сравнения + `list_mixer_controls()` содержит имена плагинов

## Artifacts
- Screenshot before:
- Screenshot after:
- Control tree JSON:

## Verdict
PASS / FAIL

## Stability Notes
- Controls used (ids + names):
- Any coordinate fallback + why:
- Backend used (uia / legacy):
