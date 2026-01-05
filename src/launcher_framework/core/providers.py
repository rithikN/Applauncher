from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Protocol, Optional

from .errors import LauncherError


@dataclass(frozen=True)
class ShowInfo:
    code: str
    name: str
    source: str = "folder"


class ShowProvider(Protocol):
    def list_shows(self, show_config_dir: Path) -> List[ShowInfo]:
        ...

    def ensure_show_dir(self, show_config_dir: Path, show_code: str) -> Path:
        ...


class FolderShowProvider:
    def list_shows(self, show_config_dir: Path) -> List[ShowInfo]:
        if not show_config_dir.exists():
            return []
        out: List[ShowInfo] = []
        for p in sorted(show_config_dir.iterdir()):
            if p.is_dir() and not p.name.startswith(".") and p.name != "_TEMPLATE":
                out.append(ShowInfo(code=p.name.upper(), name=p.name.upper(), source="folder"))
        return out

    def ensure_show_dir(self, show_config_dir: Path, show_code: str) -> Path:
        show_code = show_code.upper().strip()
        dst = show_config_dir / show_code
        if dst.exists():
            return dst

        templ = show_config_dir / "_TEMPLATE"
        if templ.exists():
            import shutil
            shutil.copytree(templ, dst)
            return dst

        raise LauncherError(f"Show '{show_code}' does not exist and no _TEMPLATE found.")


class KitsuShowProvider:
    """Optional provider. Requires `gazu` in the Python env and KITSU_* env vars."""

    def _connect(self):
        import os
        try:
            import gazu  # type: ignore
        except Exception as exc:
            raise LauncherError("Kitsu provider requires 'gazu' installed in this Python environment.") from exc

        host = os.getenv("KITSU_HOST", "").strip()
        email = os.getenv("KITSU_EMAIL", "").strip()
        password = os.getenv("KITSU_PASSWORD", "").strip()
        if not host or not email or not password:
            raise LauncherError("KITSU_HOST/KITSU_EMAIL/KITSU_PASSWORD must be set for kitsu mode.")

        if not host.endswith("/api"):
            host = host.rstrip("/") + "/api"

        gazu.set_host(host)
        gazu.log_in(email, password)
        return gazu

    def list_shows(self, show_config_dir: Path) -> List[ShowInfo]:
        gazu = self._connect()
        import os
        only_open = os.getenv("KITSU_ONLY_OPEN", "1").strip() not in ("0", "false", "False")
        projects = gazu.project.all_open_projects() if only_open else gazu.project.all_projects()

        out: List[ShowInfo] = []
        for prj in projects:
            name = (prj.get("name") or "").strip()
            code = (prj.get("code") or "").strip()
            if not code:
                code = "".join(c for c in name.upper() if c.isalnum())[:8] or "SHOW"
            out.append(ShowInfo(code=code.upper(), name=name or code.upper(), source="kitsu"))
        return out

    def ensure_show_dir(self, show_config_dir: Path, show_code: str) -> Path:
        return FolderShowProvider().ensure_show_dir(show_config_dir, show_code)


def provider_from(mode: Optional[str]):
    m = (mode or "folder").lower().strip()
    if m == "kitsu":
        return KitsuShowProvider()
    return FolderShowProvider()
