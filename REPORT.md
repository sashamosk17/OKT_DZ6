# ДЗ 6 — Статический анализ и CI. Аналитическая часть отчёта

Фактическая часть (консольный вывод каждого шага) формируется автоматически в GitHub Actions:
artifact **`static-analysis-report`** → `static-analysis-report.md`, а также вкладка *Summary* запуска.
Локальная копия «после» лежит в `report/after/`, исходный вывод «до» — в `report/before/`.

## 1. Итог

| № | Инструмент | Команда | До | После |
|---|---|---|---|---|
| 1 | black | `black --check --diff src tests …` | 12 файлов к переформатированию, 1 не парсится | 0 |
| 2 | flake8 | `flake8 --extend-ignore=CCR001 src` | 56 замечаний (в т.ч. E999, F821×2, F401×7) | 0 |
| 3 | flake8-cognitive-complexity | `flake8 --select=CCR001 --max-cognitive-complexity=7 src` | 4 метода > 7 (+ AccountManager не анализировался из-за E999) | 0, максимум 5 |
| 4 | pyrefly | `pyrefly check` (конфиг из архива, без изменений) | 39 ошибок, 1 предупреждение | 0 ошибок, 0 предупреждений |
| 5 | vulture | `vulture src vulture_whitelist.py` | 39 находок + синтаксическая ошибка | 0 |
| 6 | bandit | `bandit -r src` | 12 (High 3, Medium 6, Low 3) | 0 |
| 7 | pytest | `pytest -v` | сбор падает: 4 ошибки импорта | 71 passed (включая 2 системных теста с Java-сервером) |
| доп. | vulture tests | `vulture tests vulture_whitelist_tests.py` | 117 | 0 |
| доп. | bandit tests | `bandit -c bandit_tests.yaml -r tests` | 182 | 0 |

Ни одного `# noqa`, `# type: ignore`, `# nosec` в `src/` и `tests/` нет. Отключённых правил flake8/bandit для `src/` нет.

Порядок шагов в CI строго 1→7; каждый шаг завершается с кодом 0 на итоговом коде. Поскольку все правки
делались до финального прогона всей цепочки, «поздние» исправления (например, рефакторинг под CCR, удаление
мёртвого кода) не ломают «ранние» проверки: после всех изменений black/flake8 повторно прогнаны и чистые.

## 2. Изменения конфигурации и их обоснование

| Файл | Что | Зачем |
|---|---|---|
| `.flake8` | `max-line-length = 88` | black форматирует под 88 символов, flake8 по умолчанию требует 79 → инструменты противоречили бы друг другу (E501 на строках, которые black считает правильными). 88 — официальная рекомендация black для flake8. Других правил не отключаю: E203 (пробел перед `:` в срезах, ещё один известный конфликт) устранён в коде через промежуточную переменную `start = ind + 1`. |
| `vulture_whitelist.py` | 12 имён | Публичный API, которого vulture не видит (разбор в §7). Разрешено заданием. |
| `vulture_whitelist_tests.py` | `return_value`, `side_effect`, фикстура | Ложные срабатывания на моках и фикстурах в `tests/` (§10). |
| `bandit_tests.yaml` | skips только для `tests/` | Для тестов `assert`, фиктивные пароли и запуск тестового сервера — норма (§10). На `src/` не влияет: там `bandit -r src` без конфигурации и фильтров. |
| `requirements-dev.txt` | версии анализаторов + `types-requests` | Воспроизводимость CI. `types-requests` — стабы типов для `requests`, убирают предупреждение pyrefly `untyped-import`. |
| `pyrefly.toml` | **не изменялся** | Требование задания. |
| `.gitignore` | кеши, `.idea`, `reports/` | Не коммитить мусор. |

## 3. black

**До:** `12 files would be reformatted, 1 file would fail to reformat` (`report/before/black.txt`).
«Fail to reformat» — `AccountManager.py`: black не может разобрать файл с ошибкой отступа (см. §4, E999).

