from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.api.schemas.common import ErrorEnvelope, ErrorResponse
from app.core.exceptions import AppError


def _json_error(status_code: int, code: str, message: str, details: object | None = None) -> JSONResponse:
    payload = ErrorResponse(error=ErrorEnvelope(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _json_error(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _json_error(422, "REQUEST_VALIDATION_ERROR", "Request validation failed.", exc.errors())

    @app.exception_handler(ValidationError)
    async def handle_pydantic_validation(_: Request, exc: ValidationError) -> JSONResponse:
        return _json_error(422, "REQUEST_VALIDATION_ERROR", "Request validation failed.", exc.errors())

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        return _json_error(500, "INTERNAL_SERVER_ERROR", "Unexpected server error.", str(exc))
