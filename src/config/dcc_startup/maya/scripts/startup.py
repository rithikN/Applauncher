"""
Global Maya startup runner (studio-wide).

Place this file at:
  config/dcc_startup/maya/scripts/startup.py

This module is designed to be called from the *global* Maya userSetup.py.
It keeps the launcher boring: launcher only sets paths + context env vars.

Config resolution:
  1) Studio default (optional but recommended):
       ${APPLAUNCHER_CONFIG_ROOT}/config/dcc_startup/maya_default.json

  2) Show override (optional):
       ${SHOW_DIR}/startup/maya/startup_config.json

Optional show hook:
  - If present, this module will import and call:
      ${SHOW_DIR}/startup/maya/scripts/show_startup.py
    Supported hook functions:
      - pre(cfg) -> cfg (optional)
      - post(cfg) (optional)

Environment expectations (set by launcher/config):
  - APPLAUNCHER_CONFIG_ROOT  (repo root that contains config/)
  - SHOW_DIR                 (path to show folder, e.g. .../show_config/HLD)
  - SHOW                     (show code)
  - DEPT                     (dept, e.g. anim/comp/tex)
  - START_FRAME / END_FRAME  (optional)

Token expansion:
  Supports ${VAR} tokens using environment variables.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import maya.cmds as cmds

# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------
logger = logging.getLogger("studio.maya.startup")
if not logger.handlers:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("[%(name)s][%(levelname)s] %(message)s"))
    logger.addHandler(h)
logger.setLevel(logging.INFO)

# -----------------------------------------------------------------------------
# Token expansion: ${VAR}
# -----------------------------------------------------------------------------
TOKEN_RE = re.compile(r"\$\{([A-Z0-9_]+)\}")


def _expand_tokens(s: str, env: Dict[str, str]) -> str:
    def _r(m: re.Match) -> str:
        k = m.group(1)
        return env.get(k, m.group(0))
    return TOKEN_RE.sub(_r, s)


def _expand_any(v: Any, env: Dict[str, str]) -> Any:
    if isinstance(v, str):
        return _expand_tokens(v, env)
    if isinstance(v, dict):
        return {str(k): _expand_any(val, env) for k, val in v.items()}
    if isinstance(v, list):
        return [_expand_any(x, env) for x in v]
    return v


# -----------------------------------------------------------------------------
# JSON / merge utils
# -----------------------------------------------------------------------------
def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        logger.warning("Invalid JSON %s: %s", path, exc)
        return {}


def _deep_merge(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merge dicts with sane defaults:
      - dict + dict -> recursive merge
      - list + list -> concatenate (b extends a)
      - otherwise   -> b overrides a
    """
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        elif isinstance(v, list) and isinstance(out.get(k), list):
            out[k] = list(out[k]) + list(v)
        else:
            out[k] = v
    return out


# -----------------------------------------------------------------------------
# Config path resolution
# -----------------------------------------------------------------------------
def _resolve_paths() -> Tuple[Optional[Path], Optional[Path], Optional[Path]]:
    """
    Returns:
      (studio_default_path, show_override_path, show_hook_path)
    """
    root = os.getenv("APPLAUNCHER_CONFIG_ROOT", "").strip()
    show_dir = os.getenv("SHOW_DIR", "").strip()

    studio_default = None
    if root:
        studio_default = Path(root) / "config" / "dcc_startup" / "maya_default.json"

    show_override = None
    show_hook = None
    if show_dir:
        sd = Path(show_dir)
        show_override = sd / "startup" / "maya" / "startup_config.json"
        show_hook = sd / "startup" / "maya" / "scripts" / "show_startup.py"

    return studio_default, show_override, show_hook


