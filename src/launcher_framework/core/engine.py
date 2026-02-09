from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .config import read_json, try_read_json, deep_merge
from .errors import LauncherError
from .tokens import default_tokens, expand, expand_list, platform_key
from .types import Context, LaunchRequest, CommandSpec
from .providers import ShowInfo, provider_from
from .registry import get_app_class


class BaseAppLauncher:
    """Abstract base class for per-app launch plugins."""

    def build_env(
        self,
        ctx: Context,
        req: LaunchRequest,
        app_cfg: Dict[str, Any],
        show_cfg: Dict[str, Any],
        global_cfg: Dict[str, Any],
        tokens: Dict[str, str],
    ) -> Dict[str, str]:
        # NOTE: mutate tokens in-place so later expansions (and exe/args) can use new env vars
        env = dict(os.environ)

        for layer in (global_cfg.get("env", {}), show_cfg.get("env", {}), app_cfg.get("env", {})):
            if not isinstance(layer, dict):
                continue

            for k, v in layer.items():
                key = str(k)
                expanded = expand(str(v), tokens)  # uses tokens *as it grows*
                env[key] = expanded
                tokens[key.upper()] = expanded     # <-- critical: make it available for later expansions

        for k, v in (req.extra_tokens or {}).items():
            env[str(k).upper()] = str(v)
            tokens[str(k).upper()] = str(v)

        return env


    def build_command(
        self,
        ctx: Context,
        req: LaunchRequest,
        app_cfg: Dict[str, Any],
        show_cfg: Dict[str, Any],
        global_cfg: Dict[str, Any],
        tokens: Dict[str, str],
    ) -> CommandSpec:
        raise NotImplementedError


