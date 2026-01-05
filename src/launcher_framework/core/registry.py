from __future__ import annotations

from typing import Dict, Type

from .errors import LauncherError

_APP_REGISTRY: Dict[str, Type["BaseAppLauncher"]] = {}


def register_app(app_name: str):
    def _decorator(cls):
        _APP_REGISTRY[app_name.lower()] = cls
        return cls
    return _decorator


def get_app_class(app_name: str) -> Type["BaseAppLauncher"]:
    cls = _APP_REGISTRY.get(app_name.lower())
    if not cls:
        raise LauncherError(f"No launcher plugin registered for app '{app_name}'.")
    return cls
