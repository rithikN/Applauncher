import os
import sys
import traceback
from pathlib import Path

import maya.cmds as cmds


def _ensure_pipeline_scripts_on_syspath() -> bool:
    """
    Scripts live at:
      PIPELINE_CORE/src/scripts/
    So we need PIPELINE_CORE/src/scripts on sys.path.
    """
    core = os.getenv("PIPELINE_CORE", "").strip()
    if not core:
        cmds.warning("PIPELINE_CORE env var not set. Cannot load HLD tools.")
        return False

    root = Path(os.path.normpath(core))
    # keep your existing detection logic
    src = root if (root / "publisher").exists() else (root / "src")
    scripts_dir = src / "scripts"

    if not scripts_dir.exists():
        cmds.warning(f"pipeline_core scripts path not found: {scripts_dir}")
        return False

    p = str(scripts_dir)
    if p not in sys.path:
        sys.path.insert(0, p)

    return True


def _run_hld_playblast(*_):
    """
    Playblast only:
      - creates mov
      - auto-opens RV
    """
    if not _ensure_pipeline_scripts_on_syspath():
        return

    try:
        import importlib
        import hld_playblast
        importlib.reload(hld_playblast)
        hld_playblast.run()
    except Exception as exc:
        cmds.warning(f"HLD Playblast failed: {exc}")
        traceback.print_exc()


def _run_hld_kitsu_upload(*_):
    """
    Opens Upload UI:
      - choose mov
      - comment
      - status
      - upload to Kitsu
    """
    if not _ensure_pipeline_scripts_on_syspath():
        return

    try:
        import importlib
        import hld_kitsu_upload
        importlib.reload(hld_kitsu_upload)
        hld_kitsu_upload.show_ui()
    except Exception as exc:
        cmds.warning(f"HLD Kitsu Upload failed: {exc}")
        traceback.print_exc()


def extend(root_menu):
    hld = cmds.menuItem(l="HLD", subMenu=True, tearOff=True, p=root_menu)

    cmds.menuItem(
        l="HLD Playblast (Open RV)",
        ann="Final playblast (ProRes) and open in RV",
        c=_run_hld_playblast,
        p=hld,
    )

    cmds.menuItem(
        l="Upload Preview to Kitsu",
        ann="Pick a movie + add comment/status and upload to Kitsu",
        c=_run_hld_kitsu_upload,
        p=hld,
    )