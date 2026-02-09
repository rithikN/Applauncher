import os, sys, traceback
import maya.cmds as cmds
from pathlib import Path

def _pipeline_core_paths():
    """
    Supports PIPELINE_CORE pointing to:
      - pipeline_core (repo root) OR
      - pipeline_core/src (legacy)
    Returns: (src_path, maya_scripts_path)
    """
    pc = os.getenv("PIPELINE_CORE", "").strip()
    if not pc:
        return None, None

    root = Path(pc)

    # If PIPELINE_CORE already points to src (legacy), keep it
    src = root if (root / "publisher").exists() else (root / "src")
    maya_scripts = src / "scripts" / "maya"

    return src, maya_scripts

def _ensure_paths():
    # Add show scripts to sys.path (for show_menu/show_startup)
    show_dir = os.getenv("SHOW_DIR", "").strip()
    if show_dir:
        p = Path(show_dir) / "startup" / "maya" / "scripts"
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    # Add global scripts too
    root = os.getenv("APPLAUNCHER_CONFIG_ROOT", "").strip()
    if root:
        p = Path(root) / "config" / "dcc_startup" / "maya" / "scripts"
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    # Add pipeline_core/src + pipeline maya scripts
    src, maya_scripts = _pipeline_core_paths()
    for p in (src, maya_scripts):
        if p and p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

def _boot():
    _ensure_paths()
    try:
        import startup
        startup.run()
    except Exception as exc:
        print("[MAYA][BOOT] startup failed:", exc)
        traceback.print_exc()

    try:
        import menu
        menu.build()
    except Exception as exc:
        print("[MAYA][BOOT] menu failed:", exc)
        traceback.print_exc()

cmds.evalDeferred(_boot, lowestPriority=True)
