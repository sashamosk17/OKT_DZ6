"""Белый список vulture: имена, которые используются вне статически видимого кода.

Каждая запись обоснована в отчёте (REPORT.md, раздел vulture).
Синтаксис: vulture считает имя "использованным", если оно встречается здесь.
"""

from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

# Метод интерфейса IAuthorizationSource (контракт для любых реализаций).
IAuthorizationSource.ping
ApiClient.ping

# Публичный хук для тестов/отладки (см. комментарий в Client.py).
Client.get_account_manager

# Публичные предопределённые ответы протокола: зеркалят константы
# Java-сервера и являются частью API библиотеки для внешнего кода.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION
