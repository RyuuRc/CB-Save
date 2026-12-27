<div align="center">

# CB-Save

**A lightweight, local-first Clipboard Time Machine for Windows built with Python, PyQt5, and SQLite.**

Automatically saves, deduplicates, and smart-tags everything you copy — URLs, SQL queries, terminal commands, hex colors, JSON blobs, and sensitive secrets — right from your system tray.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt5](https://img.shields.io/badge/UI-PyQt5-41CD52?style=flat-square&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)

</div>

---

## Key Features

- **Instant Background Capture** — Uses Qt's native `QClipboard` signals to save every copy in real time with zero polling overhead.
- **Smart Auto-Tagging** — Automatically categorizes clips via regex and heuristics into `URL`, `SQL`, `Command`, `Color`, `JSON`, `Secret`, and `Text`.
- **Keyboard-First Popup UI** — Press **`Ctrl + Alt + V`** from anywhere to open a sleek, frameless dark-mode search popup. Navigate with `Up`/`Down`, press `Enter` to copy back, and `Esc` to hide.
- **SHA-256 Deduplication** — Prevents duplicate entries from cluttering your history; re-copying an item simply bumps it back to the top.
- **Sensitive Data Protection** — Automatically detects potential secrets (`APP_KEY=`, `DB_PASSWORD=`, API tokens, `Bearer` headers), masks them in the UI, and auto-expires unpinned secrets after 10 minutes.
- **Pinning & Auto-Cleanup** — Star important snippets to keep them permanently at the top while unpinned items older than 30 days are cleaned up automatically.
- **100% Local & Offline** — All data stays on your machine in a single `history.db` SQLite file (excluded from Git via `.gitignore`). Zero cloud sync, zero accounts, zero tracking.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.10+ |
| Desktop UI & Tray | PyQt5 |
| Global Hotkeys | `pynput` |
| Storage | SQLite (`history.db`) |
| Auto-Tagging | Python `re` & `json` |

---

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl + Alt + V` | Toggle CB-Save popup window |
| `Up` / `Down` | Navigate clipboard history while searching |
| `Enter` | Copy selected clip back to clipboard & hide |
| `Esc` | Hide popup to system tray |

---

## Getting Started

### Prerequisites

- **Windows 10 / 11**
- **Python 3.10+**

### 1. Clone & Set Up Virtual Environment

```powershell
git clone https://github.com/RyuuRc/cb-save.git
cd cb-save
python -m venv venv
.\venv\Scripts\activate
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