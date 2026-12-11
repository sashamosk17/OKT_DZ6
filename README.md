# ДЗ 6 — Статический анализ и CI

- Аналитическая часть отчёта: [REPORT.md](REPORT.md)
- Фактическая часть: artifact `static-analysis-report` в GitHub Actions (локальная копия — `report/after/`)
- Вывод анализаторов до исправлений: `report/before/`

## Локальный запуск цепочки

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
black --check --diff src tests vulture_whitelist.py vulture_whitelist_tests.py
flake8 --extend-ignore=CCR001 src
flake8 --select=CCR001 --max-cognitive-complexity=7 src
pyrefly check
vulture src vulture_whitelist.py
bandit -r src
pytest -v            # нужен Java 17 для системных тестов
vulture tests vulture_whitelist_tests.py
bandit -c bandit_tests.yaml -r tests
```
