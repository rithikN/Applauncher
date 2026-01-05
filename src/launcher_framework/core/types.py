from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Context:
    config_root: Path
    show_code: str
    show_dir: Path
    dept: str = ""
    user: str = ""
    platform: str = "windows"  # windows/linux/mac


@dataclass(frozen=True)
class LaunchRequest:
    app: str
    version: str = ""
    file_to_open: str = ""
    project_dir: str = ""
    extra_tokens: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CommandSpec:
    exe: str
    args: List[str] = field(default_factory=list)
    workdir: Optional[str] = None