def _effective_show_layer(show_cfg_raw: Dict[str, Any], dept: str) -> Dict[str, Any]:
    """
    Supports two show config formats:

    A) Flat:
      {
        "fps": "pal",
        "enable_plugins": [...]
      }

    B) Structured:
      {
        "default": {...},
        "by_dept": {
           "anim": {...},
           "tex": {...}
        }
      }
    """
    if not show_cfg_raw:
        return {}

    if "default" in show_cfg_raw or "by_dept" in show_cfg_raw:
        base = show_cfg_raw.get("default") or {}
        by_dept = show_cfg_raw.get("by_dept") or {}
        dept_layer = {}
        if dept and isinstance(by_dept, dict):
            v = by_dept.get(dept, {})
            if isinstance(v, dict):
                dept_layer = v
        return _deep_merge(base if isinstance(base, dict) else {}, dept_layer)

    # flat
    return show_cfg_raw


def _load_config() -> Dict[str, Any]:
    dept = (os.getenv("DEPT", "") or "").strip().lower()

    studio_p, show_p, _hook_p = _resolve_paths()

    studio_cfg = _read_json(studio_p) if studio_p and studio_p.exists() else {}

    if studio_p and studio_p.exists():
        logger.info("Loaded studio Maya default: %s", studio_p)

    show_raw = _read_json(show_p) if show_p and show_p.exists() else {}
    if show_p and show_p.exists():
        logger.info("Loaded show Maya override: %s", show_p)

    show_layer = _effective_show_layer(show_raw, dept)
    merged = _deep_merge(studio_cfg, show_layer)

    # Expand tokens using environment (uppercased keys)
    env = {k.upper(): str(v) for k, v in os.environ.items()}
    merged = _expand_any(merged, env)

    return merged


# -----------------------------------------------------------------------------
# Startup actions (from contributed logic, production-hardened)
# -----------------------------------------------------------------------------
def _cleanup_unknown_nodes(cfg: Dict[str, Any]) -> None:
    if not cfg.get("cleanup_unknown_nodes", False):
        return
    nodes = cmds.ls(type="unknown") or []
    if nodes:
        try:
            cmds.delete(nodes)
            logger.info("Deleted unknown nodes: %s", nodes)
        except Exception as exc:
            logger.warning("Failed deleting unknown nodes: %s", exc)


def _cleanup_unknown_plugins(cfg: Dict[str, Any]) -> None:
    if not cfg.get("cleanup_unknown_plugins", False):
        return
    plugins = cmds.unknownPlugin(q=True, list=True) or []
    for plugin in plugins:
        try:
            cmds.unknownPlugin(plugin, remove=True)
            logger.info("Removed unknown plugin reference: %s", plugin)
        except Exception as exc:
            logger.warning("Failed to remove unknown plugin %s: %s", plugin, exc)


def _remove_nodes_by_type(cfg: Dict[str, Any]) -> None:
    node_types = cfg.get("remove_node_types", []) or []
    for node_type in node_types:
        nodes = cmds.ls(type=node_type) or []
        for node in nodes:
            try:
                cmds.lockNode(node, lock=False)
                cmds.delete(node)
                logger.info("Deleted node of type '%s': %s", node_type, node)
            except Exception as exc:
                logger.warning("Failed deleting node %s (%s): %s", node, node_type, exc)


def _disable_autoload_plugins(cfg: Dict[str, Any]) -> None:
    black = cfg.get("disable_autoload_plugins", []) or []
    for plg in black:
        try:
            # Query by name; maya may return a path
            plugin_path = cmds.pluginInfo(plg, q=True, path=True)
        except Exception as exc:
            logger.warning("Failed to query plugin '%s': %s", plg, exc)
            continue

        try:
            # Maya accepts either plugin name or path for pluginInfo edit in most cases.
            target = plugin_path or plg
            cmds.pluginInfo(target, e=True, autoload=False)
            logger.info("Disabled autoload for plugin: %s", plg)
        except Exception as exc:
            logger.warning("Failed disabling autoload for %s: %s", plg, exc)


def _enable_plugins(cfg: Dict[str, Any]) -> None:
    plugins = cfg.get("enable_plugins", []) or []
    for plugin in plugins:
        try:
            if not cmds.pluginInfo(plugin, q=True, loaded=True):
                cmds.loadPlugin(plugin)
            cmds.pluginInfo(plugin, e=True, autoload=True)
            logger.info("Enabled plugin (autoload on): %s", plugin)
        except Exception as exc:
            logger.warning("Failed enabling plugin %s: %s", plugin, exc)