**Исправление:** сначала устранена синтаксическая ошибка, затем `black src tests`. black меняет только
оформление (кавычки, переносы, пробелы), семантика кода не меняется — это подтверждают тесты.
Дополнительно переводы строк приведены к LF (часть файлов была в CRLF).

**После:** `All done! … files would be left unchanged`, код 0.

## 4. flake8 (`--extend-ignore=CCR001`)

До: 56 замечаний (`report/before/flake8.txt`). Разбор по группам:

| Код | Где | Суть | Исправление |
|---|---|---|---|
| **E999** IndentationError | `AccountManager.py:117` | `def call_register` стоял на уровне модуля (без отступа), а тело — с отступом 8. Весь модуль не импортировался → падали все тесты. | Метод возвращён внутрь класса. |
| **F821** undefined name `random` | `Account.py:15` | Импортирован `string` вместо `random`. `Account(...)` падал с `NameError`. | Генерация ключа удалена целиком как мёртвый код (§7, §8). |
| **F821** undefined name `timeout` | `ApiClient.py:31` | Блок `if timeout == -999: time.sleep("5")` — неопределённая переменная и `sleep` от строки. В рантайме `NameError` ловился общим `except` и превращал **любой успешный withdraw** в `UNDEFINED_ERROR`. | Блок удалён (бессмысленный и вредный). |
| F401 ×7 | разные | неиспользуемые импорты (`string`, `Optional`, `Union`, `javaobj`, `JavaInt`, `closing`, `urlencode`) | Удалены. |
| E501 ×36 | разные | длинные строки | Устранены black'ом + `max-line-length=88`. |
| W292 ×7, W293, E303, E305 | разные | перевод строки в конце файла, пустые строки | Устранены black'ом. |
| E203 | `OperationResponse.py` | `string[ind+1 :]` после black | Переписано через переменную `start`. |

**После:** пусто, код 0.

## 5. Когнитивная сложность (CCR001, порог 7)

*Когнитивная сложность* — метрика «насколько трудно прочитать функцию»: +1 за каждое ветвление/цикл,
и дополнительно за вложенность и цепочки `elif`.

| Метод | До | После | Приём |
|---|---|---|---|
| `Account.withdraw` | 11 | 1 | Общая логика в `_process(response, predefined, float_codes)` + `_ready()` |
| `Account.get_balance` | 9 | 1 | то же |
| `Account.deposit` | 8 | 1 | то же |
| `OperationResponse.from_string` | 8 | 2 | Разбор вынесен в `_parse` и `_parse_body`, `try` остался только в `from_string` |
| `Client.register/login/logout` | 7 (на грани) | 1 | Общий цикл в `_raise_new_exceptions(size, fatal)` |
| `Client.get_balance/withdraw/deposit` | 3 | 0 (сам `_unwrap` — 2) | Общий `_unwrap(response)` |
| `AccountManager.register/login/logout` | 5 | 4 | `match` с перечислением кодов → множества `frozenset` + `_register_failure` |

Важно: до исправления E999 инструмент вообще не видел `AccountManager` (файл не парсился). Чтобы корректно оценить
«до», я отдельно замерил оригинал с исправленным только отступом (`report/before/ccr_after_indent_fix.txt`) —
превышений в нём не было, но код дублировался, поэтому он упрощён тем же приёмом.

Идея рефакторинга `Account`: три метода отличались только набором кодов, на которые возвращается
предопределённый ответ, и кодами, где тело должно быть `float`. Эти различия стали **данными** (множествами),
а ветвление — одним общим методом. Поведение сохранено для каждого кода, например в `deposit` код
`INCORRECT_SESSION` по-прежнему даёт `INCORRECT_RESPONSE` (как в оригинале). В `get_balance` оригинал на
`INCORRECT_SESSION` создавал новый `OperationResponse(INCORRECT_SESSION)`, теперь возвращается
предопределённый `INCORRECT_SESSION_RESPONSE` — код и тело (`None`) те же.

**После:** максимум по проекту — 5, код 0.

## 6. pyrefly (39 ошибок → 0)

Полный вывод «до» — `report/before/pyrefly.txt`.

