from rest_framework.views import exception_handler
from rest_framework.exceptions import PermissionDenied, NotFound 

def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    
    if isinstance(exc, PermissionDenied) and response is not None:
        exc = NotFound(detail="The requested resource was not found.")
        response = exception_handler(exc, context)
    
    return response