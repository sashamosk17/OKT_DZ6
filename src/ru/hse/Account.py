from typing import Optional, Union

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse

R = OperationResponse

# Коды, для которых возвращается заранее определённый ответ без тела
_PREDEFINED = {
    R.CONNECTION_ERROR: R.CONNECTION_ERROR_RESPONSE,
    R.NOT_LOGGED: R.NOT_LOGGED_RESPONSE,
    R.INCORRECT_SESSION: R.INCORRECT_SESSION_RESPONSE,
}


class Account:
    def __init__(self, login: str) -> None:
        self.storage: Optional[IAccountDataSource] = None
        self.login = login
        self.active_session: Optional[int] = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> Optional[int]:
        return self.active_session

    def _ready(self) -> Union[tuple[IAccountDataSource, int], OperationResponse]:
        """Хранилище и сессия, либо ответ-ошибка, если операция невозможна."""
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        return self.storage, self.active_session

    @staticmethod
    def _process(
        response: OperationResponse,
        predefined: frozenset[int],
        float_codes: frozenset[int],
    ) -> OperationResponse:
        """Общая обработка ответа хранилища.

        predefined  - коды, на которые возвращается предопределённый ответ;
        float_codes - коды, для которых тело ответа должно быть float.
        """
        code = response.code
        if code in predefined:
            return _PREDEFINED[code]
        if code == R.UNDEFINED_ERROR:
            return response
        if code in float_codes and isinstance(response.body, float):
            return OperationResponse(code, response.body)
        return OperationResponse(R.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> OperationResponse:
        ready = self._ready()
        if isinstance(ready, OperationResponse):
            return ready
        storage, session = ready
        response = storage.withdraw(self.login, session, amount)
        return self._process(
            response,
            frozenset({R.CONNECTION_ERROR, R.INCORRECT_SESSION, R.NOT_LOGGED}),
            frozenset({R.NO_MONEY, R.SUCCEED}),
        )

    def deposit(self, amount: float) -> OperationResponse:
        ready = self._ready()
        if isinstance(ready, OperationResponse):
            return ready
        storage, session = ready
        response = storage.deposit(self.login, session, amount)
        return self._process(
            response,
            frozenset({R.CONNECTION_ERROR, R.NOT_LOGGED}),
            frozenset({R.SUCCEED}),
        )

    def get_balance(self) -> OperationResponse:
        ready = self._ready()
        if isinstance(ready, OperationResponse):
            return ready
        storage, session = ready
        response = storage.get_balance(self.login, session)
        return self._process(
            response,
            frozenset({R.CONNECTION_ERROR, R.NOT_LOGGED, R.INCORRECT_SESSION}),
            frozenset({R.SUCCEED}),
        )

    def init_data_storage(self, accounts_data: Optional[IAccountDataSource]) -> None:
        self.storage = accounts_data