| Ошибка | Кол-во | Причина | Исправление |
|---|---|---|---|
| `parse-error` | 6 | отступ `call_register` | см. §4 |
| `missing-attribute` (`register_exception`, `get_exceptions`, `call_*`, `logout`) | 18 | следствие parse-error: методы «выпали» из класса | исчезли после исправления отступа |
| `bad-argument-count`, `missing-argument`, `unexpected-keyword` | 5 | `OperationException(OperationResponse.INCORRECT_RESPONSE, response)` и `OperationException(code=…, body=…)` — конструктор принимает один `resp`. В рантайме был бы `TypeError` вместо регистрации ошибки. | Введён помощник `_error(code, body)` → `OperationException(OperationResponse(code, body))`. |
| `bad-return` | 4 | пути без `return` (из-за parse-error и `match`) | явные `return` во всех ветках |
| `unknown-name` `random`, `timeout` | 2 | см. §4 | удалено |
| `bad-argument-type` `time.sleep("5")` | 1 | строка вместо числа | удалено вместе с блоком |
| `not-callable` | 1 | `return sb()` в `__str__` — вызов строки; `str()` любого ответа с телом падал с `TypeError` | `return sb` |
| `bad-function-definition` | 1 | `helper_function()` без `self` | удалён как мёртвый код (§7) |
| `unsupported-operation` | 1 | запись строк в `list[None]` | код ключа удалён (§7) |
| `bad-override-param-name` | 1 | `ApiClient.deposit(login, session, amount)` vs интерфейс `(…, balance)` — вызов по имени аргумента ломался бы | имя приведено к интерфейсу |
| warning `untyped-import` requests | 1 | нет стабов | `types-requests` в зависимостях |

Дополнительно расставлены аннотации типов (`Optional[int]` для сессии, `dict[str, Account]`,
`deque[OperationException]`, `ClassVar["OperationResponse"]` для предопределённых ответов вместо `= None`),
чтобы проверка шла не «вхолостую». `get_exceptions()` теперь возвращает `list`, а не `Collection`
(в `Client` делается срез `[size:]`, который у `Collection` не определён). `# type: ignore` не используется.

## 7. vulture (src)

*vulture* ищет имена, которые объявлены, но нигде не используются. Уверенность 100%/90% — почти наверняка мёртвый
код; 60% — «возможно», часто это публичный API.

**Реальный мёртвый код — удалён:**

| Находка | Уверенность | Решение |
|---|---|---|
| `return 42` после `return` (`Account.deposit`) | 100% | удалено |
| `elif False: return 42` (`from_string`) | 100% | удалено |
| `print(...)` после `return` в `helper_function` | 100% | удалена вся функция (она ещё и без `self`) |
| `ping_server` (`ping -1 …`, `shell=True`) | 60% | удалён: не вызывается, некорректный флаг, уязвимость (B602) |
| неиспользуемые импорты (7 шт.) | 90% | удалены |
| `_private_key` в `Account` | 60% (после правок) | 256 строк «ключа» генерировались и **нигде не читались**; ещё и предсказуемо (`random.Random(hash(login))`, B311). Удалено. |
| `retry_count` не используется в `ApiClient.ping` | 100% | новая реализация `ping` реально использует его как число попыток |

**Ложные срабатывания — белый список `vulture_whitelist.py`:**

| Имя | Почему не мёртвый код |
|---|---|
| `IAuthorizationSource.ping`, `ApiClient.ping` | метод абстрактного интерфейса: контракт для реализаций, вызывается внешним кодом |
| `Client.get_account_manager` | публичный хук для тестов/отладки (так и помечен в коде) |
| 8 предопределённых `OperationResponse.*_RESPONSE` | публичные константы протокола, зеркалят коды Java-сервера; часть API библиотеки |

`Account`, `Client`, `get_login` и др. (60%) после исправления синтаксиса перестали попадать в вывод сами:
vulture увидел их использование внутри `src`.

## 8. bandit (src, без фильтра по уровню)

