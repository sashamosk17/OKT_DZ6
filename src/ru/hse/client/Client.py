from typing import Optional, Union

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient

R = OperationResponse

# Коды, при которых клиент выбрасывает исключение (остальные только печатает)
_REGISTER_FATAL = frozenset(
    {R.NULL_ARGUMENT, R.ALREADY_INITIATED, R.UNDEFINED_ERROR, R.CONNECTION_ERROR}
)
_LOGIN_FATAL = frozenset(
    {
        R.NULL_ARGUMENT,
        R.UNDEFINED_ERROR,
        R.CONNECTION_ERROR,
        R.ALREADY_LOGGED,
        R.NO_USER_INCORRECT_PASSWORD,
    }
)
_LOGOUT_FATAL = frozenset(
    {
        R.UNDEFINED_ERROR,
        R.NULL_ARGUMENT,
        R.NOT_LOGGED,
        R.INCORRECT_SESSION,
        R.CONNECTION_ERROR,
    }
)


class Client:
    def __init__(
        self,
        auth_source: Union[str, IAuthorizationSource],
        data_source: Optional[IAccountDataSource],
    ) -> None:
        if isinstance(auth_source, str):
            base_api_client = ApiClient(auth_source)
            self.account_manager = AccountManager(base_api_client, base_api_client)
        elif data_source is None:
            raise OperationException(OperationResponse(R.NULL_ARGUMENT))
        else:
            self.account_manager = AccountManager(auth_source, data_source)

    # Для тестов только, не использовать в производственном коде
    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def _raise_new_exceptions(self, size: int, fatal: frozenset[int]) -> None:
        """Обрабатывает исключения, появившиеся после позиции size."""
        for oe in self.account_manager.get_exceptions()[size:]:
            if oe.response.code in fatal:
                raise oe
            print(oe)

    def register(self, login: str, password: str) -> Optional[Account]:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._raise_new_exceptions(size, _REGISTER_FATAL)
        return account

    def login(self, login: str, password: str) -> Optional[Account]:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._raise_new_exceptions(size, _LOGIN_FATAL)
        return account

    def logout(self, account: Optional[Account]) -> bool:
        size = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._raise_new_exceptions(size, _LOGOUT_FATAL)
        return result

    @staticmethod
    def _unwrap(response: OperationResponse) -> float:
        if response.code == R.SUCCEED:
            return response.body
        if response.code != R.INCORRECT_RESPONSE:
            raise OperationException(response)
        print(response)
        return float("nan")

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._unwrap(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._unwrap(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._unwrap(account.deposit(amount))
