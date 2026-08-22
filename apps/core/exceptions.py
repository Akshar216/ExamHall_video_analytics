import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    ValidationError,
    AuthenticationFailed,
    NotAuthenticated,
    PermissionDenied,
    NotFound,
    MethodNotAllowed,
    Throttled,
)
from django.http import Http404
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom DRF exception handler providing unified error envelope:
    {
        "success": false,
        "error": {
            "code": "ERROR_CODE",
            "message": "Human readable message",
            "details": {...}
        }
    }
    """
    # Call REST framework's default exception handler first to get the standard error response.
    response = exception_handler(exc, context)

    if response is None:
        if isinstance(exc, Http404):
            response = Response(
                {
                    'success': False,
                    'error': {
                        'code': 'NOT_FOUND',
                        'message': 'Resource not found.',
                        'details': None,
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        elif isinstance(exc, DjangoPermissionDenied):
            response = Response(
                {
                    'success': False,
                    'error': {
                        'code': 'PERMISSION_DENIED',
                        'message': 'You do not have permission to perform this action.',
                        'details': None,
                    }
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        else:
            # Unhandled server exception
            logger.exception(f"Unhandled Exception occurred: {str(exc)}", exc_info=exc)
            response = Response(
                {
                    'success': False,
                    'error': {
                        'code': 'INTERNAL_SERVER_ERROR',
                        'message': 'An unexpected internal server error occurred.',
                        'details': str(exc) if hasattr(exc, '__str__') else None,
                    }
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return response

    # Map standard DRF exceptions to friendly error codes and messages
    code = 'API_ERROR'
    message = 'An error occurred while processing the request.'

    if isinstance(exc, ValidationError):
        code = 'VALIDATION_ERROR'
        message = 'The submitted data was invalid.'
    elif isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        code = 'AUTHENTICATION_REQUIRED'
        message = 'Authentication credentials were not provided or are invalid.'
    elif isinstance(exc, PermissionDenied):
        code = 'PERMISSION_DENIED'
        message = 'You do not have permission to perform this action.'
    elif isinstance(exc, NotFound):
        code = 'NOT_FOUND'
        message = 'The requested resource was not found.'
    elif isinstance(exc, MethodNotAllowed):
        code = 'METHOD_NOT_ALLOWED'
        message = f"Method '{context.get('request').method}' not allowed for this endpoint."
    elif isinstance(exc, Throttled):
        code = 'RATE_LIMITED'
        message = 'Request rate limit exceeded. Please try again later.'

    # Format into consistent structure
    details = response.data
    if isinstance(details, dict) and 'detail' in details and len(details) == 1:
        message = str(details['detail'])
        details = None

    response.data = {
        'success': False,
        'error': {
            'code': code,
            'message': message,
            'details': details,
        }
    }

    return response
