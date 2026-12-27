"""ASGI entrypoint. Implementation lives in the installable package."""

from eu_data_platform.api.main import app

__all__ = ["app"]