def _set_fps(cfg: Dict[str, Any]) -> None:
    fps = cfg.get("fps")
    if not fps:
        return
    try:
        cmds.currentUnit(time=str(fps))
        logger.info("Set Maya FPS/time unit: %s", fps)
    except Exception as exc:
        logger.warning("Failed setting FPS '%s': %s", fps, exc)


def _set_frame_range(cfg: Dict[str, Any]) -> None:
    fr = cfg.get("frame_range") or {}

    # If frame_range is absent, we still allow env-driven behavior (common studio pattern).
    # But you can disable it explicitly with: {"frame_range": {"enabled": false}}
    if isinstance(fr, dict) and fr.get("enabled") is False:
        return

    start_env = "START_FRAME"
    end_env = "END_FRAME"
    set_ct = True

    if isinstance(fr, dict) and fr:
        start_env = str(fr.get("start_env") or start_env)
        end_env = str(fr.get("end_env") or end_env)
        set_ct = bool(fr.get("set_current_time_to_start", set_ct))

    start = os.getenv(start_env, "").strip()
    end = os.getenv(end_env, "").strip()

    if not (start and end):
        logger.info("%s/%s not set; skipping frame range.", start_env, end_env)
        return

    try:
        s = int(start)
        e = int(end)
        cmds.playbackOptions(min=s, max=e)
        # Optional: also set animation range if you want
        # cmds.playbackOptions(animationStartTime=s, animationEndTime=e)

        if set_ct:
            cmds.currentTime(s)

        logger.info("Frame range set: %s - %s", s, e)
    except Exception as exc:
        logger.warning("Failed setting frame range: %s", exc)


def _set_ocio(cfg: Dict[str, Any]) -> None:
    ocio = cfg.get("ocio") or {}

    # allow disabling:
    # "ocio": {"enabled": false}
    if isinstance(ocio, dict) and ocio.get("enabled") is False:
        return

    if isinstance(ocio, str):
        ocio_path = ocio
    else:
        ocio_path = ocio.get("config_path") if isinstance(ocio, dict) else None

    if not ocio_path:
        return

    if "${" in str(ocio_path):
        logger.warning("OCIO config path contains unresolved token(s): %s", ocio_path)

    p = Path(str(ocio_path))
    if not p.exists():
        logger.warning("OCIO config does not exist: %s", p)
        return

    try:
        os.environ["OCIO"] = str(p)
        # Maya prefers forward slashes in configFilePath
        cmds.colorManagementPrefs(e=True, configFilePath=str(p).replace(os.path.sep, "/"))
        logger.info("OCIO set to: %s", p)
    except Exception as exc:
        logger.warning("Failed setting OCIO: %s", exc)


def _set_scene_attributes(cfg: Dict[str, Any]) -> None:
    attrs = cfg.get("set_scene_attributes") or {}
    if not isinstance(attrs, dict) or not attrs:
        return

    for attr, value in attrs.items():
        try:
            if isinstance(value, str):
                cmds.setAttr(attr, value, type="string")
            else:
                cmds.setAttr(attr, value)
            logger.info("Set attr %s = %s", attr, value)
        except Exception as exc:
            logger.warning("Failed setAttr %s=%s: %s", attr, value, exc)


def _report(cfg: Dict[str, Any]) -> None:
    """
    Print a clear report of what actions are enabled and key config values.
    """
    logger.info("---- Startup action report ----")

    logger.info("cleanup_unknown_nodes=%s", bool(cfg.get("cleanup_unknown_nodes", False)))
    logger.info("cleanup_unknown_plugins=%s", bool(cfg.get("cleanup_unknown_plugins", False)))

    logger.info("remove_node_types=%s", cfg.get("remove_node_types") or [])
    logger.info("disable_autoload_plugins=%s", cfg.get("disable_autoload_plugins") or [])
    logger.info("enable_plugins=%s", cfg.get("enable_plugins") or [])

    logger.info("fps=%s", cfg.get("fps"))

    fr = cfg.get("frame_range")
    logger.info("frame_range=%s", fr if fr is not None else "<not set>")

    ocio = cfg.get("ocio")
    logger.info("ocio=%s", ocio if ocio is not None else "<not set>")

    attrs = cfg.get("set_scene_attributes") or {}
    if isinstance(attrs, dict):
        logger.info("set_scene_attributes keys=%s", list(attrs.keys()))
    else:
        logger.info("set_scene_attributes=<invalid type %s>", type(attrs).__name__)

    logger.info("---- End report ----")



