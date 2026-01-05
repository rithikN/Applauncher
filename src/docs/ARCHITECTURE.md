# 🏗 AppLauncher Architecture

This document explains **how AppLauncher is structured, how data flows through it, and why key design decisions were made**.

It is intended for:
- Pipeline TDs
- Tools developers
- Technical supervisors
- Future maintainers of this repo

---

## 🎯 Purpose of AppLauncher

AppLauncher has **one job**:

> **Launch the correct application with the correct context.**

It deliberately does **not**:
- manage tasks
- track assets
- publish data
- enforce pipeline rules

Those belong to the pipeline, not the launcher.

---

## 🧠 High-Level Overview

```
                +-------------------+
                |   User / Shell    |
                |  (PowerShell /    |
                |   CMD / Bash)     |
                +---------+---------+
                          |
                          v
                +-------------------+
                | CLI (argparse)    |
                |-------------------|
                | - parse arguments |
                | - validate input  |
                | - select command  |
                +---------+---------+
                          |
                          v
                +-------------------------------+
                |        LauncherEngine         |
                |        (Orchestrator)         |
                |-------------------------------|
                | - read global.json            |
                | - resolve show source         |
                | - load show config            |
                | - load app + dept config      |
                | - deep-merge configs          |
                | - build Context               |
                | - build token dictionary      |
                | - select launcher plugin      |
                +---------------+---------------+
                                |
                                v
                +-------------------------------+
                |         App Plugin            |
                |   (maya2024 / generic / …)    |
                |-------------------------------|
                | - resolve executable          |
                | - construct argument list     |
                | - app-specific conditionals   |
                | - return CommandSpec          |
                +---------------+---------------+
                                |
                                v
                +-------------------------------+
                |       Token Expansion         |
                |-------------------------------|
                | - ${SHOW}                     |
                | - ${DEPT}                     |
                | - ${PROJECT_DIR}              |
                | - ${FILE}                     |
                | - inherited OS env vars       |
                +---------------+---------------+
                                |
                                v
                +-------------------------------+
                |     subprocess.Popen          |
                |-------------------------------|
                | - launch external process     |
                | - pass env + working dir      |
                | - no further lifecycle mgmt   |
                +-------------------------------+
```
---

## 🧩 Core Components

### 1. CLI (`launcher_framework/cli.py`)

Responsibilities:
- Parse user arguments
- Validate required inputs
- Dispatch to `LauncherEngine`

The CLI:
- contains **no pipeline logic**
- contains **no app-specific logic**

It only expresses **user intent**.

***

### 2. LauncherEngine (Orchestrator)

File: *launcher_framework/core/engine.py*

This is the **heart of the system**.

Responsibilities:
- Read global config
- Resolve show directory
- Load show and app configs
- Build token dictionary
- Select the correct plugin
- Build environment
- Build command
- Launch the process

The engine **never knows how Maya or Nuke work**.

***

### 3. Configuration System

#### Config Types and Merge Order (important)
```
config/global.json
        ↓
show_config/<SHOW>/show.json
        ↓
show_config/<SHOW>/apps/<APP>.json
        ↓
show_config/<SHOW>/departments/<DEPT>/apps/<APP>.json
```
Later layers **override earlier ones** using deep merge.

This allows:
- minimal duplication
- clean department overrides
- predictable behavior

***

### 4. Show Providers

File: *launcher_framework/core/providers.py*

AppLauncher supports **multiple show sources**.

#### Folder Provider (default)
```
show_config/
├─ _TEMPLATE/
├─ HLD/
├─ ABC/
```

- Local filesystem
- Simple
- Offline-friendly
- Ideal for small studios

#### Kitsu Provider (optional)

- Reads projects from Kitsu via `gazu`
- Still creates local folders
- Kitsu = source of truth
- Filesystem = execution layer

This hybrid approach keeps launch fast and reliable.

---

### 5. Token System

File: *launcher_framework/core/tokens.py*

Tokens are resolved **at runtime**.

Example:
```
${SHOW} → HLD
${DEPT} → anim
${PROJECT_DIR} → Z:/Shows/HLD/work
${FILE} → shot01.ma
```
Tokens can be used in:
- executable paths
- command arguments
- environment variables
- working directories

All existing OS environment variables are also available as tokens.

---

### 6. Plugin System
Files: `launcher_framework/core/registry.py`  
        `launcher_framework/plugins/`

Plugins define **how a specific app is launched**.

#### **Why plugins exist**

Some apps require logic:
- conditional arguments
- project flags
- file handling
- special env setup

This logic **does not belong in JSON**.

#### Plugin responsibilities

- Select executable per platform
- Build argument list
- Optionally modify behavior based on request

Plugins do **not**:
- load configs
- resolve shows
- spawn processes directly

---

## 🧪 Execution Flow (Concrete Example)

Command:
```powershell
python -m launcher_framework run --show HLD --app maya2024 --dept anim --file shot01.ma
```

flowchart TD
    A["CLI parses args"] --> B["Engine resolves show HLD"]
    B --> C["Tokens are built"]
    C --> D["App config is loaded and merged"]
    D --> E["maya2024 plugin selected"]
    E --> F["Environment is constructed"]
    F --> G["Command is expanded"]
    G --> H["Maya is launched to md"]
    
    style A fill:#e1f5fe
    style H fill:#c8e6c9
---

## 🧯 Error Handling Philosophy

- Errors are user-facing
- Messages are explicit
- No silent failures

Example:
```rust
No launcher plugin registered for app 'maya2022'
```
---

## 🚫 What This Tool Will Never Do

- To protect long-term stability, AppLauncher will not:
- manage assets
- enforce naming conventions
- talk to ShotGrid tasks
- perform publishes
- modify workfiles
---

## 🧠 Why This Architecture Scales

~~- New shows require no code
- New apps usually require no plugins
- Configs stay readable
- Logic remains isolated
- Debugging is straightforward
- This keeps the launcher usable for:
  - 5 artists
  - 50 artists
  - 500 artists~~
---

## 🏁 Final Thought

A launcher should be:
- boring
- predictable
- reliable

If it becomes complex, the complexity belongs elsewhere.


