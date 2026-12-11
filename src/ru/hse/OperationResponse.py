import base64
import json
from io import BytesIO
from typing import Any, ClassVar, Optional

from javaobj import load


class OperationResponse:
    # Константы кодов
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    # Предопределенные экземпляры (инициализируются после определения класса)
    ACCOUNT_MANAGER_RESPONSE: ClassVar["OperationResponse"]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar["OperationResponse"]
    UNDEFINED_ERROR_RESPONSE: ClassVar["OperationResponse"]
    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    SUCCEED_RESPONSE: ClassVar["OperationResponse"]
    NO_MONEY_RESPONSE: ClassVar["OperationResponse"]
    ENCODING_ERROR_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    NULL_ARGUMENT_EXCEPTION: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    _MESSAGES: ClassVar[dict[int, str]] = {
        SUCCEED: "SUCCEED",
        ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
        NOT_LOGGED: "NOT LOGGED",
        NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
        INCORRECT_RESPONSE: "INCORRECT RESPONCE",
        UNDEFINED_ERROR: "UNDEFINED ERROR",
        INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
        NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
        ENCODING_ERROR: "ENCODING CANNOT BE MADE",
        ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
        NULL_ARGUMENT: "Null argument is prohibited",
        CONNECTION_ERROR: "No connection to server",
    }

    def __init__(self, code: int, body: Any = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        sb = str(self.code)
        if self.body is not None:
            if isinstance(self.body, OperationResponse):
                sb += "|3|" + self.body.to_result_string()
            elif isinstance(self.body, str):
                sb += "|1|" + self.body
            else:
                sb += "|2|" + self._response_to_string(self.body)
        return sb

    @classmethod
    def _parse_body(cls, code: int, rest: str) -> Optional["OperationResponse"]:
        """Разбирает часть строки после кода: "<mode>|<payload>"."""
        ind = rest.find("|")
        mode = int(rest[:ind])
        start = ind + 1
        payload = rest[start:]
        if mode == 1:
            return OperationResponse(code, payload)
        if mode == 2:
            return OperationResponse(code, cls._response_from_string(payload))
        if mode == 3:
            return OperationResponse(code, cls.from_string(payload))
        return None

    @classmethod
    def _parse(cls, string: str) -> Optional["OperationResponse"]:
        ind = string.find("|")
        if ind > -1:
            start = ind + 1
            return cls._parse_body(int(string[:ind]), string[start:])
        code = int(string)
        if code >= 0:
            return OperationResponse(code, None)
        return None

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        try:
            parsed = cls._parse(string)
        except Exception:
            # Любая ошибка разбора трактуется как неопределённый ответ сервера
            parsed = None
        if parsed is not None:
            return parsed
        return OperationResponse(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        return cls._MESSAGES.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{str(self.body)}]"
        return sb

    @staticmethod
    def _response_to_string(obj: Any) -> str:
        try:
            serialized = json.dumps(obj).encode("utf-8")
            return base64.b64encode(serialized).decode("utf-8")
        except (TypeError, ValueError) as e:
            raise RuntimeError(f"Serialization error: {e}") from e

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string)
            java_obj = load(BytesIO(data))
            return java_obj.value
        except Exception as e:
            raise RuntimeError(f"Deserialization error: {e}") from e


# Инициализация статических экземпляров после определения класса
OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(OperationResponse.NO_MONEY)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
