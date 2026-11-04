from typing import Final, Literal

from fastapi.responses import JSONResponse

Json = dict[str, object]


ErrorCode = Literal["invalid_request", "not_found", "conflict"]


ERROR_STATUS: Final[dict[ErrorCode, int]] = {"invalid_request": 400, "not_found": 404, "conflict": 409}


def error(code: ErrorCode, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=ERROR_STATUS[code])


def outcome_error(message: str) -> JSONResponse:
    if message == "not_found":
        return error("not_found", message)
    if message.startswith("conflict"):
        return error("conflict", message)
    return error("invalid_request", message)