*bandit* ищет типовые уязвимости. До — 12 находок (`report/before/bandit.txt`); после исправления
синтаксиса добавились бы ещё `B101 assert` (3 шт. в `call_*`) и `B107`, они тоже устранены.

| ID | Где | Риск | Исправление |
|---|---|---|---|
| **B602** `shell=True` ×2 (High) | `ApiClient.ping`, `ping_server` | `host` подставлялся в shell-команду → инъекция команд (`host="x; rm -rf ~"`) | `ping_server` удалён; `ping` переписан на `socket.create_connection((host, 80))` с `retry_count` попытками — без запуска процессов |
| B404 import subprocess | `ApiClient` | — | модуль больше не нужен |
| **B501** `verify=False` (High) | `deposit` | отключена проверка TLS-сертификата → MITM | параметр убран |
| **B113** без `timeout` ×6 (Medium) | все HTTP-запросы | зависание клиента навсегда | общий `_post` с `timeout=REQUEST_TIMEOUT` (10 с) |
| B311 `random` | ключ в `Account` | предсказуемый «ключ» | код удалён как мёртвый (§7) |
| B403 `pickle` | `OperationResponse` | pickle — небезопасный формат | сериализация тела (режим 2 в `to_result_string`) переведена на JSON+base64. Это направление «клиент → строка»; разбор ответа сервера (`javaobj`) не менялся |
| B101 `assert` ×3 | `call_register/login/logout` | `assert` вырезается при `python -O` | явная проверка в `_auth()` с `OperationException(NULL_ARGUMENT)` |
| B107 пароль по умолчанию `""` | `get_encoded_password` | — | убрано значение по умолчанию (все вызовы передают пароль) |

**После:** `No issues identified`, код 0. `# nosec` не используется.

## 9. pytest

До: `4 errors during collection` — все модули тестов импортируют `AccountManager`, который не парсился.
После: **71 passed**. Системные тесты (`TestServerClientSystem`) поднимают `server/HomeTask04Java.jar`;
он скомпилирован под Java 17 (class file 61), поэтому в CI ставится `temurin 17`.

В CI сервер запускается отдельным шагом (`ci/start_server.sh`) на порту 17000, а тестам передаётся
`SERVER_URL=http://127.0.0.1:17000` (фикстура `server_for_tests` поддерживает внешний сервер и в этом случае свой
не запускает). Причина: при первом запуске в GitHub Actions оба системных теста получили
`404 Not Found for url: http://localhost:7000/register`, хотя локально тот же jar отвечает на `/register` кодом 200.
Значит, на порту 7000 раннера отвечал не наш сервер: фикстура проверяет лишь то, что порт открыт.
Шаг запуска печатает список занятых портов (`ss -ltn`) и сохраняет лог сервера в `reports/server.log` (входит в artifact).
Локально тесты по-прежнему сами поднимают сервер на 7000.

Второй нюанс системных тестов: сервер выдаёт номера сессий по порядку, начиная с `0` (проверено на пустой базе:
0, 1, 2, ...), а тест `test_client_register_success` проверяет `assert account.active_session`, для которого `0` - ложь.
На чистом раннере первая регистрация получала сессию `0`, и тест падал, хотя регистрация прошла успешно.
Локально это не проявлялось: база сервера (`server/accounts.*`) сохраняется между запусками.
Это дефект самого теста (как и `activeSession` в §10): `0` - валидный номер сессии, а проверять нужно, что
сессия выдана. В обоих системных тестах `assert account.active_session` заменено на
`assert account.active_session is not None`. Обход через служебную регистрацию в `ci/start_server.sh`
(занять сессию `0` до тестов) не сработал в CI и был убран: он прятал дефект теста, а не исправлял его.

Найден плавающий дефект: сервер может выдать сессию `0`, а `call_register` проверял `if answer and isinstance(answer, int)`,
т.е. считал `0` ошибкой (`call_login` при этом `0` принимал). Тест `test_client_register_success` падал примерно
в каждом втором прогоне. Исправлено: валидная сессия — любое `int` (кроме `bool`), в `call_logout`
проверка `session is None` вместо «ложности». После правки 3 прогона подряд — 71/71.

