# 🧠 TD / Pipeline Onboarding – AppLauncher

This document is for **Pipeline TDs, Tools Developers, and Technical Artists** who will **maintain, extend, or debug** AppLauncher.

If you are an artist, stop here and read `ONBOARDING_ARTISTS.md` instead.

---

## 🎯 What AppLauncher Is (and Is Not)

### AppLauncher IS:
- A DCC launcher
- A context injector
- An environment builder
- A config-driven tool

### AppLauncher IS NOT:
- A task manager
- A publish system
- An asset tracker
- A versioning tool

Keeping this boundary clear is critical for long-term stability.

---

## 🗂 Where to Make Changes

| Change | Location |
|-----|---------|
| Studio-wide defaults | `config/global.json` |
| Show-wide settings | `show_config/<SHOW>/show.json` |
| App configuration | `show_config/<SHOW>/apps/<APP>.json` |
| Department overrides | `show_config/<SHOW>/departments/<DEPT>/apps/<APP>.json` |
| App logic | `launcher_framework/plugins/` |

---

## 🏗 Adding a New Show

### Option 1: Auto-create from template
```powershell
launcher_framework list-apps --show NEWSHOW
```
If _TEMPLATE exists, it will be copied automatically.

### Option 2: Manual
```
show_config/
└─ NEWSHOW/
   ├─ show.json
   ├─ apps/
   └─ departments/
```

Edit show.json:
```json
{
  "name": "New Show Name",
  "env": {
    "SHOW_ROOT": "Z:/Shows/${SHOW}"
  }
}
```
---

## 🎬 Adding a New Application (No Code)

Most apps do not require a new plugin.

Create:
```php-template
show_config/<SHOW>/apps/<APP>.json
```

Example (Nuke):
```json
{
  "plugin": "generic",
  "exe": {
    "windows": "C:/Program Files/Nuke13.2v5/Nuke13.2.exe",
    "linux": "/opt/Nuke13.2/Nuke13.2"
  },
  "args": ["--nukex"],
  "env": {
    "NUKE_PATH": "${SHOW_DIR}/startup/nuke;${NUKE_PATH}"
  }
}
```
---

## 🎭 Adding Department Overrides

Department configs override app configs, not replace them.

Path:
```
show_config/<SHOW>/departments/<DEPT>/apps/<APP>.json
```



Example:
```json
{
  "env": {
    "HLD_DEPT": "anim",
    "MAYA_SCRIPT_PATH": "${SHOW_DIR}/startup/maya/anim;${MAYA_SCRIPT_PATH}"
  }
}
```

Launch:
```powershell
python -m launcher_framework run --show HLD --app maya2024 --dept anim
```
---

## 🔌 When to Write a Plugin

Write a new plugin only if JSON is not enough.

Valid reasons:
- conditional arguments
- project flags (e.g. -proj)
- auto-open files
- app-specific launch quirks

Invalid reasons:
- path differences
- env-only changes
- department logic
---

## 🧩 Plugin Anatomy
```python
@register_app("houdini20")
class Houdini20Launcher(BaseAppLauncher):

    def build_command(self, ctx, req, app_cfg, show_cfg, global_cfg, tokens):
        exe = app_cfg["exe"][ctx.platform]
        args = app_cfg.get("args", [])

        if req.file_to_open:
            args.append("${FILE}")

        return CommandSpec(exe=exe, args=args)
```
Plugins:
- return a CommandSpec
- never spawn processes
- never load configs directly
---

## 🧪 Debugging & Validation
Dry run (always do this first)
```powershell
launcher_framework run --show HLD --app maya2024 --dry-run

```
This shows:
- resolved executable
- final arguments
- environment overrides

Common Errors

| Error| Meaning |
|-----|---------|
| No launcher plugin registered |	Missing or wrong plugin |
| Executable resolved empty | Bad exe config |
| App launches but tools missing |Dept not specified |

---

## 🚫 Anti-Patterns (Do NOT Do This)
- ❌ Hardcode paths in plugins
- ❌ Add pipeline logic to launcher
- ❌ Add task logic to configs
- ❌ Make plugins talk to databases
- ❌ Silence errors

If you need those, build a **pipeline layer on top**, not inside AppLauncher.

---

## 🧠 Mental Model (Important)

Think of AppLauncher as:
- A very smart shortcut
- Nothing more.
---

## ✅ Best Practices

- ✔ Prefer config over code
- ✔ Prefer show configs over global hacks
- ✔ Keep plugins minimal
- ✔ Use clear error messages
- ✔ Document non-obvious behavior
---

## 🏁 Final Advice

` If you’re unsure whether logic belongs here, it probably doesn’t.`
`Keep AppLauncher boring, boring scales.`