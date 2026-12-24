"""Errors that carry a stable code, so callers can react without parsing text."""


class DomainError(Exception):
    """A business rule was broken. Subclasses choose the HTTP status."""

    status_code = 400

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(DomainError):
    """The requested record does not exist."""

    status_code = 404


class ConflictError(DomainError):
    """The request clashes with the current state of a record."""

    status_code = 409


class AuthenticationError(DomainError):
    """The caller did not prove who they are."""

    status_code = 401


class PermissionDeniedError(DomainError):
    """The caller is known but not allowed to do this."""

    status_code = 403
