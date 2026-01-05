from __future__ import annotations

import argparse
from pathlib import Path

from .core.engine import LauncherEngine
from .core.types import LaunchRequest
from .plugins import _ensure_plugins_loaded  # noqa: F401


def main(argv=None) -> int:
    p = argparse.ArgumentParser("launcher_framework")
    p.add_argument("--config-root", default=".", help="Folder containing config/ and show_config/")
    p.add_argument("--show-source", default=None, help="folder | kitsu (overrides env APPLAUNCHER_SHOW_SOURCE)")
    p.add_argument("--debug", action="store_true")

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-shows")

    p_apps = sub.add_parser("list-apps")
    p_apps.add_argument("--show", required=True)

    p_run = sub.add_parser("run")
    p_run.add_argument("--show", required=True)
    p_run.add_argument("--app", default="", help="App name (optional if show has defaults)")
    p_run.add_argument("--dept", default="")
    p_run.add_argument("--version", default="")
    p_run.add_argument("--projdir", default="")
    p_run.add_argument("--file", default="")
    p_run.add_argument("--token", action="append", default=[], help="KEY=VALUE (repeatable)")
    p_run.add_argument("--dry-run", action="store_true")

    args = p.parse_args(argv)

    engine = LauncherEngine(Path(args.config_root).resolve(), debug=args.debug, show_source=args.show_source)

    if args.cmd == "list-shows":
        for s in engine.list_shows():
            print(f"{s.code}\t{s.name}\t({s.source})")
        return 0

    if args.cmd == "list-apps":
        for a in engine.list_apps(args.show):
            print(a)
        return 0

    if args.cmd == "run":
        extra = {}
        for t in args.token:
            if "=" not in t:
                raise SystemExit(f"Invalid --token '{t}'. Expected KEY=VALUE.")
            k, v = t.split("=", 1)
            extra[k.strip()] = v.strip()

        req = LaunchRequest(
            app=args.app,
            version=args.version,
            file_to_open=args.file,
            project_dir=args.projdir,
            extra_tokens=extra,
        )

        if args.dry_run:
            cmd, workdir, env = engine.build(args.show, req, dept=args.dept)
            print("WORKDIR:", workdir or "<inherit>")
            print("CMD:", cmd)
            print("ENV_OVERRIDES:")
            import os
            for k in sorted(env.keys()):
                if os.environ.get(k) != env.get(k):
                    print(f"  {k}={env[k]}")
            return 0

        engine.launch(args.show, req, dept=args.dept)
        return 0

    raise SystemExit(2)
