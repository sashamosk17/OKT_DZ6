from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse

R = OperationResponse

# Коды ошибок сервера, которые AccountManager пробрасывает как есть
_REGISTER_PASS = frozenset(
    {R.CONNECTION_ERROR, R.UNDEFINED_ERROR, R.INCORRECT_RESPONSE, R.ALREADY_LOGGED}
)
_LOGIN_PASS = frozenset(
    {
        R.CONNECTION_ERROR,
        R.UNDEFINED_ERROR,
        R.NO_USER_INCORRECT_PASSWORD,
        R.INCORRECT_RESPONSE,
        R.ALREADY_LOGGED,
    }
)
_LOGOUT_PASS = frozenset(
    {
        R.CONNECTION_ERROR,
        R.UNDEFINED_ERROR,
        R.NOT_LOGGED,
        R.INCORRECT_SESSION,
        R.INCORRECT_RESPONSE,
    }
)
_CALL_REGISTER_PASS = frozenset(
    {R.CONNECTION_ERROR, R.UNDEFINED_ERROR, R.ALREADY_INITIATED}
)
_CALL_LOGIN_PASS = frozenset(
    {
        R.CONNECTION_ERROR,
        R.UNDEFINED_ERROR,
        R.NO_USER_INCORRECT_PASSWORD,
        R.ALREADY_LOGGED,
    }
)
_CALL_LOGOUT_PASS = frozenset(
    {
        R.SUCCEED,
        R.CONNECTION_ERROR,
        R.UNDEFINED_ERROR,
        R.NOT_LOGGED,
        R.INCORRECT_SESSION,
    }
)


def _error(code: int, body: object = None) -> OperationException:
    return OperationException(OperationResponse(code, body))


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource,
        server_accounts_data: IAccountDataSource,
    ) -> None:
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str) -> Optional[str]:
        return f"encoded_{password}" if password else None

    def init(
        self, auth_source: IAuthorizationSource, data_source: IAccountDataSource
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise _error(R.ALREADY_INITIATED)
        if not auth_source or not data_source:
            raise _error(R.NULL_ARGUMENT)
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def _auth(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise _error(R.NULL_ARGUMENT)
        return self.server_auth_data

    def _register_failure(
        self, response: OperationResponse, passthrough: frozenset[int]
    ) -> None:
        if response.code in passthrough:
            self.register_exception(OperationException(response))
        else:
            self.register_exception(_error(R.INCORRECT_RESPONSE, response))

    def register(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(_error(R.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            if self.active_accounts.get(login):
                self.register_exception(_error(R.ALREADY_INITIATED))
                return None

            response = self.call_register(login, self.get_encoded_password(password))
            if response.code == R.SUCCEED:
                account: Account = response.body
                self.active_accounts[login] = account
                return account
            self._register_failure(response, _REGISTER_PASS)
            return None

    def login(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(_error(R.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self.register_exception(
                    _error(R.ALREADY_LOGGED, active_account.active_session)
                )
                return None

            response = self.call_login(login, self.get_encoded_password(password))
            if response.code == R.SUCCEED:
                account: Account = response.body
                self.active_accounts[login] = account
                return account
            self._register_failure(response, _LOGIN_PASS)
            return None

    def _make_account(self, login: str, session: int) -> OperationResponse:
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(R.SUCCEED, account)

    @staticmethod
    def _wrap_failure(
        response: OperationResponse, passthrough: frozenset[int]
    ) -> OperationResponse:
        if response.code in passthrough:
            return response
        return OperationResponse(R.INCORRECT_RESPONSE, response)

    def call_register(self, login: str, password: Optional[str]) -> OperationResponse:
        response = self._auth().register(login, password or "")
        if response.code != R.SUCCEED:
            return self._wrap_failure(response, _CALL_REGISTER_PASS)
        answer = response.body
        if isinstance(answer, int) and not isinstance(answer, bool):
            return self._make_account(login, answer)
        return OperationResponse(R.INCORRECT_RESPONSE, response)

    def call_login(self, login: str, password: Optional[str]) -> OperationResponse:
        response = self._auth().login(login, password or "")
        if response.code != R.SUCCEED:
            return self._wrap_failure(response, _CALL_LOGIN_PASS)
        answer = response.body
        if isinstance(answer, int) and not isinstance(answer, bool):
            return self._make_account(login, answer)
        return OperationResponse(R.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse(R.NOT_LOGGED)
        response = self._auth().logout(account.get_login(), session)
        return self._wrap_failure(response, _CALL_LOGOUT_PASS)

    def logout(self, account: Optional[Account]) -> bool:
        if not account or not account.get_login():
            self.register_exception(_error(R.NULL_ARGUMENT))
            return False
        active_account = self.active_accounts.get(account.get_login())
        if not active_account:
            self.register_exception(_error(R.NOT_LOGGED))
            return False
        response = self.call_logout(active_account)
        if response.code == R.SUCCEED:
            del self.active_accounts[account.get_login()]
            return True
        self._register_failure(response, _LOGOUT_PASS)
        return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)  # копия, чтобы не менять оригинал
