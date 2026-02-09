import os
import sys
import traceback
from pathlib import Path
import importlib.util

import maya.cmds as cmds
import maya.mel as mel


# Keep a single window instance
_PUBLISHER_WIN = None
_SAVE_VERSION_WIN = None
_SCENE_LOADER_WIN = None

def _main():
    try:
        return mel.eval("$tmp=$gMainWindow")
    except Exception:
        return "MayaWindow"


def _pipeline_core_paths():
    p = os.getenv("PIPELINE_CORE", "").strip()
    if not p:
        cmds.warning("PIPELINE_CORE env var is not set.")
        return None, None

    root = Path(os.path.normpath(p))
    src = root if (root / "publisher").exists() else (root / "src")
    maya_scripts = src / "scripts" / "maya"
    return src, maya_scripts


def _ensure_pipeline_paths_on_syspath() -> bool:
    src, maya_scripts = _pipeline_core_paths()
    if not src or not src.exists():
        cmds.warning(f"PIPELINE_CORE src path does not exist: {src}")
        return False

    for p in (src, maya_scripts):
        if p and p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    return True


def launch_publisher(*_):
    """
    Menu callback: opens Publisher UI.
    """
    global _PUBLISHER_WIN

    if not _ensure_pipeline_paths_on_syspath():
        return

    try:
        # Import here (after sys.path is fixed)
        from publisher.ui.publisher_ui import PublisherUI

        # Close previous instance if exists
        try:
            if _PUBLISHER_WIN is not None:
                _PUBLISHER_WIN.close()
                _PUBLISHER_WIN.deleteLater()
        except Exception:
            pass

        _PUBLISHER_WIN = PublisherUI()
        _PUBLISHER_WIN.show()

    except Exception as exc:
        cmds.warning(f"Failed to launch Publisher UI: {exc}")
        traceback.print_exc()


def launch_scene_loader(*_):
    """
    Menu callback: opens Scene Loader UI (pipeline_core/scene_loader).
    """
    global _SCENE_LOADER_WIN

    if not _ensure_pipeline_paths_on_syspath():
        return

    try:
        # If your package exposes `show` in scene_loader/__init__.py
        # then this will work:
        import scene_loader

        # Close previous instance if exists
        try:
            if _SCENE_LOADER_WIN is not None:
                _SCENE_LOADER_WIN.close()
                _SCENE_LOADER_WIN.deleteLater()
        except Exception:
            pass

        # Prefer scene_loader.show() if you implemented it
        if hasattr(scene_loader, "show"):
            _SCENE_LOADER_WIN = scene_loader.show(parent=None)
        else:
            # Fallback if you didn't export show in __init__.py
            from scene_loader.launcher import show
            _SCENE_LOADER_WIN = show(parent=None)

    except Exception as exc:
        cmds.warning(f"Failed to launch Scene Loader UI: {exc}")
        traceback.print_exc()


def launch_save_version(*_):
    """Menu callback: opens the Version Save Tool UI."""
    global _SAVE_VERSION_WIN

    if not _ensure_pipeline_paths_on_syspath():
        return

    try:
        # Optional (dev): reload so changes reflect without restarting Maya
        import pipeline_context.ui.save_dialog as save_dialog
        import importlib
        importlib.reload(save_dialog)

        _SAVE_VERSION_WIN = save_dialog.show()

    except Exception as exc:
        cmds.warning(f"Failed to launch Save Version: {exc}")
        traceback.print_exc()


def launch_file_texture_manager(*_):
    """
    Menu callback: launches FileTextureManager.mel
    """
    try:
        import maya.mel as mel

        # Most of the time Maya autoloads FileTextureManager.mel if it's on MAYA_SCRIPT_PATH
        try:
            mel.eval("FileTextureManager;")
            return
        except Exception:
            # Fallback: force rehash + source
            mel.eval('rehash; source "FileTextureManager.mel"; FileTextureManager;')

    except Exception as exc:
        import maya.cmds as cmds
        import traceback
        cmds.warning(f"Failed to launch FileTextureManager: {exc}")
        traceback.print_exc()


def launch_comet_rename(*_):
    """
    Menu callback: launches cometRename.mel
    """
    try:
        import maya.mel as mel

        # Most of the time Maya autoloads cometRename.mel if it's on MAYA_SCRIPT_PATH
        try:
            mel.eval("cometRename;")
            return
        except Exception:
            # Fallback: force rehash + source
            mel.eval('rehash; source "cometRename.mel"; cometRename;')

    except Exception as exc:
        import maya.cmds as cmds
        import traceback
        cmds.warning(f"Failed to launch cometRename: {exc}")
        traceback.print_exc()


