from __future__ import annotations

import os
import platform
import re
from typing import Dict, List

TOKEN_RE = re.compile(r"\$\{([A-Z0-9_]+)\}")


def platform_key() -> str:
    s = platform.system().lower()
    if "windows" in s:
        return "windows"
    if "linux" in s:
        return "linux"
    if "darwin" in s or "mac" in s:
        return "mac"
    return s


def default_tokens(show_code: str, show_dir: str, dept: str) -> Dict[str, str]:
    user = os.environ.get("USERNAME") or os.environ.get("USER") or "unknown"
    temp = os.environ.get("TEMP") or os.environ.get("TMP") or ""
    return {
        "SHOW": show_code,
        "SHOW_CODE": show_code,
        "SHOW_DIR": show_dir,
        "DEPT": dept or "",
        "USER": user,
        "TEMP": temp,
        "PLATFORM": platform_key(),
    }


def expand(s: str, tokens: Dict[str, str]) -> str:
    def _r(m: re.Match) -> str:
        k = m.group(1)
        return tokens.get(k, m.group(0))
    return TOKEN_RE.sub(_r, s)


def expand_list(items: List[str], tokens: Dict[str, str]) -> List[str]:
    return [expand(str(x), tokens) for x in items]