## 10. Дополнительный анализ `tests/` (vulture и bandit)

### vulture tests — 117 находок до

| Находка | Кол-во | Вердикт |
|---|---|---|
| `unused attribute 'return_value'` | 78 | **ложное**: `mock.return_value = …` настраивает мок; читается внутри `unittest.mock` при вызове, статически не видно → белый список |
| `unused attribute 'side_effect'` | 5 | **ложное**, то же |
| `unused method 'server_for_tests'` | 1 | **ложное**: `autouse`-фикстура pytest, вызывается фреймворком → белый список |
| `unused variable 'encoded_password'` / `encodedIncorrect` | 31 | **реальный** мёртвый код: значение вычисляется и не используется (наследие Java-тестов) → удалено |
| `unused variable 'manager'` | 1 | **реальный** (`manager = None` без использования) → удалено |
| `unused attribute 'activeSession'` | 1 | **реальный дефект теста**: `a.activeSession = session_id` — Java-имя; в Python это создаёт новое поле, а сессия остаётся `None`. Тест проходил по другой причине (аккаунта нет в кэше менеджера). Исправлено на `active_session`; тест по-прежнему проходит и теперь проверяет то, что заявлено |

Удаление переменных не меняет ни одной проверки (`assert`) — они не участвовали в тестах.

### bandit tests — 182 находки до (все Low/Medium), конфигурация `bandit_tests.yaml`

| ID | Кол-во | Почему это не уязвимость в тестах |
|---|---|---|
| B101 assert | 142 | `assert` — штатный механизм pytest; тесты не запускаются с `-O` |
| B105 hardcoded password | 33 | `"somePassword"`, `"wrongPassword"` — фиктивные тестовые данные |
| B110 try/except/pass | 2 | best-effort остановка тестового сервера в teardown: если процесс уже завершён, ошибку игнорируем осознанно |
| B311 random | 2 | `randint` для уникальных тестовых логинов, не криптография |
| B404/B603/B607 subprocess | 3 | `Popen(["java", "-jar", …])` — список аргументов без shell, значения фиксированы; `java` берётся из PATH, куда его ставит `actions/setup-java` |

Исключения действуют **только** на `tests/` и только через отдельный конфиг; `src/` проверяется без исключений.

## 11. Осознанные изменения поведения (сводка)

1. Исправлены рантайм-ошибки: `NameError` в `Account()` и `withdraw`, `TypeError` в `OperationResponse.__str__` и в конструкторах `OperationException`.
2. HTTP: добавлен `timeout=10`, убран `verify=False`; дублирующийся код запросов собран в `_post`.
3. `ping` — TCP-проверка доступности хоста (порт 80) вместо `ping` через shell; `ping_server` удалён.
4. `to_result_string` (режим 2): JSON вместо pickle.
5. Сессия `0` считается валидной (см. §9).
6. `ApiClient.deposit` — параметр `balance` (как в интерфейсе).
7. `Client(url_str, data_source)` всегда создаёт `ApiClient` (раньше при непустом `data_source` строка уходила в `AccountManager` как источник авторизации и всё ломалось).
8. Удалён неиспользуемый `_private_key`.

## 12. Устройство GitHub Actions

`.github/workflows/static-analysis.yml`: триггеры `push` и `pull_request`; Python 3.12, Java 17; установка
`requirements.txt` + `requirements-dev.txt`; затем шаги 1–7 и два дополнительных по порядку. Каждый шаг вызывает
`ci/run_check.sh`, который пишет команду, код возврата и полный вывод в `reports/static-analysis-report.md`
и **завершается с тем же кодом**, что и инструмент, — job падает на первой ошибке. `|| true` и
`continue-on-error` не используются. Финальные шаги (сводная таблица + публикация в Job Summary +
`upload-artifact`) идут с `if: always()`, чтобы отчёт был доступен и при падении; статус job при этом остаётся красным.

Локальный прогон той же цепочки: см. `README.md`.
