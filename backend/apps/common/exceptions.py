from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler


class ServiceError(APIException):
    """Business-rule violation raised by services. Message is already translated (gettext)."""

    status_code = 400
    default_code = "error"

    def __init__(self, detail, code=None, status_code=None):
        if status_code:
            self.status_code = status_code
        super().__init__(detail, code)


class PermissionDenied(ServiceError):
    status_code = 403
    default_code = "permission_denied"


class Conflict(ServiceError):
    status_code = 409
    default_code = "conflict"


def api_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(exc.messages)
    return exception_handler(exc, context)
