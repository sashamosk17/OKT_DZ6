"""Белый список vulture для tests/: ложные срабатывания на моках и фикстурах.

Обоснование — в REPORT.md, раздел "Анализ tests/".
"""

from unittest import mock

# Атрибуты настройки моков: читаются внутри unittest.mock при вызове мока,
# поэтому статически выглядят как "записанные, но не прочитанные".
mock.Mock.return_value
mock.Mock.side_effect

# autouse-фикстура pytest: вызывается фреймворком, а не кодом тестов.
_.server_for_tests  # "_" — синтаксис белых списков vulture
