import logging
import time

logger = logging.getLogger("apps.requests")


class RequestLoggingMiddleware:
    """Log request lifecycle metadata without sensitive headers or request bodies."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started_at = time.monotonic()
        response = self.get_response(request)
        duration_ms = round((time.monotonic() - started_at) * 1000, 2)

        logger.info(
            "%s %s status=%s duration_ms=%s ip=%s org=%s",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            getattr(request, "client_ip", ""),
            getattr(getattr(request, "organization", None), "id", None),
        )
        return response
