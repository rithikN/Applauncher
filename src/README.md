# 🎬 AppLauncher Framework

A **configuration-driven, show-aware DCC application launcher** for CG / VFX studios.

AppLauncher launches Maya, Nuke, Houdini, and internal tools with the **correct show context, environment, and startup configuration**, without hardcoding paths or logic in Python.

This tool is intentionally **simple, scalable, and pipeline-agnostic**.

---

## ✨ Core Principles

- JSON-only configuration (no YAML, no Rez required)
- Show-aware (Folder-based or Kitsu-based)
- Department overrides (anim / lgt / comp, etc.)
- Token expansion (`${SHOW}`, `${PROJECT_DIR}`, `${FILE}`, etc.)
- Plugin-based DCC launch logic
- Cross-platform (Windows / Linux / macOS)
- No pipeline coupling

> **Launcher ≠ Pipeline**  
> This tool launches applications.  
> It does **not** manage tasks, publishes, assets, or versions.

---

## 📦 Key Features

- List available shows
- List applications per show
- Launch apps with show + department context
- Inject environment variables safely
- Auto-open project directories and files
- Dry-run mode for debugging
- Extendable via Python plugins

---

## 🗂 Repository Layout

```
Applauncher/
│
├─ config/
│ └─ global.json # Global env and defaults
│
├─ show_config/
│ ├─ _TEMPLATE/ # Template copied for new shows
│ └─ HLD/
│ ├─ show.json
│ ├─ apps/
│ │ └─ maya2024.json
│ └─ departments/
│ └─ anim/
│ └─ apps/
│ └─ maya2024.json
│
├─ launcher_framework/
│ ├─ cli.py # CLI entry point
│ ├─ core/ # Engine, config, tokens
│ └─ plugins/ # Per-DCC launch logic
│
├─ docs/
│ ├─ ARCHITECTURE.md
│ ├─ ONBOARDING_ARTISTS.md
│ ├─ ONBOARDING_TD.md
│ └─ CONFIG_REFERENCE.md
│
├─ run_launcher.bat # Windows convenience wrapper
├─ README.md
└─ CONTRIBUTING.md
```
---

## 🚀 Quick Start

##### List all shows
```powershell
python -m launcher_framework list-shows
```

##### List apps for a show
```powershell
python -m launcher_framework list-apps --show HLD
```

##### Launch an application
```powershell
python -m launcher_framework run --show HLD --app maya2024
```

##### Launch with project directory and file
```powershell
python -m launcher_framework run `
  --show HLD `
  --app maya2024 `
  --projdir "Z:/Shows/HLD/work" `
  --file "shot01.ma"
```

##### Dry-run (recommended for debugging)
```powershell
python -m launcher_framework run --show HLD --app maya2024 --dry-run
```
> ###### This prints:
> - resolved command
> - working directory
> - environment overrides
---

## Kitsu mode (optional)  
Install `gazu` in your Python env, then set:  
```powershell  
  APPLAUNCHER_SHOW_SOURCE=kitsu  
  KITSU_HOST=https://zou-host  
  KITSU_EMAIL=...  
  KITSU_PASSWORD=...  
```
###### Optional:  
```powershell  
  KITSU_ONLY_OPEN=1  
```
###### Or run with:  
```powershell  
  --show-source kitsu
```

## 🔑 Tokens Available in Configs
| Token               | Description                       |
| ------------------- | --------------------------------- |
| ${SHOW}             | Show code                         |
| ${SHOW_DIR}         | Show config directory             |
| ${DEPT}             | Department                        |
| ${USER}             | OS username                       |
| ${PLATFORM}         | windows / linux / mac             |
| ${PROJECT_DIR}      | Project directory passed from CLI |
| ${FILE}             | File to open                      |
| ${PATH}             | Inherited OS PATH                 |
| ${MAYA_SCRIPT_PATH} | Existing env variable             |
> #### Tokens can be used in:
> - executable paths
> - arguments
> - environment values
>- working directories
---

## 🧠 Design Philosophy
- Declarative configs over code
- Plugins only when logic is required
- Explicit context, no magic
- Easy to debug, easy to extend
- Suitable for small and mid-size studios
- If it feels boring, it’s probably correct.
---

## 📚 Further Documentation
- 📐 Architecture Overview
- 🎨 Artist Onboarding
- 🧠 TD / Pipeline Onboarding
- ⚙ Configuration Reference
- 🤝 Contributing
---

## 🛠 Recommended Next Steps
- Add workfile templates
- Add task/shot context tokens
- Add optional Rez integration
- Add Qt-based launcher UI
- Add CI validation for configs