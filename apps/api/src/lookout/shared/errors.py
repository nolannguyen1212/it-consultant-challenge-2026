from typing import Literal

ErrorCode = Literal["invalid_request", "not_found", "conflict"]


class LookoutError(Exception):
    code: ErrorCode = "invalid_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRequest(LookoutError):
    code: ErrorCode = "invalid_request"


class NotFound(LookoutError):
    code: ErrorCode = "not_found"


class Conflict(LookoutError):
    code: ErrorCode = "conflict"
