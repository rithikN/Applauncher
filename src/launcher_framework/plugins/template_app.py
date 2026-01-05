from __future__ import annotations

from typing import Any, Dict

from ..core.engine import BaseAppLauncher
from ..core.types import Context, LaunchRequest, CommandSpec
from ..core.errors import LauncherError
from ..core.registry import register_app


@register_app("newapp")
class NewAppLauncher(BaseAppLauncher):
    def build_command(
        self,
        ctx: Context,
        req: LaunchRequest,
        app_cfg: Dict[str, Any],
        show_cfg: Dict[str, Any],
        global_cfg: Dict[str, Any],
        tokens: Dict[str, str],
    ) -> CommandSpec:
        exe_cfg = app_cfg.get("exe")
        exe = exe_cfg.get(ctx.platform) if isinstance(exe_cfg, dict) else exe_cfg
        if not exe:
            raise LauncherError("NewApp: missing exe config")

        args = [str(x) for x in (app_cfg.get("args") or [])]
        return CommandSpec(exe=str(exe), args=args, workdir=app_cfg.get("workdir"))
