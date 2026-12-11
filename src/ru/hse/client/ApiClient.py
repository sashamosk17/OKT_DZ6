import socket
from typing import Any

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

# Таймаут HTTP-запросов (секунды): без него клиент может зависнуть навсегда
REQUEST_TIMEOUT = 10
PING_PORT = 80
PING_TIMEOUT = 1.0


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        self.connection_uri = url

    def _post(self, path: str, body: dict[str, Any]) -> OperationResponse:
        """Отправляет JSON на сервер и разбирает строковый ответ."""
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=body,
                headers={"Content-Type": "application/json"},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except requests.ConnectionError as ce:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(ce))
        except Exception as e:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(e))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        body = {"login": login, "session": session, "amount": balance}
        return self._post("/account/withdraw", body)

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        body = {"login": login, "session": session, "amount": balance}
        return self._post("/account/deposit", body)

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        body = {"login": login, "session": active_session}
        return self._post("/account/logout", body)

    def ping(self, host: str, retry_count: int) -> bool:
        """Проверка доступности хоста TCP-подключением (без запуска shell)."""
        for _ in range(max(1, retry_count)):
            try:
                with socket.create_connection((host, PING_PORT), PING_TIMEOUT):
                    return True
            except OSError:
                continue
        return False
