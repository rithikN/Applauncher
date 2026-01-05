# 🤝 Contributing to AppLauncher

This document defines **how to safely extend and maintain AppLauncher**.

It exists to protect:
- long-term stability
- clear separation of concerns
- predictable behavior for artists

If you are unsure whether a change belongs here, **read this first**.

---

## 🎯 Core Design Contract (Non-Negotiable)

AppLauncher has **one responsibility**:

> Launch an application with the correct context.

It must **never**:
- manage tasks
- track assets
- publish data
- enforce naming conventions
- talk to ShotGrid / Kitsu tasks
- modify or create workfiles

If your change crosses this boundary, it does **not** belong here.

---

## 🧠 Contribution Philosophy

- Prefer **configuration over code**
- Prefer **explicit behavior over magic**
- Prefer **boring solutions over clever ones**
- Prefer **failure with a clear error** over silent success

---

## 📁 Where Changes Belong

| Change Type | Location |
|-----------|---------|
| Global defaults | `config/global.json` |
| Show-specific behavior | `show_config/<SHOW>/show.json` |
| App configuration | `show_config/<SHOW>/apps/<APP>.json` |
| Department overrides | `show_config/<SHOW>/departments/<DEPT>/apps/<APP>.json` |
| App-specific logic | `launcher_framework/plugins/` |
| Core orchestration | `launcher_framework/core/` |

---

## ⚙ Configuration Rules

### ✅ Allowed
- Environment variable injection
- Token expansion
- Platform-specific executable paths
- Department-level overrides

### ❌ Not Allowed
- Pipeline rules
- Task logic
- Asset metadata
- Shot naming validation
- Versioning logic

If JSON becomes complex, **you probably need a plugin**.

---

## 🔌 Adding a New Plugin

Add a plugin **only when required**.

### Valid reasons
- Conditional arguments
- App-specific flags
- Project/file handling logic

### Invalid reasons
- Different executable paths
- Different environment variables
- Department behavior

---

### Plugin Template

```python
from launcher_framework.core.engine import BaseAppLauncher
from launcher_framework.core.registry import register_app
from launcher_framework.core.types import CommandSpec

@register_app("newapp")
class NewAppLauncher(BaseAppLauncher):

    def build_command(self, ctx, req, app_cfg, show_cfg, global_cfg, tokens):
        exe = app_cfg["exe"][ctx.platform]
        args = app_cfg.get("args", [])

        if req.file_to_open:
            args.append("${FILE}")

        return CommandSpec(exe=exe, args=args)
```
Plugins:
- must return CommandSpec
- must not call subprocess
- must not read files directly
- must not modify configs
---

## 🧪 Testing Requirements
Every change **must be validated** using:
```powershell
launcher_framework run --show HLD --app maya2024 --dry-run

```
Verify:
- executable path
- arguments
- working directory
- environment overrides

Never commit untested changes.

---

## 🧯 Error Handling Rules
- All errors must be user-facing
- Error messages must explain what failed and why
- Never swallow exceptions
- Never silently fallback
- Example of a good error:
- No launcher plugin registered for app 'maya2022'
---

## 🚫 Anti-Patterns (Do NOT Do These)
- ❌ Hardcode studio paths in Python
- ❌ Embed show logic in plugins
- ❌ Add task/asset concepts
- ❌ Add UI state or persistence
- ❌ Add side effects at import time

If you need these, build a separate pipeline layer.

---
## 🧠 Mental Model for Contributors
Think of AppLauncher as:
- A deterministic, stateless function
- Input: context + config
- Output: launched application
Anything outside this model is out of scope.

---
## ✅ Code Style Guidelines
- Python 3.x
- Clear function names
- Explicit variable names
- Minimal abstraction
- Prefer clarity over DRY
---

## 🏁 Final Rule
If a change makes AppLauncher feel smart, it’s probably wrong.
Keep it:
- boring
- predictable
- reliable