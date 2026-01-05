from __future__ import annotations

from typing import Any, Dict

from ..core.engine import BaseAppLauncher
from ..core.types import Context, LaunchRequest, CommandSpec
from ..core.errors import LauncherError
from ..core.registry import register_app


@register_app("maya2024")
class Maya2024Launcher(BaseAppLauncher):
    def build_command(self, ctx, req, app_cfg, show_cfg, global_cfg, tokens):
        exe_cfg = app_cfg.get("exe")
        exe = exe_cfg.get(ctx.platform) if isinstance(exe_cfg, dict) else exe_cfg
        if not exe:
            raise LauncherError("Maya2024: missing exe config")

        args = [str(x) for x in (app_cfg.get("args") or [])]

        # Only add -proj if caller provided a project dir
        if req.project_dir:
            args += ["-proj", "${PROJECT_DIR}"]

        # Auto-open file if provided
        if req.file_to_open and not any("${FILE}" in a for a in args):
            args.append("${FILE}")

        workdir = app_cfg.get("workdir")
        return CommandSpec(exe=str(exe), args=args, workdir=str(workdir) if workdir else None)
