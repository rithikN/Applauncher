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
        env = dict(os.environ)
        for layer in (global_cfg.get("env", {}), show_cfg.get("env", {}), app_cfg.get("env", {})):
            if isinstance(layer, dict):
                for k, v in layer.items():
                    env[str(k)] = expand(str(v), tokens)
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

    def build(self, show_code: str, req: LaunchRequest, dept: str = "") -> Tuple[List[str], Optional[str], Dict[str, str]]:
        show_dir = self._show_dir(show_code)
        show_cfg = self.load_show_cfg(show_dir)

        ctx = Context(
            config_root=self.config_root,
            show_code=show_code.upper(),
            show_dir=show_dir,
            dept=dept,
            user=os.environ.get("USERNAME") or os.environ.get("USER") or "unknown",
            platform=platform_key(),
        )

        tokens = default_tokens(ctx.show_code, str(ctx.show_dir), ctx.dept)
        # allow ${PATH}, ${MAYA_SCRIPT_PATH}, ${PYTHONPATH} etc. in config values
        for k, v in os.environ.items():
            tokens.setdefault(k.upper(), str(v))
        tokens["PROJECT_DIR"] = req.project_dir or ""
        tokens["FILE"] = req.file_to_open or ""
        tokens.update({k.upper(): str(v) for k, v in (req.extra_tokens or {}).items()})

        app_cfg = self.load_app_cfg(show_dir, req.app, dept)

        plugin_name = (app_cfg.get("plugin") or req.app).strip()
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

