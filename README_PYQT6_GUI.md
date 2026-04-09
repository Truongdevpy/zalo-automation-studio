# PyQt6 Desktop Manager

Giao dien nay duoc viet bang PyQt6 de quan ly bot Node.js hien co.

## Cau truc

```text
app.py
main_window.py
botzalo_gui.py
core/
  config_service.py
  data_service.py
  log_service.py
  process_manager.py
  settings_service.py
  utils.py
ui/
  dashboard_page.py
  log_page.py
  config_page.py
  data_page.py
  settings_page.py
requirements.txt
```

## Tinh nang

- Dashboard: start, stop, restart, kill, uptime, canh bao file thieu
- Process Manager: QProcess, auto restart, exit code, crash reason
- Log Viewer: realtime, filter, clear, export, stderr panel
- Config Editor: form + raw YAML editor
- Data Manager: thong ke file/link/sqlite, backup, cleanup
- Settings: project dir, node executable, entry file, dark theme

## Cai dat

```bash
python -m pip install -r requirements.txt
```

## Chay

```bash
python app.py
```

Hoac tren Windows:

```bash
start_gui.bat
```

## Build exe bang PyInstaller

```bash
python -m pip install pyinstaller
pyinstaller --noconfirm --windowed --name ZaloBotManager app.py
```

Neu muon giu icon rieng thi them:

```bash
pyinstaller --noconfirm --windowed --name ZaloBotManager --icon your_icon.ico app.py
```

## Ghi chu

- GUI chi la desktop control panel, khong rewrite bot sang Python.
- Logic bot van nam trong `index.js`, `Zeid.js` va cac plugin JS.
- Settings GUI duoc luu trong `desktop_manager_settings.json`.