def launch_model_checker(*_):
    """
    Menu callback: opens modelChecker UI.
    Expects: from modelChecker import modelChecker_UI
             modelChecker_UI.UI.show_UI()
    """
    import maya.cmds as cmds
    import traceback

    try:
        from modelChecker import modelChecker_UI

        # optional dev: reload to pick up changes without restart
        import importlib
        importlib.reload(modelChecker_UI)

        modelChecker_UI.UI.show_UI()

    except Exception as exc:
        cmds.warning(f"Failed to launch Model Checker: {exc}")
        traceback.print_exc()


def build():
    show = os.getenv("SHOW", "").strip().lower()
    show_dir = os.getenv("SHOW_DIR", "").strip()

    # Rebuild menu cleanly
    if cmds.menu("studio_tools", q=True, ex=True):
        cmds.deleteUI("studio_tools")

    root = cmds.menu("studio_tools", l="Studio Tools", parent=_main())

    cmds.menuItem(
        l="Reload Menus",
        c=lambda *_: _reload_and_rebuild(),
        p=root,
    )

    cmds.menuItem(divider=True, p=root)

    # ---- Pipeline Core tools ----
    cmds.menuItem(
        l="Save Version",
        ann="Save as any or next version tool",
        c=launch_save_version,
        p=root,
    )

    cmds.menuItem(
        l="Publisher",
        ann="Open the Publisher UI (pipeline_core/publisher)",
        c=launch_publisher,
        p=root,
    )

    cmds.menuItem(
        l="Scene Loader",
        ann="Open the Scene Loader UI (pipeline_core/scene_loader)",
        c=launch_scene_loader,
        p=root,
    )

    cmds.menuItem(divider=True, p=root)

    # Optional: a dev-friendly reload publisher entry
    cmds.menuItem(
        l="Reload Publisher (dev)",
        ann="Reload publisher modules (best-effort) then open UI",
        c=lambda *_: _reload_publisher_and_launch(),
        p=root,
    )


    cmds.menuItem(
        l="Reload Scene Loader (dev)",
        ann="Reload scene_loader modules (best-effort) then open UI",
        c=lambda *_: _reload_scene_loader_and_launch(),
        p=root,
    )

    cmds.menuItem(divider=True, p=root)

    cmds.menuItem(
        l="File Texture Manager",
        ann="Open FileTextureManager (MEL) for texture path management",
        c=launch_file_texture_manager,
        p=root,  # your Studio Tools menu parent
    )

    cmds.menuItem(
        l="Comet Rename",
        ann="Open cometRename (MEL) renaming utility",
        c=launch_comet_rename,
        p=root,
    )

    cmds.menuItem(
        l="Model Checker",
        ann="Open modelChecker UI",
        c=launch_model_checker,
        p=root,
    )

    cmds.menuItem(divider=True, p=root)

    # ---- show additions (optional) ----
    if show_dir:
        p = Path(show_dir) / "startup" / "maya" / "scripts" / "show_menu.py"
        if p.exists():
            spec = importlib.util.spec_from_file_location(f"show_menu_{show}", str(p))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)  # type: ignore
            if hasattr(mod, "extend"):
                mod.extend(root)


def _reload_and_rebuild():
    import importlib
    import menu  # this module

    importlib.reload(menu)
    menu.build()


def _reload_publisher_and_launch():
    """
    Best-effort reload for dev iteration.
    NOTE: Python reload isn't perfect with PySide/Maya, but this helps while developing.
    """
    if not _ensure_pipeline_paths_on_syspath():
        return

    try:
        import importlib

        # Reload in a safe-ish order (ui last)
        import publisher
        import publisher.core.context
        import publisher.core.config_loader
        import publisher.core.collector
        import publisher.core.executor
        import publisher.ui.publisher_ui

        importlib.reload(publisher.core.context)
        importlib.reload(publisher.core.config_loader)
        importlib.reload(publisher.core.collector)
        importlib.reload(publisher.core.executor)
        importlib.reload(publisher.ui.publisher_ui)

    except Exception:
        traceback.print_exc()

    launch_publisher()


def _reload_scene_loader_and_launch():
    """
    Best-effort reload for dev iteration.
    """
    if not _ensure_pipeline_paths_on_syspath():
        return

    try:
        import importlib

        import scene_loader
        # If you have these modules; adjust to your actual structure
        import scene_loader.api
        import scene_loader.maya_ops
        import scene_loader.ui
        import scene_loader.launcher

        importlib.reload(scene_loader.api)
        importlib.reload(scene_loader.maya_ops)
        importlib.reload(scene_loader.ui)
        importlib.reload(scene_loader.launcher)
        importlib.reload(scene_loader)

    except Exception:
        traceback.print_exc()

    launch_scene_loader()