def _apply(cfg: Dict[str, Any]) -> None:
    """
    Apply all configured startup processes in a stable order.
    """
    steps = [
        ("cleanup_unknown_nodes", _cleanup_unknown_nodes),
        ("cleanup_unknown_plugins", _cleanup_unknown_plugins),
        ("remove_nodes_by_type", _remove_nodes_by_type),
        ("disable_autoload_plugins", _disable_autoload_plugins),
        ("enable_plugins", _enable_plugins),
        ("set_fps", _set_fps),
        ("set_frame_range", _set_frame_range),
        ("set_ocio", _set_ocio),
        ("set_scene_attributes", _set_scene_attributes),
    ]

    for name, fn in steps:
        try:
            logger.info("[RUN] %s", name)
            fn(cfg)
            logger.info("[DONE] %s", name)
        except Exception as exc:
            logger.warning("[FAIL] %s: %s", name, exc)


# -----------------------------------------------------------------------------
# Optional show hook loader
# -----------------------------------------------------------------------------
def _load_show_hook(path: Path):
    """
    Returns imported module or None.
    """
    if not path.exists():
        return None
    try:
        show = (os.getenv("SHOW", "") or "show").strip().lower()
        spec = importlib.util.spec_from_file_location(f"show_startup_{show}", str(path))
        if not spec or not spec.loader:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)  # type: ignore[attr-defined]
        logger.info("Loaded show hook: %s", path)
        return mod
    except Exception as exc:
        logger.warning("Failed loading show hook %s: %s", path, exc)
        return None


# -----------------------------------------------------------------------------
# Public entrypoint
# -----------------------------------------------------------------------------
def run() -> None:

    is_batch = False
    try:
        is_batch = cmds.about(batch=True)
    except Exception:
        try:
            import maya.OpenMaya as OM
            _is_batch = OM.MGlobal.mayaState() == OM.MGlobal.kBatch
        except Exception:
            pass

    # ToDo: If in batch mode, segregate processes that aren't needed or cause errors, and use _is_batch condition
    # if is_batch:
    #     logger.info("Batch mode: skipping interactive cleanup/plugin/menu steps.")
    #     return

    show = os.getenv("SHOW", "").strip()
    dept = (os.getenv("DEPT", "") or "").strip().lower()
    show_dir = os.getenv("SHOW_DIR", "").strip()

    logger.info("Maya startup begin (SHOW=%s DEPT=%s)", show or "-", dept or "-")

    cfg = _load_config()
    if not cfg:
        logger.info("No startup config resolved; nothing to do.")
        return

    # Optional show hook
    _studio_p, _show_p, hook_p = _resolve_paths()
    hook = _load_show_hook(hook_p) if hook_p else None

    if hook and hasattr(hook, "pre"):
        try:
            new_cfg = hook.pre(cfg)  # type: ignore[attr-defined]
            if isinstance(new_cfg, dict):
                cfg = new_cfg
                logger.info("Show hook pre(cfg) applied.")
        except Exception as exc:
            logger.warning("show_startup.pre failed: %s", exc)

    _report(cfg)
    _apply(cfg)

    if hook and hasattr(hook, "post"):
        try:
            hook.post(cfg)  # type: ignore[attr-defined]
            logger.info("Show hook post(cfg) executed.")
        except Exception as exc:
            logger.warning("show_startup.post failed: %s", exc)

    logger.info("Maya startup completed.")
