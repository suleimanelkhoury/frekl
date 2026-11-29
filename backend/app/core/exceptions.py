"""Custom exception classes for frekl.

These are raised by application code and caught by the global exception
handlers registered in app/main.py, which convert them into consistent
JSON error responses with German/English messages.
"""

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base exception for all app-specific errors.

    Attributes:
        detail_en: English error message.
        detail_de: German error message.
    """

    def __init__(
        self,
        status_code: int,
        detail_en: str,
        detail_de: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        # Store both languages; the handler will pick based on Accept-Language
        self.detail_en = detail_en
        self.detail_de = detail_de
        super().__init__(
            status_code=status_code,
            detail={"en": detail_en, "de": detail_de},
            headers=headers,
        )


class NotFoundError(AppException):
    """Raised when a requested resource doesn't exist (404)."""

    def __init__(self, resource: str, resource_id: int | str | None = None) -> None:
        identifier = f" with id {resource_id}" if resource_id is not None else ""
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail_en=f"{resource}{identifier} not found.",
            detail_de=f"{resource}{identifier} nicht gefunden.",
        )


class ForbiddenError(AppException):
    """Raised when a user tries to access another user's resource (403)."""

    def __init__(self, resource: str = "This resource") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail_en=f"{resource} — you do not have access to this.",
            detail_de=f"{resource} — Sie haben keinen Zugriff darauf.",
        )


class BilingualMessageError(AppException):
    """Base for errors whose message is written in both languages.

    Subclasses set ``default_status_code``; both languages are always
    required — the global handler picks one based on Accept-Language.
    """

    default_status_code: int

    def __init__(
        self,
        detail_en: str,
        detail_de: str,
        status_code: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code or self.default_status_code,
            detail_en=detail_en,
            detail_de=detail_de,
            headers=headers,
        )


class BadRequestError(BilingualMessageError):
    """Raised for malformed or invalid requests (400)."""

    default_status_code = status.HTTP_400_BAD_REQUEST


class ConflictError(BilingualMessageError):
    """Raised for duplicate/conflicting data (409)."""

    default_status_code = status.HTTP_409_CONFLICT


class PdfExportError(BilingualMessageError):
    """Raised when rendering a budget's PDF export fails (500).

    The PDF is produced by converting the budget's Excel workbook with
    LibreOffice; a missing/broken LibreOffice install or a conversion
    crash surfaces as this error instead of a generic 500.
    """

    default_status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
