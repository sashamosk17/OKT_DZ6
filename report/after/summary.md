| Шаг | Команда | Код возврата | Статус |
|---|---|---|---|
| 1. black | `black --check --diff src tests vulture_whitelist.py vulture_whitelist_tests.py` | 0 | ✅ OK |
| 2. flake8 | `flake8 --extend-ignore=CCR001 src` | 0 | ✅ OK |
| 3. flake8-cognitive-complexity | `flake8 --select=CCR001 --max-cognitive-complexity=7 src` | 0 | ✅ OK |
| 4. pyrefly | `pyrefly check --config pyrefly.toml` | 0 | ✅ OK |
| 5. vulture | `vulture src vulture_whitelist.py` | 0 | ✅ OK |
| 6. bandit | `bandit -r src` | 0 | ✅ OK |
| 7. pytest | `pytest -v -p no:cacheprovider` | 0 | ✅ OK |
| Доп. vulture tests | `vulture tests vulture_whitelist_tests.py` | 0 | ✅ OK |
| Доп. bandit tests | `bandit -c bandit_tests.yaml -r tests` | 0 | ✅ OK |
