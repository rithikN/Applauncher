# 🎨 Artist Onboarding – AppLauncher

Welcome!  
This document explains **how artists should launch applications** using AppLauncher.

You do **not** need to understand how the pipeline works internally.

---

## ❓ What is AppLauncher?

AppLauncher is the **official way to open Maya, Nuke, Houdini, and other tools** for a show.

It automatically:
- sets the correct project paths
- loads show-specific tools
- loads department-specific tools
- applies the correct environment

👉 **Always use AppLauncher.**  
Do **not** open DCCs directly from the Start Menu or desktop.

---

## ▶️ Launching an Application

### Launch Maya for a show
```powershell
python -m launcher_framework run --show HLD --app maya2024
```
This will:
- open Maya
- load the HLD show environment
- load show startup scripts
---

## 📂 Opening a Shot or File

To open a specific file directly:
```powershell
launcher_framework run --show HLD --app maya2024 --file "path/to/shot.ma"
```
Example:
```powershell
launcher_framework run --show HLD --app maya2024 --file "Z:/Shows/HLD/Episodes/EP101/SQ010/SH060/anim.ma"
```
---

## 🏷 Department Launch (Important)

If you work in a specific department (Animation, Lighting, Comp, etc.), launch with --dept.

Example (Animation):
```powershell
launcher_framework run --show HLD --app maya2024 --dept anim
```

This ensures:
- correct tools
- correct shelves
- correct scripts

### ⚠️ If you forget --dept, you may not see your tools.

---

## 🧪 Troubleshooting (Artist-Level)
####  ❌ App does not open
- Check spelling of show and app
- Try again
- If it still fails, contact Pipeline

#### ❌ Tools or shelves missing
- Make sure you used --dept
- Restart using AppLauncher

#### ❌ Wrong project loaded
- Do not set project manually
- Relaunch using AppLauncher
---

## 🚫 What Artists Should NOT Do

- ❌ Launch Maya/Nuke directly
- ❌ Modify launcher configs
- ❌ Hardcode paths
- ❌ Copy startup scripts between shows

**If something is wrong → contact Pipeline.**

---

## ✅ Best Practices

- ✔ Always use AppLauncher
- ✔ Always specify department if applicable
- ✔ Restart via AppLauncher if something looks wrong
---

## 🆘 Getting Help
If you hit an issue, share:
- the exact command you ran
- your show name
- your department

Pipeline will take it from there 👍