class LauncherEngine:
    def __init__(self, config_root: Path, debug: bool = False, show_source: Optional[str] = None):
        self.config_root = config_root
        self.debug = debug
        self.global_cfg = read_json(config_root / "config" / "global.json")
        mode = show_source or os.getenv("APPLAUNCHER_SHOW_SOURCE", "folder")
        self.provider = provider_from(mode)

    def _show_config_dir(self) -> Path:
        return self.config_root / "show_config"

    def list_shows(self) -> List[ShowInfo]:
        return self.provider.list_shows(self._show_config_dir())

    def _show_dir(self, show_code: str) -> Path:
        return self.provider.ensure_show_dir(self._show_config_dir(), show_code)

    def load_show_cfg(self, show_dir: Path) -> Dict[str, Any]:
        return try_read_json(show_dir / "show.json") or {}

    def load_app_cfg(self, show_dir: Path, app: str, dept: str) -> Dict[str, Any]:
        global_app = self.load_global_app_cfg(app)
        show_app = try_read_json(show_dir / "apps" / f"{app}.json") or {}
        merged = deep_merge(global_app, show_app)

        if dept:
            dept_cfg = try_read_json(show_dir / "departments" / dept / "apps" / f"{app}.json") or {}
            merged = deep_merge(merged, dept_cfg)

        return merged

    def list_apps(self, show_code: str) -> List[str]:
        show_dir = self._show_dir(show_code)
        show_cfg = self.load_show_cfg(show_dir)

        apps = show_cfg.get("apps")
        if isinstance(apps, list) and all(isinstance(x, str) for x in apps):
            return sorted(set(apps))

        apps_dir = show_dir / "apps"
        if apps_dir.exists():
            return sorted([p.stem for p in apps_dir.glob("*.json")])
        return []

    def _app_has_any_config(self, show_dir: Path, dept: str, app: str) -> bool:
        """
        Determines whether an app is 'available' from a launcher config perspective.
        This is intentionally config-driven (not 'is the software installed').

        We treat the app as available if any of these exist:
          - show_config/<SHOW>/apps/<app>.json
          - show_config/<SHOW>/departments/<dept>/apps/<app>.json  (if dept provided)
          - config/apps/<app>.json  (optional future global app layer)
        """
        app = (app or "").strip()
        if not app:
            return False

        candidates = [
            self.config_root / "config" / "apps" / f"{app}.json",  # optional layer (safe even if folder doesn't exist)
            show_dir / "apps" / f"{app}.json",
        ]
        if dept:
            candidates.append(show_dir / "departments" / dept / "apps" / f"{app}.json")
        return any(p.exists() for p in candidates)

    def _resolve_default_app(self, show_code: str, show_dir: Path, show_cfg: Dict[str, Any], dept: str) -> str:
        """
        Resolves default app for a show based on show.json:
          - default_apps_by_dept: { "tex": ["substance", "maya2024"], "comp": "nuke" }
          - default_app: "maya2024"

        Selection rules:
          1) If dept key exists:
             - string -> use it
             - list -> pick first app that has config
          2) Fall back to default_app
          3) If none -> empty string (caller raises)
        """
        dept = (dept or "").strip()
        by_dept = show_cfg.get("default_apps_by_dept") or {}

        if dept and isinstance(by_dept, dict):
            val = by_dept.get(dept)
            if isinstance(val, str):
                return val.strip()
            if isinstance(val, list):
                for item in val:
                    a = str(item).strip()
                    if self._app_has_any_config(show_dir, dept, a):
                        return a

        fallback = show_cfg.get("default_app")
        return str(fallback).strip() if fallback else ""

    def build(self, show_code: str, req: LaunchRequest, dept: str = "") -> Tuple[List[str], Optional[str], Dict[str, str]]:
        show_dir = self._show_dir(show_code)
        show_cfg = self.load_show_cfg(show_dir)
        print(show_cfg, '>>>>1', req)
        # Resolve app name: explicit > dept default(s) > show default
        app = (req.app or "").strip()
        dept_key = (dept or "").strip()
        if not app:
            app = self._resolve_default_app(show_code, show_dir, show_cfg, dept_key)
        if not app:
            raise LauncherError(
                f"No app specified. Pass --app or set default_app/default_apps_by_dept in show.json for show '{show_code.upper()}'."
            )

        ctx = Context(
            config_root=self.config_root,
            show_code=show_code.upper(),
            show_dir=show_dir,
            dept=dept,
            user=os.environ.get("USERNAME") or os.environ.get("USER") or "unknown",
            platform=platform_key(),
        )

        tokens = default_tokens(ctx.show_code, str(ctx.show_dir), ctx.dept)
        # --- Ensure core tokens exist even if env vars aren't set ---
        tokens.setdefault("CONFIG_ROOT", str(ctx.config_root))
        tokens.setdefault("APPLAUNCHER_CONFIG_ROOT", str(ctx.config_root))

        # avoid unresolved ${MAYA_SCRIPT_PATH}/${PYTHONPATH} if not set in OS
        tokens.setdefault("MAYA_SCRIPT_PATH", os.environ.get("MAYA_SCRIPT_PATH", ""))
        tokens.setdefault("PYTHONPATH", os.environ.get("PYTHONPATH", ""))

        # allow ${PATH}, ${MAYA_SCRIPT_PATH}, ${PYTHONPATH} etc. in config values
        for k, v in os.environ.items():
            tokens.setdefault(k.upper(), str(v))
        tokens["PROJECT_DIR"] = req.project_dir or ""
        tokens["FILE"] = req.file_to_open or ""

        tokens.update({k.upper(): str(v) for k, v in (req.extra_tokens or {}).items()})

        app_cfg = self.load_app_cfg(show_dir, app, dept)
        print(show_dir, app, dept, app_cfg)
        plugin_name = (app_cfg.get("plugin") or req.app).strip()
        print(plugin_name)
        plugin_cls = get_app_class(plugin_name)
        plugin = plugin_cls()

        env = plugin.build_env(ctx, req, app_cfg, show_cfg, self.global_cfg, tokens)
        spec = plugin.build_command(ctx, req, app_cfg, show_cfg, self.global_cfg, tokens)

        exe = expand(spec.exe, tokens)
        args = expand_list(spec.args, tokens)
        workdir = expand(spec.workdir, tokens) if spec.workdir else None

        if not exe:
            raise LauncherError(f"Executable resolved empty for app '{req.app}'")

        cmd = [exe] + [a for a in args if str(a).strip()]
        return cmd, workdir, env

    def launch(self, show_code: str, req: LaunchRequest, dept: str = "") -> subprocess.Popen:
        cmd, workdir, env = self.build(show_code, req, dept=dept)
        if self.debug:
            print("WORKDIR:", workdir or "<inherit>")
            print("CMD:", cmd)
        return subprocess.Popen(cmd, env=env, cwd=workdir or None)

    def load_global_app_cfg(self, app: str) -> Dict[str, Any]:
        return try_read_json(self.config_root / "config" / "apps" / f"{app}.json") or {}

