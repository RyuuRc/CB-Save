<div align="center">

<img src="assets/logo.jpeg" alt="CB-Save Logo" width="96" />

# CB-Save

**A lightweight, local-first Clipboard Time Machine for Windows built with Python, PyQt5, and SQLite.**

Automatically saves, deduplicates, and smart-tags everything you copy — URLs, SQL queries, terminal commands, hex colors, JSON blobs, and sensitive secrets — right from your system tray.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt5](https://img.shields.io/badge/UI-PyQt5-41CD52?style=flat-square&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite%20(WAL)-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)

</div>

---

## Key Features

- **Global Hotkey & Instant Auto-Paste** — Press `Ctrl + Alt + V` from anywhere to summon the popup on your active monitor. Hit `Enter` (or double-click) to copy and auto-paste straight back into your previous window without duplicate capture.
- **Smart Auto-Tagging & Deduplication** — Automatically classifies clips as `URL`, `SQL`, `Cmd`, `Color`, `JSON`, `Secret`, or `Text`. Re-copying an existing clip bumps it back to the top instead of creating duplicates.
- **Privacy & Secret Protection** — Respects Windows password-manager exclusions (`ExcludeClipboardContentFromMonitorProcessing`), masks `[Secret]` entries with a live expiry countdown (10-minute TTL), actively purges expired secrets every 60 seconds, and clears the clipboard 20 seconds after pasting a secret.
- **Fast Search, Filtering & Preview** — Real-time search across history, tag filter pills (`Ctrl + 1`–`8`), full-text preview pane for long multi-line snippets, and tooltips.
- **Pin Protection & Auto-Pruning** — Pin important snippets so `Delete` won't accidentally remove them (`Shift + Delete` overrides). Unpinned clips auto-prune to the latest 1,000 items to keep the database fast.
- **Production-Ready Local Storage** — SQLite runs in WAL mode with indexes and stores `history.db` persistently in `%LOCALAPPDATA%\CB-Save\history.db`, surviving app updates and single-file `.exe` builds.
- **Single-Instance System Tray App** — Protected by `QLockFile` with a thread-safe `pyqtSignal` hotkey bridge and a 512 KB clip size cap to prevent freezes.

---

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl + Alt + V` | Toggle CB-Save popup (global) |
| `Enter` / Double-Click | Copy & auto-paste selected clip |
| `Esc` | Clear search bar (first press) / Hide popup (second press) |
| `Up` / `Down` | Navigate clips while typing in search |
| `Ctrl + P` | Pin / Unpin selected clip |
| `Ctrl + 1` – `Ctrl + 8` | Switch filter pills (`All`, `Pinned`, `URL`, `SQL`, `Cmd`, `Color`, `JSON`, `Secret`) |
| `Delete` | Delete selected clip (skips pinned items) |
| `Shift + Delete` | Force-delete selected clip (including pinned) |
| `Ctrl + Shift + Delete` | Clear all unpinned clips |

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.10+ |
| Desktop UI | PyQt5 |
| Global Hotkeys & Auto-Paste | `pynput` |
| Storage | SQLite (WAL mode, indexed) |
| Packaging | PyInstaller (`--onefile --noconsole`) |

---

## Getting Started

### Prerequisites

- **Windows 10 / 11**
- **Python 3.10+**

### 1. Clone & Install

```powershell
git clone [https://github.com/RyuuRc/CB-Save.git](https://github.com/RyuuRc/CB-Save.git)
cd CB-Save
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run Locally

```powershell
python main.py
```

The popup will appear once on launch and stay available in your system tray. Press **`Ctrl + Alt + V`** anytime to toggle it.

### 3. Run Silently Without a Terminal Window (Optional)

To keep CB-Save running quietly in the background:

```powershell
.\venv\Scripts\pythonw.exe main.py
```

> **Auto-start on Windows boot:** Press `Win + R`, type `shell:startup`, and create a shortcut pointing to `venv\Scripts\pythonw.exe` with the argument `main.py` (set **Start in** to your `cb-save` folder).

---

## Auto-Tagging Rules

| Tag | Trigger Pattern |
| --- | --- |
| `SECRET` | `APP_KEY=`, `DB_PASSWORD=`, `sb_secret_`, `sk-...`, `ghp_...`, `Bearer ...`, `password:` |
| `URL` | Strings starting with `http://` or `https://` |
| `COLOR` | `#RGB`, `#RRGGBB`, `#RRGGBBAA`, `rgb(...)`, `hsl(...)` |
| `JSON` | Valid JSON objects (`{...}`) or arrays (`[...]`) |
| `SQL` | `SELECT`, `INSERT INTO`, `UPDATE ... SET`, `DELETE FROM`, `CREATE/ALTER/DROP TABLE` |
| `COMMAND` | `git`, `php artisan`, `npm`, `npx`, `composer`, `docker`, `python`, `pip`, `curl`, `ssh`, `wsl`, etc. |
| `TEXT` | Fallback for all other copied text |

---

## Project Structure

```text
cb-save/
├── main.py             # App entry point, system tray icon, global hotkey & listener
├── ui.py               # Frameless dark-theme search popup & filter chips
├── db.py               # SQLite storage, SHA-256 deduplication & cleanup
├── tagger.py           # Regex & JSON heuristic auto-tagger
├── requirements.txt    # Python dependencies (PyQt5, pynput)
├── .gitignore          # Excludes venv/, __pycache__/, and history.db
├── LICENSE             # MIT License
└── README.md
```

---

## Privacy & Data Storage

- `history.db` is created automatically on first launch and stored strictly on your local disk.
- `history.db` (along with `-wal`, `-shm`, and `-journal` files) is excluded from version control via `.gitignore`.
- Flagged secrets are masked in the list view and automatically purged after **10 minutes** unless explicitly pinned.
- To wipe your entire history, quit CB-Save from the system tray and delete `history.db` — a fresh database will be created on next launch.

---

## License

This project is open-sourced software licensed under the [MIT License](LICENSE).