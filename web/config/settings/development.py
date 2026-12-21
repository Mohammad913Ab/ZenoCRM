from .base import *  # noqa: F401, F403

DEBUG = env.bool("DJANGO_DEBUG", default=True)  # noqa: F405

if not ALLOWED_HOSTS:  # noqa: F405
    ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# Use Redis cache when REDIS_URL is explicitly configured; otherwise fall back to LocMemCache.
REDIS_URL = env("REDIS_URL", default="")  # noqa: F405
if REDIS_URL and not env.bool("USE_LOCAL_CACHE", default=False):  # noqa: F405
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }

EMAIL_BACKEND = env(  # noqa: F405
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)
