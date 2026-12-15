from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def cineflix_exception_handler(exc, context):
    """Consistent structured error responses across all API endpoints."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = detail["detail"]
    elif isinstance(detail, list) and detail:
        message = str(detail[0])
    else:
        message = "Request validation or execution failed."

    response.data = {
        "success": False,
        "status_code": response.status_code,
        "message": str(message),
        "errors": detail,
    }
    return response
