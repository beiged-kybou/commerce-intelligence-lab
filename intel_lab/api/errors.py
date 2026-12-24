"""Turns exceptions into the common error response."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from intel_lab.api.envelope import ErrorDetail, ErrorEnvelope
from intel_lab.core.errors import DomainError


def _error_response(status_code: int, errors: list[ErrorDetail]) -> JSONResponse:
    """Build an error response."""
    return JSONResponse(ErrorEnvelope(errors=errors).model_dump(), status_code=status_code)


def handle_domain_error(_: Request, error: Exception) -> JSONResponse:
    """Report a broken business rule with its own code."""
    assert isinstance(error, DomainError)
    return _error_response(error.status_code, [ErrorDetail(code=error.code, message=error.message)])


def handle_invalid_request(_: Request, error: Exception) -> JSONResponse:
    """Report each invalid input field."""
    assert isinstance(error, RequestValidationError)
    details = [
        ErrorDetail(
            code=problem["type"],
            message=problem["msg"],
            field=".".join(str(part) for part in problem["loc"][1:]),
        )
        for problem in error.errors()
    ]
    return _error_response(422, details)


def handle_integrity_error(_: Request, __: Exception) -> JSONResponse:
    """Report two requests that tried to create the same record at once."""
    detail = ErrorDetail(code="conflict", message="This record already exists. Try again.")
    return _error_response(409, [detail])


def register_error_handlers(app: FastAPI) -> None:
    """Attach the handlers to the application."""
    app.add_exception_handler(DomainError, handle_domain_error)
    app.add_exception_handler(RequestValidationError, handle_invalid_request)
    app.add_exception_handler(IntegrityError, handle_integrity_error)
