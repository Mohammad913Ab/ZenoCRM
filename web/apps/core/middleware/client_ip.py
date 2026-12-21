from django.conf import settings


class ClientIPMiddleware:
    """Resolve client IP safely; honor proxy headers only from trusted proxies."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        remote_addr = request.META.get("REMOTE_ADDR", "")
        trusted_proxies = set(getattr(settings, "TRUSTED_PROXY_IPS", []))
        client_ip = remote_addr

        if remote_addr in trusted_proxies:
            forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
            if forwarded_for:
                client_ip = forwarded_for.split(",")[0].strip()

        request.client_ip = client_ip
        return self.get_response(request)
