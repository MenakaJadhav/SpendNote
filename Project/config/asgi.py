import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.asgi import get_asgi_application  # noqa: E402
from django.conf import settings  # noqa: E402
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler  # noqa: E402

# Initialize Django ASGI app
django_asgi_app = get_asgi_application()
if settings.DEBUG:
    # Serve static files in development
    django_asgi_app = ASGIStaticFilesHandler(django_asgi_app)

# Import FastAPI app (defined in finance.api)
try:
    from finance.api import api as fastapi_app  # type: ignore
except Exception:
    # Fallback minimal app during early setup/migrations
    from fastapi import FastAPI  # type: ignore

    fastapi_app = FastAPI(title="Spendnote API")

from starlette.applications import Starlette  # noqa: E402
from starlette.routing import Mount  # noqa: E402

# Mount FastAPI under /api and Django under /
application = Starlette(
    routes=[
        Mount("/api", app=fastapi_app),
        Mount("/", app=django_asgi_app),
    ]
)
