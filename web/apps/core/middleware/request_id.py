import uuid

from apps.core.utils.logging import clear_request_id, set_request_id


class RequestIDMiddleware:
    """Attach a unique request ID to each request, response, and log context."""

    HEADER_NAME = "HTTP_X_REQUEST_ID"
    RESPONSE_HEADER = "X-Request-ID"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.META.get(self.HEADER_NAME, "").strip()
        request_id = incoming[:64] if incoming else uuid.uuid4().hex
        request.request_id = request_id
        set_request_id(request_id)
        try:
            response = self.get_response(request)
            response[self.RESPONSE_HEADER] = request_id
            return response
        finally:
            clear_request_id()
